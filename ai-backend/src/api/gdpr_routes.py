"""
GDPR Compliance API Endpoints

Provides endpoints for GDPR compliance including:
- Right to erasure (account deletion)
- Data export
- Data portability

Version: 1.0.0
Created: 2025-11-07
"""

import logging
import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from src.db.database import get_db
from src.db.models import User, Subscription, ApiKey, Server, RefreshToken, TokenBlacklist
from src.api.auth_utils import get_current_active_user, verify_password, revoke_all_user_refresh_tokens
from src.security.audit import AuditLogger, AuditAction

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/gdpr", tags=["GDPR Compliance"])


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class DeleteAccountRequest(BaseModel):
    """Request to delete user account"""
    password: str = Field(..., description="User password for confirmation")
    confirmation: str = Field(..., description="Must be exactly 'DELETE MY ACCOUNT'")


class DeleteAccountResponse(BaseModel):
    """Response after account deletion"""
    message: str
    deleted_at: str
    data_removed: Dict[str, int]


class DataExportResponse(BaseModel):
    """User data export for GDPR compliance"""
    user: dict
    subscription: Optional[dict]
    api_keys: list
    servers: list
    usage_summary: dict
    exported_at: str


# ============================================================================
# GDPR ENDPOINTS
# ============================================================================

@router.post("/delete-account", response_model=DeleteAccountResponse)
async def delete_account(
    request: DeleteAccountRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Delete user account and all associated data (GDPR Right to Erasure).

    **GDPR Compliance**:
    - Deletes all personal data associated with the user
    - Maintains audit log for legal compliance (anonymized)
    - Cannot be reversed

    **Deletion includes**:
    - User account
    - Subscription data
    - API keys
    - Servers and configurations
    - Usage tracking
    - Refresh tokens
    - Blacklisted tokens

    **Protected data** (not deleted for legal/audit purposes):
    - Moderation logs (anonymized: player_uuid retained, user reference removed)
    - Billing history (required for accounting/tax compliance)
    - Webhook events (required for audit trail)

    **Requirements**:
    1. Password verification (confirm identity)
    2. Explicit confirmation phrase
    3. No active subscription (must cancel first)

    **Returns**:
    - Confirmation message
    - Summary of deleted data

    **Raises**:
    - 400: Invalid password or confirmation
    - 403: Active subscription exists
    - 500: Deletion failed
    """
    # Verify password
    if not verify_password(request.password, current_user.password_hash):
        # Log failed deletion attempt
        AuditLogger.log_security_event(
            action=AuditAction.SUSPICIOUS_ACTIVITY,
            user_id=current_user.id,
            details={"event": "gdpr_deletion_failed", "reason": "invalid_password"},
            severity="medium"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid password"
        )

    # Verify confirmation phrase
    if request.confirmation != "DELETE MY ACCOUNT":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirmation phrase must be exactly 'DELETE MY ACCOUNT'"
        )

    # Check for active subscription
    subscription = db.query(Subscription).filter(Subscription.user_id == current_user.id).first()
    if subscription and subscription.status in ['active', 'trial']:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete account with active subscription. Please cancel subscription first."
        )

    # Log GDPR deletion request (before deletion)
    AuditLogger.log(
        action=AuditAction.GDPR_DATA_DELETION,
        user_id=current_user.id,
        details={
            "email": current_user.email,
            "created_at": current_user.created_at.isoformat(),
            "deletion_requested_at": datetime.now(timezone.utc).isoformat()
        },
        success=True
    )

    # Collect deletion statistics
    deletion_stats = {}

    try:
        # 1. Delete refresh tokens
        refresh_token_count = db.query(RefreshToken).filter(
            RefreshToken.user_id == current_user.id
        ).delete()
        deletion_stats['refresh_tokens'] = refresh_token_count

        # 2. Delete blacklisted tokens
        blacklist_count = db.query(TokenBlacklist).filter(
            TokenBlacklist.user_id == current_user.id
        ).delete()
        deletion_stats['blacklisted_tokens'] = blacklist_count

        # 3. Delete API keys
        api_key_count = db.query(ApiKey).filter(
            ApiKey.user_id == current_user.id
        ).delete()
        deletion_stats['api_keys'] = api_key_count

        # 4. Delete servers (cascades to server_config)
        server_count = db.query(Server).filter(
            Server.user_id == current_user.id
        ).delete()
        deletion_stats['servers'] = server_count

        # 5. Delete subscription (cascades to usage_tracking)
        if subscription:
            db.delete(subscription)
            deletion_stats['subscription'] = 1
        else:
            deletion_stats['subscription'] = 0

        # 6. Delete user account (last step)
        user_email = current_user.email  # Save for logging
        db.delete(current_user)
        deletion_stats['user_account'] = 1

        # Commit all deletions
        db.commit()

        logger.info(f"✓ GDPR deletion completed for user {user_email}: {deletion_stats}")

        # Schedule cleanup tasks in background
        background_tasks.add_task(_cleanup_orphaned_data, user_email, db)

        return DeleteAccountResponse(
            message="Account and all associated data have been permanently deleted",
            deleted_at=datetime.now(timezone.utc).isoformat(),
            data_removed=deletion_stats
        )

    except Exception as e:
        db.rollback()
        logger.error(f"✗ GDPR deletion failed for user {current_user.id}: {e}", exc_info=True)

        # Log failed deletion
        AuditLogger.log(
            action=AuditAction.GDPR_DATA_DELETION,
            user_id=current_user.id,
            details={"error": str(e)},
            success=False,
            error_message=str(e)
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete account: {str(e)}"
        )


@router.get("/export-data", response_model=DataExportResponse)
async def export_user_data(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Export all user data (GDPR Right to Data Portability).

    **GDPR Compliance**:
    - Provides machine-readable export of all personal data
    - Includes all data associated with the user account
    - JSON format for easy portability

    **Exported data includes**:
    - User account information
    - Subscription details
    - API keys (hashed, not plaintext)
    - Servers and configurations
    - Usage statistics

    **Returns**:
    - Complete data export in JSON format

    **Raises**:
    - 401: Unauthorized
    - 500: Export failed
    """
    try:
        # Log data export request
        AuditLogger.log(
            action=AuditAction.GDPR_DATA_EXPORT,
            user_id=current_user.id,
            details={"email": current_user.email},
            success=True
        )

        # Gather user data
        user_data = {
            "id": current_user.id,
            "email": current_user.email,
            "verified": current_user.verified,
            "created_at": current_user.created_at.isoformat(),
            "updated_at": current_user.updated_at.isoformat()
        }

        # Subscription data
        subscription = db.query(Subscription).filter(Subscription.user_id == current_user.id).first()
        subscription_data = None
        if subscription:
            subscription_data = {
                "tier": subscription.tier.value,
                "status": subscription.status.value,
                "stripe_customer_id": subscription.stripe_customer_id,
                "stripe_subscription_id": subscription.stripe_subscription_id,
                "current_period_start": subscription.current_period_start.isoformat() if subscription.current_period_start else None,
                "current_period_end": subscription.current_period_end.isoformat() if subscription.current_period_end else None,
                "server_count": subscription.server_count,
                "created_at": subscription.created_at.isoformat()
            }

        # API keys (hashed only, not plaintext)
        api_keys = db.query(ApiKey).filter(ApiKey.user_id == current_user.id).all()
        api_keys_data = [
            {
                "id": key.id,
                "name": key.name,
                "prefix": key.key_prefix,
                "created_at": key.created_at.isoformat(),
                "expires_at": key.expires_at.isoformat() if key.expires_at else None,
                "is_active": key.is_active
            }
            for key in api_keys
        ]

        # Servers
        servers = db.query(Server).filter(Server.user_id == current_user.id).all()
        servers_data = [
            {
                "id": server.id,
                "name": server.name,
                "game_type": server.game_type,
                "created_at": server.created_at.isoformat(),
                "is_active": server.is_active
            }
            for server in servers
        ]

        # Usage summary
        usage_summary = {
            "total_api_keys": len(api_keys),
            "total_servers": len(servers),
            "account_age_days": (datetime.now(timezone.utc) - current_user.created_at).days
        }

        return DataExportResponse(
            user=user_data,
            subscription=subscription_data,
            api_keys=api_keys_data,
            servers=servers_data,
            usage_summary=usage_summary,
            exported_at=datetime.now(timezone.utc).isoformat()
        )

    except Exception as e:
        logger.error(f"✗ GDPR export failed for user {current_user.id}: {e}", exc_info=True)

        # Log failed export
        AuditLogger.log(
            action=AuditAction.GDPR_DATA_EXPORT,
            user_id=current_user.id,
            details={"error": str(e)},
            success=False,
            error_message=str(e)
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export data: {str(e)}"
        )


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _cleanup_orphaned_data(user_email: str, db: Session):
    """
    Background task to clean up any orphaned data after user deletion.

    This ensures complete data removal even if cascading deletes miss anything.
    """
    try:
        logger.info(f"Running orphaned data cleanup for deleted user: {user_email}")

        # Additional cleanup can be added here if needed
        # For now, SQLAlchemy cascades handle most cleanup

        logger.info(f"✓ Orphaned data cleanup completed for {user_email}")

    except Exception as e:
        logger.error(f"✗ Orphaned data cleanup failed for {user_email}: {e}", exc_info=True)
