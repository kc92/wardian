"""API key authentication middleware."""

from typing import Optional
import hashlib
from fastapi import Header, HTTPException, status, Depends, Request
from sqlalchemy.orm import Session
from src.api.errors import AuthenticationError
from src.db.database import get_db
from src.db.crud import get_customer_by_api_key
from src.db.models import CustomerStatus
import logging


logger = logging.getLogger(__name__)


def _hash_api_key_for_logging(api_key: str) -> str:
    """Generate a safe hash of API key for logging (security best practice)."""
    return hashlib.md5(api_key.encode()).hexdigest()[:8]


def extract_api_key(authorization: Optional[str] = Header(None)) -> str:
    """
    Extract API key from Authorization header.

    Args:
        authorization: The Authorization header value

    Returns:
        The API key

    Raises:
        AuthenticationError: If API key is missing or invalid format
    """
    if not authorization:
        logger.warning("Missing API key in request")
        raise AuthenticationError(
            code="missing_api_key",
            message="No API key provided. Include in Authorization header.",
        )

    # Expected format: "Bearer sk_test_abc123" or "Bearer sk_live_abc123"
    parts = authorization.split()

    if len(parts) != 2:
        logger.warning(f"Invalid authorization header format: {authorization}")
        raise AuthenticationError(
            code="invalid_api_key",
            message="Invalid authorization header format. Use: Bearer <api_key>",
        )

    scheme, api_key = parts

    if scheme.lower() != "bearer":
        logger.warning(f"Invalid authorization scheme: {scheme}")
        raise AuthenticationError(
            code="invalid_api_key",
            message="Invalid authorization scheme. Use: Bearer <api_key>",
        )

    if not api_key.startswith("sk_"):
        logger.warning(f"Invalid API key format (hash: {_hash_api_key_for_logging(api_key)})")
        raise AuthenticationError(
            code="invalid_api_key",
            message="Invalid API key format. Keys should start with 'sk_'",
        )

    return api_key


def validate_api_key(
    api_key: str = Depends(extract_api_key),
    db: Session = Depends(get_db)
) -> dict:
    """
    Validate API key and return customer information.

    Queries the database to validate the key and retrieve customer details.

    Args:
        api_key: The API key to validate
        db: Database session

    Returns:
        Dictionary containing customer information and user_id (if available)

    Raises:
        AuthenticationError: If API key is invalid or revoked
    """
    from src.db.models import ApiKey
    from sqlalchemy import and_

    # Query database for API key and customer
    try:
        # Get API key object (for user_id)
        key_hash = hashlib.sha256(api_key.encode('utf-8')).hexdigest()
        api_key_obj = db.query(ApiKey).filter(
            and_(
                ApiKey.key_hash == key_hash,
                ApiKey.is_active == True
            )
        ).first()

        if not api_key_obj:
            raise AuthenticationError(
                code="invalid_api_key",
                message="The provided API key is invalid or has been revoked",
            )

        # Get customer (for status check)
        customer = get_customer_by_api_key(db, api_key)
    except AuthenticationError:
        raise
    except Exception as e:
        logger.error(f"Database error during API key validation: {e}")
        raise AuthenticationError(
            code="internal_error",
            message="An error occurred while validating your API key",
        )

    if not customer:
        logger.warning(f"Invalid API key attempt (hash: {_hash_api_key_for_logging(api_key)})")
        raise AuthenticationError(
            code="invalid_api_key",
            message="The provided API key is invalid or has been revoked",
        )

    # Check if customer status is active or trial (both should have API access)
    allowed_statuses = [CustomerStatus.active, CustomerStatus.trial]
    if customer.status not in allowed_statuses:
        logger.warning(
            f"Inactive customer attempted access: customer_id={customer.id}, "
            f"status={customer.status.value}"
        )
        raise AuthenticationError(
            code="invalid_api_key",
            message=f"Your account is {customer.status.value}. Please contact support.",
        )

    logger.info(
        f"API key validated successfully for customer {customer.id} "
        f"(tier={customer.tier.value}), user_id={api_key_obj.user_id}"
    )

    return {
        "api_key": api_key,
        "customer_id": customer.id,
        "user_id": api_key_obj.user_id,  # NEW: Include user_id for multi-server support
        "tier": customer.tier.value,
    }


# Dependency for routes that require authentication
async def require_api_key(
    request: Request,
    customer_info: dict = Depends(validate_api_key),
) -> dict:
    """
    FastAPI dependency to require API key authentication.

    Usage:
        @app.get("/protected")
        async def protected_route(auth: dict = Depends(require_api_key)):
            customer_id = auth["customer_id"]
            ...

    Args:
        request: FastAPI request object (for rate limiting)
        customer_info: Customer info from validate_api_key

    Returns:
        Customer information dictionary
    """
    # Store customer info in request state for rate limiter
    request.state.customer_info = customer_info

    return customer_info
