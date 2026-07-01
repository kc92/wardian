"""
Authentication API endpoints for SaaS user management

Provides routes for user registration, login, email verification,
password reset, and token refresh functionality.
Enhanced with refresh tokens and token blacklisting for improved security.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Body, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field

from src.db.database import get_db
from src.db.models import User, Subscription, SubscriptionStatus, SubscriptionTier
from src.api.auth_utils import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_refresh_token,
    revoke_refresh_token,
    revoke_all_user_refresh_tokens,
    blacklist_token,
    decode_access_token,
    validate_password_strength,
    generate_verification_token,
    get_current_user,
    get_current_active_user
)
from src.api.email_service import email_service

router = APIRouter(prefix="/v1/auth", tags=["authentication"])
logger = logging.getLogger(__name__)


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class RegisterRequest(BaseModel):
    """User registration request"""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=8, description="User password (min 8 characters)")


class LoginRequest(BaseModel):
    """User login request"""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="User password")


class TokenResponse(BaseModel):
    """Authentication token response"""
    access_token: str = Field(..., description="JWT access token (15 min expiry)")
    refresh_token: str = Field(..., description="Refresh token (7 day expiry)")
    token_type: str = Field(default="bearer", description="Token type")
    user: dict = Field(..., description="User information")


class UserResponse(BaseModel):
    """User information response"""
    id: int
    email: str
    verified: bool
    created_at: datetime


class VerifyEmailRequest(BaseModel):
    """Email verification request"""
    token: str = Field(..., description="Email verification token")


class ForgotPasswordRequest(BaseModel):
    """Forgot password request"""
    email: EmailStr = Field(..., description="User email address")


class ResetPasswordRequest(BaseModel):
    """Password reset request"""
    token: str = Field(..., description="Password reset token")
    new_password: str = Field(..., min_length=8, description="New password")


class MessageResponse(BaseModel):
    """Generic message response"""
    message: str


class RefreshTokenRequest(BaseModel):
    """Refresh token request"""
    refresh_token: str = Field(..., description="Refresh token from login")


class RefreshTokenResponse(BaseModel):
    """Refresh token response"""
    access_token: str = Field(..., description="New JWT access token")
    token_type: str = Field(default="bearer", description="Token type")


# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    req: Request,
    db: Session = Depends(get_db)
):
    """
    Register a new user account.

    Creates a new user with email/password and sends verification email.
    Users start with a 7-day trial subscription.

    **Flow:**
    1. Validate password strength
    2. Check if email already exists
    3. Create user with hashed password
    4. Create trial subscription
    5. Generate verification token
    6. Send verification email
    7. Create access token (15 min) and refresh token (7 days)

    **Returns:**
    - JWT access token (15 min expiry)
    - Refresh token (7 day expiry)
    - User information

    **Raises:**
    - 400: Weak password or email already registered
    """
    # Registration is now open to all users (MVP launch ready)
    # Previous artificial limit removed to enable customer acquisition

    # Validate password strength
    is_valid, error_message = validate_password_strength(request.password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message
        )

    # SECURITY: Abuse detection (disposable emails, IP rate limiting, trial farming)
    from src.security.abuse_detection import validate_registration, log_registration_attempt

    # Get client IP and user agent
    client_ip = req.client.host if req.client else "unknown"
    user_agent = req.headers.get("User-Agent")

    # Validate registration for abuse
    is_valid_reg, rejection_reason, abuse_score, abuse_flags = validate_registration(
        db=db,
        email=request.email,
        ip_address=client_ip,
        user_agent=user_agent
    )

    if not is_valid_reg:
        logger.warning(
            f"Registration blocked: {request.email} from {client_ip} - {rejection_reason} "
            f"(abuse score: {abuse_score}, flags: {abuse_flags})"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=rejection_reason
        )

    logger.info(
        f"Registration validation passed: {request.email} from {client_ip} "
        f"(abuse score: {abuse_score}, flags: {abuse_flags})"
    )

    # Check if user already exists
    existing_user = db.query(User).filter(User.email == request.email).first()
    if existing_user:
        # Log failed attempt (duplicate email)
        log_registration_attempt(db, request.email, client_ip, user_agent, False, "email_already_registered")

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create new user
    verification_token = generate_verification_token()
    new_user = User(
        email=request.email,
        password_hash=hash_password(request.password),
        verified=False,  # Require email verification
        verification_token=verification_token,
        verification_token_expires=datetime.now(timezone.utc) + timedelta(hours=24),
        # Abuse tracking
        registration_ip=client_ip,
        registration_user_agent=user_agent,
        abuse_score=abuse_score,
        abuse_flags=abuse_flags if abuse_flags else None
    )

    db.add(new_user)
    db.flush()  # Get user.id without committing

    # Log successful registration attempt
    log_registration_attempt(db, request.email, client_ip, user_agent, True, None)

    # Create trial subscription (7 days, starter tier)
    trial_subscription = Subscription(
        user_id=new_user.id,
        tier=SubscriptionTier.starter,
        status=SubscriptionStatus.trial,
        current_period_start=datetime.now(timezone.utc),
        current_period_end=datetime.now(timezone.utc) + timedelta(days=7)
    )

    db.add(trial_subscription)
    db.commit()
    db.refresh(new_user)

    # Send verification email with token
    try:
        await email_service.send_verification_email(new_user.email, verification_token)
    except Exception as e:
        # Log error but don't fail registration
        print(f"Failed to send verification email: {str(e)}")

    # Create access token (15 min expiry)
    access_token, jti = create_access_token(data={"sub": new_user.email})

    # Create refresh token (7 day expiry)
    client_ip = req.client.host if req.client else None
    user_agent = req.headers.get("User-Agent")
    refresh_token = create_refresh_token(
        user_id=new_user.id,
        db=db,
        ip_address=client_ip,
        user_agent=user_agent
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": new_user.id,
            "email": new_user.email,
            "verified": new_user.verified,
            "created_at": new_user.created_at
        }
    }


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    req: Request,
    db: Session = Depends(get_db)
):
    """
    Login with email and password.

    **Flow:**
    1. Verify email exists
    2. Verify password
    3. Generate access token (15 min) and refresh token (7 days)
    4. Return tokens and user info

    **Returns:**
    - JWT access token (15 min expiry)
    - Refresh token (7 day expiry)
    - User information

    **Raises:**
    - 401: Invalid email or password
    """
    # Find user by email
    user = db.query(User).filter(User.email == request.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    # Verify password
    if not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    # Create access token (15 min expiry)
    access_token, jti = create_access_token(data={"sub": user.email})

    # Create refresh token (7 day expiry)
    client_ip = req.client.host if req.client else None
    user_agent = req.headers.get("User-Agent")
    refresh_token = create_refresh_token(
        user_id=user.id,
        db=db,
        ip_address=client_ip,
        user_agent=user_agent
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "verified": user.verified,
            "created_at": user.created_at
        }
    }


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(
    request: VerifyEmailRequest,
    db: Session = Depends(get_db)
):
    """
    Verify user email address with token.

    **Flow:**
    1. Find user by verification token
    2. Check token expiration
    3. Mark user as verified
    4. Clear verification token

    **Returns:**
    - Success message

    **Raises:**
    - 400: Invalid or expired token
    """
    # Find user by verification token
    user = db.query(User).filter(
        User.verification_token == request.token
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification token"
        )

    # Check token expiration
    if user.verification_token_expires and user.verification_token_expires < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification token has expired"
        )

    # Mark user as verified
    user.verified = True
    user.verification_token = None
    user.verification_token_expires = None

    db.commit()

    # Send welcome email
    try:
        await email_service.send_welcome_email(user.email)
    except Exception as e:
        # Log error but don't fail verification
        print(f"Failed to send welcome email: {str(e)}")

    return {"message": "Email verified successfully"}


@router.post("/resend-verification", response_model=MessageResponse)
async def resend_verification(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Resend email verification link.

    Requires authentication (user must be logged in).
    Generates a new verification token and sends a new verification email.

    **Returns:**
    - Success message

    **Raises:**
    - 400: User is already verified
    - 401: Invalid or missing token
    """
    # Check if user is already verified
    if current_user.verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already verified"
        )

    # Generate new verification token
    verification_token = generate_verification_token()
    current_user.verification_token = verification_token
    current_user.verification_token_expires = datetime.now(timezone.utc) + timedelta(hours=24)

    db.commit()

    # Send verification email
    try:
        await email_service.send_verification_email(current_user.email, verification_token)
    except Exception as e:
        # Log error but don't fail the request
        print(f"Failed to send verification email: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send verification email"
        )

    return {"message": "Verification email sent successfully"}


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Request password reset email.

    **Flow:**
    1. Find user by email
    2. Generate reset token
    3. Send reset email
    4. Return success (even if email doesn't exist for security)

    **Returns:**
    - Success message

    **Note:** Always returns success to prevent email enumeration
    """
    # Find user by email
    user = db.query(User).filter(User.email == request.email).first()

    if user:
        # Generate reset token
        reset_token = generate_verification_token()
        user.reset_token = reset_token
        user.reset_token_expires = datetime.now(timezone.utc) + timedelta(hours=1)

        db.commit()

        # Send password reset email with token
        try:
            await email_service.send_password_reset_email(user.email, reset_token)
        except Exception as e:
            # Log error but don't expose to user
            print(f"Failed to send password reset email: {str(e)}")

    # Always return success to prevent email enumeration
    return {
        "message": "If that email exists, a password reset link has been sent"
    }


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Reset password with token.

    **Flow:**
    1. Find user by reset token
    2. Check token expiration
    3. Validate new password strength
    4. Update password hash
    5. Clear reset token

    **Returns:**
    - Success message

    **Raises:**
    - 400: Invalid token, expired token, or weak password
    """
    # Find user by reset token
    user = db.query(User).filter(
        User.reset_token == request.token
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid reset token"
        )

    # Check token expiration
    if user.reset_token_expires and user.reset_token_expires < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset token has expired"
        )

    # Validate new password strength
    is_valid, error_message = validate_password_strength(request.new_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message
        )

    # Update password
    user.password_hash = hash_password(request.new_password)
    user.reset_token = None
    user.reset_token_expires = None

    db.commit()

    return {"message": "Password reset successfully"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user information.

    Requires valid JWT token in Authorization header.

    **Returns:**
    - User information

    **Raises:**
    - 401: Invalid or missing token
    """
    return {
        "id": current_user.id,
        "email": current_user.email,
        "verified": current_user.verified,
        "created_at": current_user.created_at
    }


@router.post("/refresh", response_model=RefreshTokenResponse)
async def refresh_access_token(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """
    Refresh an expired access token using a refresh token.

    **Flow:**
    1. Verify refresh token is valid and not revoked
    2. Generate new access token
    3. Return new access token

    **Returns:**
    - New JWT access token (15 min expiry)

    **Raises:**
    - 401: Invalid or revoked refresh token
    """
    # Verify refresh token
    refresh_token_record = verify_refresh_token(request.refresh_token, db)
    if not refresh_token_record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

    # Get user
    user = db.query(User).filter(User.id == refresh_token_record.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    # Create new access token
    access_token, jti = create_access_token(data={"sub": user.email})

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Logout the current user.

    **Flow:**
    1. Blacklist the current access token
    2. Revoke all refresh tokens for this user
    3. User must login again to get new tokens

    **Returns:**
    - Success message

    **Raises:**
    - 401: Invalid or missing token
    """
    # Get current access token from Authorization header
    from fastapi.security import HTTPBearer
    bearer = HTTPBearer()
    credentials = await bearer(request)
    token = credentials.credentials

    # Decode token to get JTI and expiration
    payload = decode_access_token(token, db=db)
    jti = payload.get("jti")
    exp = payload.get("exp")

    # Blacklist the current access token
    if jti and exp:
        expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)
        blacklist_token(
            jti=jti,
            token_type="access",
            user_id=current_user.id,
            expires_at=expires_at,
            db=db,
            reason="user_logout"
        )

    # Revoke all refresh tokens for this user
    revoked_count = revoke_all_user_refresh_tokens(
        user_id=current_user.id,
        db=db,
        reason="user_logout"
    )

    return {
        "message": f"Logged out successfully. {revoked_count} session(s) terminated."
    }


@router.get("/csrf-token")
async def get_csrf_token(request: Request):
    """
    Get CSRF token for frontend.

    Returns the CSRF token from cookie for inclusion in state-changing requests.
    The token is automatically set as a cookie by the CSRF middleware on first request.

    **Usage (Frontend)**:
    ```javascript
    // 1. Call this endpoint to get CSRF token
    const response = await fetch('/v1/auth/csrf-token', {
        credentials: 'include'  // Include cookies
    });
    const { csrfToken } = await response.json();

    // 2. Include token in POST/PUT/DELETE/PATCH requests
    await fetch('/v1/endpoint', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': csrfToken
        },
        credentials: 'include',
        body: JSON.stringify(data)
    });
    ```

    **Returns:**
    - CSRF token (string)

    **Note**: Token is also available in `csrftoken` cookie
    """
    from src.security.csrf_protection import get_csrf_token, generate_csrf_token

    # Get existing token from cookie, or None
    csrf_token = get_csrf_token(request)

    # If no token exists, this endpoint will trigger middleware to create one
    # But we can also generate one explicitly here
    if not csrf_token:
        csrf_token = generate_csrf_token()
        logger.info("Generated new CSRF token for client")

    return {
        "csrfToken": csrf_token,
        "tokenName": "csrftoken",
        "headerName": "X-CSRF-Token"
    }
