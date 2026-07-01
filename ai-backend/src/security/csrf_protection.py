"""
CSRF (Cross-Site Request Forgery) Protection

Protects state-changing endpoints from CSRF attacks using double-submit cookie pattern.

Features:
- Double-submit cookie pattern (OWASP recommended)
- SameSite cookie configuration
- Automatic token generation
- Token validation middleware
- Exempt paths for API keys

Security:
- Prevents CSRF attacks on state-changing operations
- Protects POST, PUT, DELETE, PATCH requests
- SameSite=Lax cookies (prevents CSRF from external sites)
- Token rotation on each request

Usage:
1. Add middleware to FastAPI app
2. Include CSRF token in forms/requests
3. Verify token on state-changing endpoints
"""

import secrets
import logging
from typing import Optional, List
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

logger = logging.getLogger(__name__)

# CSRF configuration
CSRF_TOKEN_NAME = "csrftoken"  # Cookie name
CSRF_HEADER_NAME = "X-CSRF-Token"  # Header name for token submission
CSRF_COOKIE_SECURE = True  # Require HTTPS in production
CSRF_COOKIE_HTTPONLY = False  # Allow JavaScript access (needed for AJAX)
CSRF_COOKIE_SAMESITE = "lax"  # Prevent external CSRF (lax allows same-site navigation)
CSRF_TOKEN_LENGTH = 32  # bytes (256 bits)

# Paths that don't require CSRF protection
CSRF_EXEMPT_PATHS = [
    "/health",
    "/metrics",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/v1/auth/login",  # Login form uses password (CSRF not needed for initial login)
    "/v1/auth/register",  # Registration form (first-time, no session)
    "/v1/moderate",  # API key authentication (not cookie-based)
    "/v1/webhooks",  # Webhook endpoints (Stripe signature verification)
]

# HTTP methods that require CSRF protection
CSRF_PROTECTED_METHODS = ["POST", "PUT", "DELETE", "PATCH"]


def generate_csrf_token() -> str:
    """
    Generate a cryptographically secure CSRF token.

    Returns:
        32-byte hex token (256 bits)
    """
    return secrets.token_hex(CSRF_TOKEN_LENGTH)


def is_csrf_exempt(path: str) -> bool:
    """
    Check if path is exempt from CSRF protection.

    Args:
        path: Request path

    Returns:
        True if exempt, False otherwise
    """
    return any(path.startswith(exempt_path) for exempt_path in CSRF_EXEMPT_PATHS)


def validate_csrf_token(request_token: Optional[str], cookie_token: Optional[str]) -> bool:
    """
    Validate CSRF token using double-submit cookie pattern.

    Security: Compares token from header with token from cookie.
    Attacker cannot read cookie from different origin due to CORS.

    Args:
        request_token: Token from request header
        cookie_token: Token from cookie

    Returns:
        True if tokens match, False otherwise
    """
    if not request_token or not cookie_token:
        return False

    # Constant-time comparison to prevent timing attacks
    return secrets.compare_digest(request_token, cookie_token)


class CSRFProtectionMiddleware(BaseHTTPMiddleware):
    """
    CSRF protection middleware for FastAPI.

    Implements double-submit cookie pattern:
    1. Set CSRF token as HTTP-only=False cookie (JavaScript can read)
    2. Client includes token in X-CSRF-Token header
    3. Server validates token matches cookie

    Only protects state-changing methods (POST, PUT, DELETE, PATCH).
    GET, HEAD, OPTIONS are safe and don't require CSRF protection.
    """

    async def dispatch(self, request: Request, call_next):
        """
        Process request with CSRF protection.

        Args:
            request: FastAPI request
            call_next: Next middleware in chain

        Returns:
            Response with CSRF cookie set
        """
        path = request.url.path
        method = request.method

        # Skip CSRF check for exempt paths
        if is_csrf_exempt(path):
            response = await call_next(request)
            return response

        # Skip CSRF check for safe methods (GET, HEAD, OPTIONS)
        if method not in CSRF_PROTECTED_METHODS:
            # Generate and set CSRF token for safe methods
            response = await call_next(request)

            # Get existing token or generate new one
            csrf_token = request.cookies.get(CSRF_TOKEN_NAME)
            if not csrf_token:
                csrf_token = generate_csrf_token()

            # Set CSRF cookie on response
            response.set_cookie(
                key=CSRF_TOKEN_NAME,
                value=csrf_token,
                httponly=CSRF_COOKIE_HTTPONLY,
                secure=CSRF_COOKIE_SECURE,
                samesite=CSRF_COOKIE_SAMESITE,
                max_age=3600 * 24  # 24 hours
            )

            return response

        # CSRF protection for state-changing methods
        # Extract CSRF token from header
        request_token = request.headers.get(CSRF_HEADER_NAME)

        # Extract CSRF token from cookie
        cookie_token = request.cookies.get(CSRF_TOKEN_NAME)

        # Validate tokens match
        if not validate_csrf_token(request_token, cookie_token):
            logger.warning(
                f"CSRF validation failed for {method} {path} - "
                f"Token: {'present' if request_token else 'missing'}, "
                f"Cookie: {'present' if cookie_token else 'missing'}"
            )

            # Return 403 Forbidden
            return Response(
                content='{"detail": "CSRF token validation failed"}',
                status_code=status.HTTP_403_FORBIDDEN,
                media_type="application/json"
            )

        # CSRF validation passed, process request
        logger.debug(f"CSRF validation passed for {method} {path}")
        response = await call_next(request)

        # Rotate CSRF token after successful state-changing request
        new_csrf_token = generate_csrf_token()
        response.set_cookie(
            key=CSRF_TOKEN_NAME,
            value=new_csrf_token,
            httponly=CSRF_COOKIE_HTTPONLY,
            secure=CSRF_COOKIE_SECURE,
            samesite=CSRF_COOKIE_SAMESITE,
            max_age=3600 * 24  # 24 hours
        )

        return response


def get_csrf_token(request: Request) -> Optional[str]:
    """
    Get CSRF token from request cookies.

    Used by frontend to retrieve token for inclusion in requests.

    Args:
        request: FastAPI request

    Returns:
        CSRF token or None
    """
    return request.cookies.get(CSRF_TOKEN_NAME)


def require_csrf_token(request: Request) -> str:
    """
    Dependency to require CSRF token in endpoint.

    Usage:
        @router.post("/endpoint")
        async def endpoint(csrf_token: str = Depends(require_csrf_token)):
            ...

    Args:
        request: FastAPI request

    Returns:
        CSRF token

    Raises:
        HTTPException: If CSRF token invalid
    """
    request_token = request.headers.get(CSRF_HEADER_NAME)
    cookie_token = request.cookies.get(CSRF_TOKEN_NAME)

    if not validate_csrf_token(request_token, cookie_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token validation failed"
        )

    return request_token
