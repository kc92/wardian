"""
Security Audit Logging
Version: 1.1.0
Created: 2025-11-07
Updated: 2025-11-24

Comprehensive audit trail for security-sensitive operations.

Logs:
- Authentication attempts (success/failure)
- API key creation/rotation/deletion
- Configuration changes
- Player bans/unbans
- Data access patterns
- Permission changes
- Anomalous activity

Compliance:
- SOC 2 requirements
- GDPR audit trail
- PCI-DSS logging standards

Storage:
- Application logs (structured JSON)
- Database audit_logs table
- Real-time WebSocket notifications (optional)
"""

import logging
import json
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from functools import wraps
from fastapi import Request
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


# Action to category mapping
ACTION_CATEGORIES = {
    # Authentication
    "login_success": "authentication",
    "login_failure": "authentication",
    "logout": "authentication",
    "api_key_created": "authentication",
    "api_key_deleted": "authentication",
    "api_key_rotated": "authentication",

    # Authorization
    "permission_granted": "authorization",
    "permission_denied": "authorization",
    "role_changed": "authorization",

    # Player Management
    "player_banned": "moderation",
    "player_unbanned": "moderation",
    "player_muted": "moderation",
    "player_unmuted": "moderation",
    "player_kicked": "moderation",
    "player_note_added": "moderation",
    "player_warned": "moderation",

    # Configuration
    "config_updated": "config",
    "prefilter_config_changed": "config",
    "server_added": "config",
    "server_removed": "config",

    # Data Access
    "data_exported": "data_access",
    "bulk_data_access": "data_access",
    "sensitive_data_viewed": "data_access",

    # Security Events
    "rate_limit_exceeded": "security",
    "usage_limit_exceeded": "security",
    "cost_anomaly_detected": "security",
    "suspicious_activity": "security",
    "security_alert": "security",

    # GDPR Compliance
    "gdpr_data_export": "compliance",
    "gdpr_data_deletion": "compliance",
    "gdpr_consent_updated": "compliance",

    # System
    "manual_review_approved": "moderation",
    "manual_review_rejected": "moderation",
    "emergency_kill_switch": "system",
}


def get_category_for_action(action: str) -> str:
    """Get the category for a given action."""
    return ACTION_CATEGORIES.get(action, "system")


class AuditAction(str, Enum):
    """Enumeration of auditable actions."""

    # Authentication
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    LOGOUT = "logout"
    API_KEY_CREATED = "api_key_created"
    API_KEY_DELETED = "api_key_deleted"
    API_KEY_ROTATED = "api_key_rotated"

    # Authorization
    PERMISSION_GRANTED = "permission_granted"
    PERMISSION_DENIED = "permission_denied"
    ROLE_CHANGED = "role_changed"

    # Player Management
    PLAYER_BANNED = "player_banned"
    PLAYER_UNBANNED = "player_unbanned"
    PLAYER_MUTED = "player_muted"
    PLAYER_UNMUTED = "player_unmuted"
    PLAYER_KICKED = "player_kicked"
    PLAYER_NOTE_ADDED = "player_note_added"

    # Configuration
    CONFIG_UPDATED = "config_updated"
    PREFILTER_CONFIG_CHANGED = "prefilter_config_changed"
    SERVER_ADDED = "server_added"
    SERVER_REMOVED = "server_removed"

    # Data Access
    DATA_EXPORTED = "data_exported"
    BULK_DATA_ACCESS = "bulk_data_access"
    SENSITIVE_DATA_VIEWED = "sensitive_data_viewed"

    # Security Events
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    USAGE_LIMIT_EXCEEDED = "usage_limit_exceeded"
    COST_ANOMALY_DETECTED = "cost_anomaly_detected"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    SECURITY_ALERT = "security_alert"

    # GDPR Compliance
    GDPR_DATA_EXPORT = "gdpr_data_export"
    GDPR_DATA_DELETION = "gdpr_data_deletion"
    GDPR_CONSENT_UPDATED = "gdpr_consent_updated"

    # System
    MANUAL_REVIEW_APPROVED = "manual_review_approved"
    MANUAL_REVIEW_REJECTED = "manual_review_rejected"
    EMERGENCY_KILL_SWITCH = "emergency_kill_switch"


class AuditLogger:
    """
    Centralized audit logging system.

    Logs to:
    1. Application logs (structured JSON)
    2. Database audit_logs table
    3. External SIEM (optional)
    """

    @staticmethod
    def log(
        action: AuditAction,
        user_id: Optional[int] = None,
        customer_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        resource_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        db: Optional[Session] = None,
        actor_email: Optional[str] = None,
        server_id: Optional[int] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None
    ):
        """
        Log an audit event.

        Args:
            action: Action being performed
            user_id: ID of user performing action
            customer_id: ID of customer affected
            resource_type: Type of resource (player, config, etc.)
            resource_id: ID of resource affected
            resource_name: Display name of resource
            details: Additional context
            ip_address: Client IP address
            user_agent: Client user agent
            success: Whether action succeeded
            error_message: Error message if failed
            db: Optional database session for persistence
            actor_email: Optional email of the actor
            server_id: Optional server FK ID
            old_value: Previous value (for change tracking)
            new_value: New value (for change tracking)
        """
        action_value = action.value if isinstance(action, AuditAction) else action
        category = get_category_for_action(action_value)

        audit_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action_value,
            "category": category,
            "user_id": user_id,
            "customer_id": customer_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "resource_name": resource_name,
            "success": success,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "details": details or {},
            "error_message": error_message
        }

        # Log as structured JSON
        log_level = logging.INFO if success else logging.WARNING

        logger.log(
            log_level,
            f"AUDIT: {action_value}",
            extra={"audit_entry": audit_entry}
        )

        # Write to database if session provided
        if db is not None:
            try:
                from ..db.crud import create_audit_log

                # Build description from details
                description = None
                if details:
                    desc_parts = []
                    for key, val in details.items():
                        if val is not None:
                            desc_parts.append(f"{key}: {val}")
                    if desc_parts:
                        description = ", ".join(desc_parts)

                create_audit_log(
                    db=db,
                    action=action_value,
                    category=category,
                    actor_type="user" if user_id else "system",
                    actor_id=user_id,
                    actor_email=actor_email,
                    target_type=resource_type,
                    target_id=resource_id,
                    target_name=resource_name,
                    description=description,
                    server_id=server_id,
                    customer_id=str(customer_id) if customer_id else None,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    old_value=old_value,
                    new_value=new_value,
                    metadata=details,
                    success=success,
                    error_message=error_message
                )
            except Exception as e:
                logger.error(f"Failed to write audit log to database: {e}")

    @staticmethod
    def log_authentication(
        success: bool,
        user_id: Optional[int] = None,
        email: Optional[str] = None,
        ip_address: Optional[str] = None,
        error_message: Optional[str] = None,
        db: Optional[Session] = None
    ):
        """Log authentication attempt."""
        AuditLogger.log(
            action=AuditAction.LOGIN_SUCCESS if success else AuditAction.LOGIN_FAILURE,
            user_id=user_id,
            actor_email=email,
            details={"email": email},
            ip_address=ip_address,
            success=success,
            error_message=error_message,
            db=db
        )

    @staticmethod
    def log_api_key_action(
        action: AuditAction,
        user_id: int,
        customer_id: int,
        api_key_id: int,
        api_key_prefix: str,
        ip_address: Optional[str] = None,
        db: Optional[Session] = None,
        actor_email: Optional[str] = None
    ):
        """Log API key creation/rotation/deletion."""
        AuditLogger.log(
            action=action,
            user_id=user_id,
            customer_id=customer_id,
            resource_type="api_key",
            resource_id=str(api_key_id),
            resource_name=api_key_prefix,
            details={"key_prefix": api_key_prefix},
            ip_address=ip_address,
            db=db,
            actor_email=actor_email
        )

    @staticmethod
    def log_player_action(
        action: AuditAction,
        user_id: int,
        customer_id: int,
        player_uuid: str,
        player_name: Optional[str] = None,
        reason: Optional[str] = None,
        duration: Optional[str] = None,
        ip_address: Optional[str] = None,
        db: Optional[Session] = None,
        actor_email: Optional[str] = None,
        server_id: Optional[int] = None
    ):
        """Log player moderation action (ban, mute, etc.)."""
        AuditLogger.log(
            action=action,
            user_id=user_id,
            customer_id=customer_id,
            resource_type="player",
            resource_id=player_uuid,
            resource_name=player_name,
            details={
                "player_name": player_name,
                "reason": reason,
                "duration": duration
            },
            ip_address=ip_address,
            db=db,
            actor_email=actor_email,
            server_id=server_id
        )

    @staticmethod
    def log_config_change(
        user_id: int,
        customer_id: int,
        config_type: str,
        changes: Dict[str, Any],
        ip_address: Optional[str] = None,
        db: Optional[Session] = None,
        actor_email: Optional[str] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None
    ):
        """Log configuration change."""
        AuditLogger.log(
            action=AuditAction.CONFIG_UPDATED,
            user_id=user_id,
            customer_id=customer_id,
            resource_type="config",
            resource_id=config_type,
            resource_name=config_type,
            details={"changes": changes},
            ip_address=ip_address,
            db=db,
            actor_email=actor_email,
            old_value=old_value,
            new_value=new_value
        )

    @staticmethod
    def log_security_event(
        action: AuditAction,
        customer_id: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        severity: str = "medium",
        db: Optional[Session] = None
    ):
        """Log security-related event."""
        AuditLogger.log(
            action=action,
            customer_id=customer_id,
            details={
                **(details or {}),
                "severity": severity
            },
            ip_address=ip_address,
            success=False,  # Security events are typically failures
            db=db
        )


def audit_log(action: AuditAction, resource_type: Optional[str] = None):
    """
    Decorator to automatically audit log function calls.

    Usage:
        @audit_log(AuditAction.PLAYER_BANNED, resource_type="player")
        async def ban_player(player_uuid: str, ...):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract request context if available
            request = None
            user = None

            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break

            # Try to get user from kwargs
            if 'user' in kwargs:
                user = kwargs['user']

            # Call original function
            try:
                result = await func(*args, **kwargs)

                # Log success
                AuditLogger.log(
                    action=action,
                    user_id=user.get('user_id') if user else None,
                    customer_id=user.get('customer_id') if user else None,
                    resource_type=resource_type,
                    ip_address=request.client.host if request else None,
                    user_agent=request.headers.get('user-agent') if request else None,
                    success=True
                )

                return result

            except Exception as e:
                # Log failure
                AuditLogger.log(
                    action=action,
                    user_id=user.get('user_id') if user else None,
                    customer_id=user.get('customer_id') if user else None,
                    resource_type=resource_type,
                    ip_address=request.client.host if request else None,
                    user_agent=request.headers.get('user-agent') if request else None,
                    success=False,
                    error_message=str(e)
                )

                raise

        return wrapper
    return decorator


def get_client_ip(request: Request) -> str:
    """
    Extract client IP address from request.

    Handles X-Forwarded-For header for proxy/load balancer setups.
    """
    # Check X-Forwarded-For header (from load balancer)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Take first IP (client IP, not proxy IPs)
        return forwarded_for.split(",")[0].strip()

    # Check X-Real-IP header
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip

    # Fallback to direct client IP
    return request.client.host if request.client else "unknown"


# Initialize audit logger
logger.info("Security audit logging initialized")
