"""
API Key Management Endpoints
Version: 1.0.0
Created: 2025-10-26

This module provides secure self-service API key management for customers.
Includes audit logging, rate limiting, and security best practices.
"""

from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, validator
import logging

from src.api.auth import require_api_key
from src.api.auth_utils import get_current_active_user
from src.api.rate_limiter import limiter
from src.db.database import get_db
from src.db.models import ApiKey, Customer, User
from src.db.crud import (
    create_api_key,
    get_api_keys_for_customer,
    create_api_key_for_user,
    get_api_keys_for_user,
    deactivate_api_key
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/account", tags=["Account Management"])


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class ApiKeyCreate(BaseModel):
    """Request to create a new API key."""
    name: str = Field(..., min_length=1, max_length=100, description="Key name (e.g., 'Production Server 1')")
    description: Optional[str] = Field(None, max_length=500, description="Optional description")
    prefix: str = Field("sk_live", description="Key prefix")

    @validator('name')
    def validate_name(cls, v):
        """Validate key name."""
        if not v or v.isspace():
            raise ValueError('Name cannot be empty or whitespace')
        return v.strip()

    @validator('prefix')
    def validate_prefix(cls, v):
        """Validate key prefix."""
        valid_prefixes = ['sk_live', 'sk_test']
        if v not in valid_prefixes:
            raise ValueError(f'Prefix must be one of: {", ".join(valid_prefixes)}')
        return v


class ApiKeyUpdate(BaseModel):
    """Request to update API key metadata."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)

    @validator('name')
    def validate_name(cls, v):
        """Validate key name if provided."""
        if v is not None:
            if not v or v.isspace():
                raise ValueError('Name cannot be empty or whitespace')
            return v.strip()
        return v


class ApiKeyInfo(BaseModel):
    """API key information (without the actual key)."""
    id: int
    name: str
    description: Optional[str]
    key_prefix: str
    is_active: bool
    created_at: datetime
    last_used_at: Optional[datetime]
    expires_at: Optional[datetime]

    class Config:
        from_attributes = True


class ApiKeyCreated(BaseModel):
    """Response after creating a new API key."""
    success: bool
    message: str
    api_key: str = Field(..., description="The plaintext API key (only shown once!)")
    key_info: ApiKeyInfo

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "API key created successfully. Save this key now - you won't be able to see it again!",
                "api_key": "sk_live_EXAMPLE_xxxxxxxx",
                "key_info": {
                    "id": 1,
                    "name": "Production Server 1",
                    "description": "Main production server",
                    "key_prefix": "sk_live_EXAMPLExxxx",
                    "is_active": True,
                    "created_at": "2025-10-26T10:00:00Z",
                    "last_used_at": None,
                    "expires_at": None
                }
            }
        }


class ApiKeyList(BaseModel):
    """List of API keys."""
    keys: List[ApiKeyInfo]
    total: int
    active: int


class ApiKeyResponse(BaseModel):
    """Generic response for key operations."""
    success: bool
    message: str
    key_info: Optional[ApiKeyInfo] = None


# ============================================================================
# AUDIT LOGGING
# ============================================================================

def log_api_key_action(
    db: Session,
    customer_id: int,
    action: str,
    key_id: Optional[int] = None,
    key_name: Optional[str] = None,
    details: Optional[str] = None
):
    """
    Log API key management actions for audit trail.

    In production, this would write to a separate audit_logs table.
    For now, we log to application logs.

    Args:
        db: Database session
        customer_id: Customer performing the action
        action: Action type (create, update, revoke, list)
        key_id: Optional key ID
        key_name: Optional key name
        details: Optional additional details
    """
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "customer_id": customer_id,
        "action": action,
        "key_id": key_id,
        "key_name": key_name,
        "details": details
    }

    logger.info(f"API Key Audit: {action}", extra=log_entry)

    # TODO: In production, write to audit_logs table:
    # audit_log = AuditLog(
    #     customer_id=customer_id,
    #     action=action,
    #     resource_type="api_key",
    #     resource_id=key_id,
    #     details=details
    # )
    # db.add(audit_log)
    # db.commit()


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_api_key_by_id(db: Session, key_id: int, customer_id: int) -> Optional[ApiKey]:
    """
    Get an API key by ID with authorization check.

    Args:
        db: Database session
        key_id: Key ID
        customer_id: Customer ID for authorization

    Returns:
        ApiKey object or None
    """
    return db.query(ApiKey).filter(
        ApiKey.id == key_id,
        ApiKey.customer_id == customer_id
    ).first()


def update_api_key_metadata(
    db: Session,
    key_id: int,
    name: Optional[str] = None,
    description: Optional[str] = None
) -> Optional[ApiKey]:
    """
    Update API key metadata (name, description).

    Args:
        db: Database session
        key_id: Key ID
        name: Optional new name
        description: Optional new description

    Returns:
        Updated ApiKey object or None
    """
    api_key = db.query(ApiKey).filter(ApiKey.id == key_id).first()
    if not api_key:
        return None

    if name is not None:
        api_key.name = name
    if description is not None:
        api_key.description = description

    db.commit()
    db.refresh(api_key)

    return api_key


def check_key_generation_limit(db: Session, customer_id: int, hours: int = 1, limit: int = 10) -> bool:
    """
    Check if customer has exceeded key generation rate limit.

    Args:
        db: Database session
        customer_id: Customer ID
        hours: Time window in hours
        limit: Maximum keys allowed in time window

    Returns:
        True if within limit, False if exceeded
    """
    since = datetime.utcnow() - timedelta(hours=hours)

    recent_keys = db.query(ApiKey).filter(
        ApiKey.customer_id == customer_id,
        ApiKey.created_at >= since
    ).count()

    return recent_keys < limit


# ============================================================================
# API ENDPOINTS
# ============================================================================

@router.post("/keys", response_model=ApiKeyCreated, status_code=status.HTTP_201_CREATED)
async def create_api_key_endpoint(
    key_data: ApiKeyCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Create a new API key for the authenticated customer.

    **Security Features:**
    - Rate limited to 10 keys per hour
    - Additional check: max 10 keys per hour in database
    - Plaintext key only shown once (never stored)
    - SHA-256 hashing for secure storage
    - Audit logging of creation

    **Request Body:**
    - `name`: Friendly name for the key (required, 1-100 chars)
    - `description`: Optional description (max 500 chars)
    - `prefix`: Key prefix ('sk_live' or 'sk_test', default: 'sk_live')

    **Response:**
    - `api_key`: The plaintext key (SAVE THIS NOW!)
    - `key_info`: Key metadata

    **Important:**
    ⚠️ The API key is only shown once. Save it immediately in a secure location.

    **Example:**
    ```json
    POST /v1/account/keys
    {
        "name": "Production Server 1",
        "description": "Main production server",
        "prefix": "sk_live"
    }
    ```
    """
    # Additional rate limit check (database level) - check by user_id
    # Count recent API keys for this user
    from datetime import datetime, timedelta
    since = datetime.utcnow() - timedelta(hours=1)
    recent_keys = db.query(ApiKey).filter(
        ApiKey.user_id == current_user.id,
        ApiKey.created_at >= since
    ).count()

    if recent_keys >= 10:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. You can create maximum 10 API keys per hour. Please try again later."
        )

    try:
        # Create the API key (auto-creates Customer if needed)
        api_key_obj, plaintext_key = create_api_key_for_user(
            db=db,
            user=current_user,
            name=key_data.name,
            description=key_data.description,
            prefix=key_data.prefix
        )

        # Log the action (use customer_id from created key)
        if api_key_obj.customer_id:
            log_api_key_action(
                db=db,
                customer_id=api_key_obj.customer_id,
                action="create",
                key_id=api_key_obj.id,
                key_name=key_data.name,
                details=f"Created {key_data.prefix} key: {key_data.name}"
            )

        logger.info(
            f"User {current_user.id} created new API key",
            extra={"user_id": current_user.id, "key_id": api_key_obj.id, "key_name": key_data.name}
        )

        # Return response with plaintext key (only time it's shown!)
        return ApiKeyCreated(
            success=True,
            message="API key created successfully. Save this key now - you won't be able to see it again!",
            api_key=plaintext_key,
            key_info=ApiKeyInfo.from_orm(api_key_obj)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Failed to create API key: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create API key. Please try again."
        )


@router.get("/keys", response_model=ApiKeyList)
async def list_api_keys(
    include_inactive: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    List all API keys for the authenticated customer.

    Returns key metadata without exposing the actual keys.
    Shows key prefix for identification.

    **Query Parameters:**
    - `include_inactive`: Include revoked keys (default: false)

    **Response:**
    - `keys`: List of API key metadata
    - `total`: Total number of keys
    - `active`: Number of active keys

    **Security:**
    - Only returns keys owned by authenticated customer
    - Never returns plaintext keys
    - Shows key prefix for identification

    **Example:**
    ```
    GET /v1/account/keys?include_inactive=false
    ```
    """
    try:
        # Get keys for user
        keys = get_api_keys_for_user(
            db=db,
            user_id=current_user.id,
            active_only=not include_inactive
        )

        # Convert to response models
        key_infos = [ApiKeyInfo.from_orm(key) for key in keys]

        # Count active keys
        active_count = sum(1 for key in keys if key.is_active)

        # Log the action (use customer_id from first key if available)
        if keys and keys[0].customer_id:
            log_api_key_action(
                db=db,
                customer_id=keys[0].customer_id,
                action="list",
                details=f"Listed {len(keys)} keys (include_inactive={include_inactive})"
            )

        logger.info(
            f"User {current_user.id} listed API keys",
            extra={"user_id": current_user.id, "total_keys": len(keys), "active_keys": active_count}
        )

        return ApiKeyList(
            keys=key_infos,
            total=len(keys),
            active=active_count
        )

    except Exception as e:
        logger.error(f"Failed to list API keys: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve API keys. Please try again."
        )


@router.patch("/keys/{key_id}", response_model=ApiKeyResponse)
async def update_api_key(
    key_id: int,
    key_data: ApiKeyUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update API key metadata (name and/or description).

    Does not allow changing the actual API key or reactivating revoked keys.

    **Path Parameters:**
    - `key_id`: The ID of the key to update

    **Request Body:**
    - `name`: New name (optional, 1-100 chars)
    - `description`: New description (optional, max 500 chars)

    **Security:**
    - Can only update keys owned by authenticated customer
    - Cannot update revoked keys
    - Cannot change the actual API key

    **Errors:**
    - `404`: Key not found or not owned by customer
    - `400`: Key is revoked

    **Example:**
    ```json
    PATCH /v1/account/keys/123
    {
        "name": "Production Server 1 (Updated)",
        "description": "Updated description"
    }
    ```
    """
    # Get key with authorization check (verify it belongs to this user)
    api_key = db.query(ApiKey).filter(
        ApiKey.id == key_id,
        ApiKey.user_id == current_user.id
    ).first()

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"API key {key_id} not found"
        )

    # Don't allow updating revoked keys
    if not api_key.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"API key {key_id} is revoked and cannot be updated"
        )

    # Check if anything to update
    if key_data.name is None and key_data.description is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must provide at least one field to update (name or description)"
        )

    try:
        # Update the key
        updated_key = update_api_key_metadata(
            db=db,
            key_id=key_id,
            name=key_data.name,
            description=key_data.description
        )

        # Log the action
        changes = []
        if key_data.name:
            changes.append(f"name: {key_data.name}")
        if key_data.description:
            changes.append(f"description: {key_data.description}")

        if updated_key.customer_id:
            log_api_key_action(
                db=db,
                customer_id=updated_key.customer_id,
                action="update",
                key_id=key_id,
                key_name=updated_key.name,
                details=f"Updated {', '.join(changes)}"
            )

        logger.info(
            f"User {current_user.id} updated API key {key_id}",
            extra={"user_id": current_user.id, "key_id": key_id, "changes": changes}
        )

        return ApiKeyResponse(
            success=True,
            message="API key updated successfully",
            key_info=ApiKeyInfo.from_orm(updated_key)
        )

    except Exception as e:
        logger.error(f"Failed to update API key: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update API key. Please try again."
        )


@router.delete("/keys/{key_id}", response_model=ApiKeyResponse)
async def revoke_api_key(
    key_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Revoke (deactivate) an API key.

    This is a soft delete - the key is marked as inactive but not deleted from the database.
    Revoked keys cannot be reactivated (create a new key instead).

    **Path Parameters:**
    - `key_id`: The ID of the key to revoke

    **Security:**
    - Can only revoke keys owned by authenticated customer
    - Soft delete (audit trail preserved)
    - Immediate effect (key stops working instantly)

    **Important:**
    ⚠️ This action cannot be undone. You'll need to create a new key if needed.

    **Errors:**
    - `404`: Key not found or not owned by customer
    - `400`: Key is already revoked

    **Example:**
    ```
    DELETE /v1/account/keys/123
    ```
    """
    # Get key with authorization check (verify it belongs to this user)
    api_key = db.query(ApiKey).filter(
        ApiKey.id == key_id,
        ApiKey.user_id == current_user.id
    ).first()

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"API key {key_id} not found"
        )

    # Check if already revoked
    if not api_key.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"API key {key_id} is already revoked"
        )

    try:
        # Deactivate the key
        revoked_key = deactivate_api_key(db, key_id)

        # Log the action
        if revoked_key.customer_id:
            log_api_key_action(
                db=db,
                customer_id=revoked_key.customer_id,
                action="revoke",
                key_id=key_id,
                key_name=revoked_key.name,
                details=f"Revoked key: {revoked_key.name}"
            )

        logger.info(
            f"User {current_user.id} revoked API key {key_id}",
            extra={"user_id": current_user.id, "key_id": key_id, "key_name": revoked_key.name}
        )

        return ApiKeyResponse(
            success=True,
            message="API key revoked successfully. This action cannot be undone.",
            key_info=ApiKeyInfo.from_orm(revoked_key)
        )

    except Exception as e:
        logger.error(f"Failed to revoke API key: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to revoke API key. Please try again."
        )
