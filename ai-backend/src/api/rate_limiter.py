"""
Rate limiting middleware for API endpoints.
Uses Redis for distributed rate limiting (optional) or in-memory fallback.

Features:
- Tier-based rate limiting (Starter, Professional, Enterprise)
- Redis-backed for distributed deployments
- In-memory fallback if Redis unavailable
- Automatic rate limit headers (X-RateLimit-*)
- Custom error responses
"""

import os
import logging
from typing import Callable
from fastapi import Request, HTTPException
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

logger = logging.getLogger(__name__)


# ============================================================================
# RATE LIMITER CONFIGURATION
# ============================================================================

def get_customer_id_from_request(request: Request) -> str:
    """
    Extract customer ID from request for rate limiting.
    Falls back to IP address if not authenticated.

    Args:
        request: FastAPI request object

    Returns:
        str: Customer ID or IP address
    """
    # Try to get customer ID from auth state (set by require_api_key dependency)
    if hasattr(request.state, "customer_info"):
        customer_id = request.state.customer_info.get("customer_id")
        if customer_id:
            return f"customer_{customer_id}"

    # Fallback to IP address for unauthenticated requests
    return get_remote_address(request)


# Initialize limiter
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

try:
    limiter = Limiter(
        key_func=get_customer_id_from_request,
        storage_uri=REDIS_URL,
        strategy="fixed-window",  # or "moving-window" for more accurate limiting
        headers_enabled=True,  # Add X-RateLimit-* headers to responses
    )
    logger.info(f"Rate limiter initialized with Redis: {REDIS_URL}")
except Exception as e:
    logger.warning(f"Redis connection failed, using in-memory rate limiting: {e}")
    limiter = Limiter(
        key_func=get_customer_id_from_request,
        storage_uri="memory://",
        strategy="fixed-window",
        headers_enabled=True,
    )


# ============================================================================
# TIER-BASED RATE LIMITS
# ============================================================================

# Rate limits per tier (requests per minute)
TIER_LIMITS = {
    "starter": "60/minute",
    "professional": "300/minute",
    "enterprise": "1000/minute",
    "unlimited": "10000/minute",
}

# Default limit for unauthenticated requests
DEFAULT_LIMIT = "20/minute"


def get_rate_limit_for_tier(tier: str) -> str:
    """
    Get rate limit string for a customer tier.

    Args:
        tier: Customer tier name

    Returns:
        str: Rate limit (e.g., "60/minute")
    """
    return TIER_LIMITS.get(tier.lower(), DEFAULT_LIMIT)


# ============================================================================
# CUSTOM RATE LIMIT HANDLER
# ============================================================================

async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """
    Custom handler for rate limit exceeded errors.

    Args:
        request: FastAPI request
        exc: RateLimitExceeded exception

    Returns:
        JSONResponse with 429 status
    """
    from src.api.errors import RateLimitError

    customer_id = get_customer_id_from_request(request)

    logger.warning(
        f"Rate limit exceeded for {customer_id}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "limit": str(exc.detail),
        }
    )

    raise RateLimitError()


# ============================================================================
# DYNAMIC RATE LIMITING DECORATOR
# ============================================================================

def dynamic_rate_limit(request: Request) -> str:
    """
    Dynamically determine rate limit based on customer tier.

    Args:
        request: FastAPI request with customer info in state

    Returns:
        str: Rate limit string (e.g., "60/minute")
    """
    if hasattr(request.state, "customer_info"):
        tier = request.state.customer_info.get("tier", "starter")
        limit = get_rate_limit_for_tier(tier)
        logger.debug(f"Applied rate limit {limit} for tier {tier}")
        return limit

    logger.debug(f"Applied default rate limit {DEFAULT_LIMIT} (unauthenticated)")
    return DEFAULT_LIMIT


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_rate_limit_status(request: Request) -> dict:
    """
    Get current rate limit status for debugging.

    Args:
        request: FastAPI request

    Returns:
        dict: Rate limit status information
    """
    customer_id = get_customer_id_from_request(request)
    tier = "unauthenticated"
    limit = DEFAULT_LIMIT

    if hasattr(request.state, "customer_info"):
        tier = request.state.customer_info.get("tier", "starter")
        limit = get_rate_limit_for_tier(tier)

    return {
        "customer_id": customer_id,
        "tier": tier,
        "limit": limit,
        "storage": "redis" if "redis" in REDIS_URL else "memory",
    }
