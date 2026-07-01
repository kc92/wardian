"""
Authentication utilities for SaaS user authentication

Provides password hashing, JWT token generation, and validation utilities.
Enhanced with refresh tokens and token blacklisting for improved security.
"""

import os
import secrets
import uuid
import bcrypt
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.db.models import User, Subscription, SubscriptionStatus, RefreshToken, TokenBlacklist
from src.config import get_secret

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT configuration (from AWS Secrets Manager or environment)
SECRET_KEY = get_secret("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise ValueError(
        "JWT_SECRET_KEY must be set in AWS Secrets Manager or environment variable. "
        "Generate a secure key with: python -c 'import secrets; print(secrets.token_urlsafe(32))'"
    )
ALGORITHM = "HS256"

# Token expiration (SECURITY ENHANCEMENT: Reduced from 7 days to 15 minutes)
ACCESS_TOKEN_EXPIRE_MINUTES = 15  # Short-lived access tokens
REFRESH_TOKEN_EXPIRE_DAYS = 7  # Long-lived refresh tokens

# Bearer token security
security = HTTPBearer()


# ============================================================================
# PASSWORD UTILITIES
# ============================================================================

def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Hashed password
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password from database

    Returns:
        True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def generate_verification_token() -> str:
    """
    Generate a secure random token for email verification or password reset.

    Returns:
        Secure random token (32 bytes hex)
    """
    return secrets.token_urlsafe(32)


# ============================================================================
# JWT TOKEN UTILITIES
# ============================================================================

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> tuple[str, str]:
    """
    Create a JWT access token with JTI (JWT ID) for revocation support.

    Args:
        data: Data to encode in the token (e.g., {"sub": user_email})
        expires_delta: Optional custom expiration time

    Returns:
        Tuple of (encoded_jwt_token, jti)
    """
    to_encode = data.copy()

    # Generate unique JWT ID (for blacklist support)
    jti = str(uuid.uuid4())
    to_encode["jti"] = jti

    # Set expiration
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({
        "exp": expire,
        "type": "access"  # Token type
    })

    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt, jti


def create_refresh_token(user_id: int, db: Session, ip_address: Optional[str] = None, user_agent: Optional[str] = None) -> str:
    """
    Create a refresh token and store it in the database.

    Args:
        user_id: User ID to create token for
        db: Database session
        ip_address: Client IP address (for tracking)
        user_agent: Client user agent (for tracking)

    Returns:
        Refresh token string
    """
    # Generate random refresh token
    token = secrets.token_urlsafe(32)

    # Hash token for storage (bcrypt)
    token_hash = bcrypt.hashpw(token.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    # Calculate expiration
    expires_at = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    # Store in database
    refresh_token = RefreshToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at,
        ip_address=ip_address,
        user_agent=user_agent
    )
    db.add(refresh_token)
    db.commit()

    return token


def verify_refresh_token(token: str, db: Session) -> Optional[RefreshToken]:
    """
    Verify a refresh token and return the associated token record.

    Args:
        token: Refresh token to verify
        db: Database session

    Returns:
        RefreshToken object if valid, None otherwise
    """
    # Get all non-revoked refresh tokens (we need to check all because we can't query by hash)
    tokens = db.query(RefreshToken).filter(
        RefreshToken.is_revoked == False,
        RefreshToken.expires_at > datetime.now(timezone.utc)
    ).all()

    # Check each token hash
    for token_record in tokens:
        try:
            if bcrypt.checkpw(token.encode('utf-8'), token_record.token_hash.encode('utf-8')):
                # Update last used timestamp
                token_record.last_used_at = datetime.now(timezone.utc)
                db.commit()
                return token_record
        except Exception:
            continue

    return None


def revoke_refresh_token(token_id: int, db: Session, reason: str = "user_logout") -> bool:
    """
    Revoke a refresh token.

    Args:
        token_id: Refresh token ID to revoke
        db: Database session
        reason: Reason for revocation

    Returns:
        True if revoked successfully, False otherwise
    """
    token = db.query(RefreshToken).filter(RefreshToken.id == token_id).first()
    if token:
        token.is_revoked = True
        token.revoked_at = datetime.now(timezone.utc)
        token.revocation_reason = reason
        db.commit()
        return True
    return False


def revoke_all_user_refresh_tokens(user_id: int, db: Session, reason: str = "security_logout_all") -> int:
    """
    Revoke all refresh tokens for a user.

    Args:
        user_id: User ID
        db: Database session
        reason: Reason for revocation

    Returns:
        Number of tokens revoked
    """
    tokens = db.query(RefreshToken).filter(
        RefreshToken.user_id == user_id,
        RefreshToken.is_revoked == False
    ).all()

    count = 0
    for token in tokens:
        token.is_revoked = True
        token.revoked_at = datetime.now(timezone.utc)
        token.revocation_reason = reason
        count += 1

    db.commit()
    return count


def is_token_blacklisted(jti: str, db: Session) -> bool:
    """
    Check if a token JTI is blacklisted.

    Args:
        jti: JWT ID to check
        db: Database session

    Returns:
        True if blacklisted, False otherwise
    """
    blacklisted = db.query(TokenBlacklist).filter(
        TokenBlacklist.jti == jti,
        TokenBlacklist.expires_at > datetime.now(timezone.utc)  # Only check non-expired entries
    ).first()

    return blacklisted is not None


def blacklist_token(jti: str, token_type: str, user_id: int, expires_at: datetime, db: Session, reason: str = "user_logout") -> None:
    """
    Add a token to the blacklist.

    Args:
        jti: JWT ID to blacklist
        token_type: 'access' or 'refresh'
        user_id: User ID
        expires_at: When the token naturally expires
        db: Database session
        reason: Reason for blacklisting
    """
    # Check if already blacklisted
    if is_token_blacklisted(jti, db):
        return

    blacklist_entry = TokenBlacklist(
        jti=jti,
        token_type=token_type,
        user_id=user_id,
        expires_at=expires_at,
        reason=reason
    )
    db.add(blacklist_entry)
    db.commit()


def cleanup_expired_blacklist_entries(db: Session) -> int:
    """
    Remove expired entries from token blacklist (housekeeping).

    Args:
        db: Database session

    Returns:
        Number of entries deleted
    """
    deleted = db.query(TokenBlacklist).filter(
        TokenBlacklist.expires_at <= datetime.now(timezone.utc)
    ).delete()
    db.commit()
    return deleted


def decode_access_token(token: str, db: Optional[Session] = None) -> Dict[str, Any]:
    """
    Decode and validate a JWT access token.
    Checks token blacklist if db session provided.

    Args:
        token: JWT token to decode
        db: Optional database session (for blacklist check)

    Returns:
        Decoded token payload

    Raises:
        HTTPException: If token is invalid, expired, or blacklisted
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        # Check if token is blacklisted (if db session provided)
        if db is not None:
            jti = payload.get("jti")
            if jti and is_token_blacklisted(jti, db):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token has been revoked",
                    headers={"WWW-Authenticate": "Bearer"},
                )

        return payload
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ============================================================================
# AUTHENTICATION DEPENDENCIES
# ============================================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Get the current authenticated user from JWT token.
    Validates token and checks blacklist.

    This is a FastAPI dependency that can be used in route handlers.

    Usage:
        @app.get("/protected")
        async def protected_route(user: User = Depends(get_current_user)):
            return {"email": user.email}

    Args:
        credentials: HTTP Bearer credentials from request
        db: Database session

    Returns:
        Authenticated User object

    Raises:
        HTTPException: If token is invalid, blacklisted, or user not found
    """
    token = credentials.credentials

    # Decode token and check blacklist
    payload = decode_access_token(token, db=db)

    # Extract user email from token
    email: str = payload.get("sub")
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Fetch user from database
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Get the current user and verify their account is active.

    Args:
        current_user: User from get_current_user dependency

    Returns:
        Active User object

    Raises:
        HTTPException: If user account is not verified
    """
    if not current_user.verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. Please verify your email address."
        )

    return current_user


def get_current_subscription(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Subscription:
    """
    Get the current user's subscription.

    Args:
        current_user: Authenticated user
        db: Database session

    Returns:
        User's Subscription object

    Raises:
        HTTPException: If user has no subscription or subscription is not active
    """
    subscription = db.query(Subscription).filter(
        Subscription.user_id == current_user.id
    ).first()

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active subscription. Please subscribe to use this service."
        )

    if subscription.status not in [SubscriptionStatus.trial, SubscriptionStatus.active]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Subscription is {subscription.status.value}. Please update your payment method."
        )

    return subscription


# ============================================================================
# PASSWORD VALIDATION
# ============================================================================

def validate_password_strength(password: str) -> tuple[bool, Optional[str]]:
    """
    Validate password meets security requirements.

    Requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit

    Args:
        password: Password to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"

    if not any(c.isupper() for c in password):
        return False, "Password must contain at least one uppercase letter"

    if not any(c.islower() for c in password):
        return False, "Password must contain at least one lowercase letter"

    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one digit"

    return True, None


# ============================================================================
# JWT AUTH DEPENDENCY FOR ROUTES REQUIRING USER + CUSTOMER CONTEXT
# ============================================================================

def require_jwt_auth(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    JWT authentication dependency that returns user and customer context.

    This is used by routes that need both user_id and customer_id.
    Gets customer_id from the user's active API keys.

    Args:
        current_user: Authenticated user from JWT token
        db: Database session

    Returns:
        Dict with user_id and customer_id

    Raises:
        HTTPException: If user has no active API keys/customer account
    """
    from src.db.models import ApiKey

    # Get user's customer ID from their API keys
    api_key = db.query(ApiKey).filter(
        ApiKey.user_id == current_user.id,
        ApiKey.is_active == True
    ).first()

    if not api_key or not api_key.customer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active customer account found. Please create an API key first."
        )

    return {
        "user_id": current_user.id,
        "customer_id": api_key.customer_id,
        "email": current_user.email
    }
