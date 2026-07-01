"""
WebSocket Action Pusher for Plugin Communication
Version: 1.0.0
Created: 2025-11-24

Handles pushing moderation actions to plugins via WebSocket for
immediate execution, with fallback to queue-based polling.

Features:
- WebSocket push for instant action execution
- Automatic fallback to PendingAction queue
- Plugin online status tracking
- Action acknowledgment handling
"""

import logging
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from .events import EventType, EventBuilder, publish_to_plugin
from .connection_manager import get_connection_manager

logger = logging.getLogger(__name__)


async def push_action_to_plugin(
    server_identifier: str,
    action_id: int,
    action_type: str,
    player_uuid: str,
    player_name: str,
    reason: str,
    duration: Optional[str] = None,
    expires_at: Optional[datetime] = None,
    action_params: Optional[Dict[str, Any]] = None,
    priority: int = 5,
    connection_manager=None
) -> bool:
    """
    Push an action to a plugin via WebSocket for immediate execution.

    Args:
        server_identifier: Plugin server identifier
        action_id: Action ID in database
        action_type: Type of action (ban, kick, mute, etc.)
        player_uuid: Target player UUID
        player_name: Target player name
        reason: Action reason
        duration: Duration string (e.g., "1h", "7d")
        expires_at: Expiration timestamp
        action_params: Additional action parameters
        priority: Action priority (1=highest, 10=lowest)
        connection_manager: Optional connection manager

    Returns:
        bool: True if action was pushed successfully, False if plugin offline
    """
    if connection_manager is None:
        connection_manager = await get_connection_manager()

    # Check if plugin is online
    is_online = await connection_manager.is_plugin_online(server_identifier)
    if not is_online:
        logger.info(f"Plugin {server_identifier} is offline, action will be queued")
        return False

    # Build action event
    event_data = EventBuilder.execute_action(
        action_id=action_id,
        action_type=action_type,
        player_uuid=player_uuid,
        player_name=player_name,
        reason=reason,
        duration=duration,
        expires_at=expires_at.isoformat() if expires_at else None,
        action_params=action_params,
        priority=priority
    )

    # Send to plugin
    success = await publish_to_plugin(
        server_identifier=server_identifier,
        event_type=EventType.EXECUTE_ACTION,
        data=event_data,
        connection_manager=connection_manager
    )

    if success:
        logger.info(f"Action {action_id} ({action_type}) pushed to plugin {server_identifier}")
    else:
        logger.warning(f"Failed to push action {action_id} to plugin {server_identifier}")

    return success


async def get_plugin_status(server_identifier: str) -> Dict[str, Any]:
    """
    Get status of a plugin connection.

    Args:
        server_identifier: Plugin server identifier

    Returns:
        dict: Plugin status information
    """
    connection_manager = await get_connection_manager()

    is_online = await connection_manager.is_plugin_online(server_identifier)

    return {
        "server_identifier": server_identifier,
        "online": is_online,
        "checked_at": datetime.utcnow().isoformat()
    }


async def get_all_plugin_statuses() -> Dict[str, Dict[str, Any]]:
    """
    Get status of all known plugins.

    Returns:
        dict: Map of server_identifier -> status
    """
    connection_manager = await get_connection_manager()

    online_plugins = connection_manager.get_online_plugins()

    return {
        plugin_id: {
            "online": True,
            "server_identifier": plugin_id
        }
        for plugin_id in online_plugins
    }


async def notify_dashboard_of_action(
    user_id: int,
    action_id: int,
    action_type: str,
    player_name: str,
    status: str,
    server_id: Optional[int] = None,
    error_message: Optional[str] = None
):
    """
    Notify dashboard user about action status change.

    Args:
        user_id: User ID to notify
        action_id: Action ID
        action_type: Type of action
        player_name: Target player name
        status: Action status (created, executing, completed, failed)
        server_id: Server ID (optional)
        error_message: Error message if failed
    """
    from .events import publish_to_user

    event_data = {
        "action_id": action_id,
        "action_type": action_type,
        "player_name": player_name,
        "status": status,
        "server_id": server_id,
        "timestamp": datetime.utcnow().isoformat()
    }

    if error_message:
        event_data["error_message"] = error_message

    await publish_to_user(
        user_id=user_id,
        event_type=EventType.ACTION_UPDATE,
        data=event_data
    )

    logger.debug(f"Notified user {user_id} about action {action_id} status: {status}")


class ActionPushResult:
    """Result of action push attempt."""

    def __init__(
        self,
        success: bool,
        pushed_via_websocket: bool,
        action_id: int,
        error_message: Optional[str] = None
    ):
        self.success = success
        self.pushed_via_websocket = pushed_via_websocket
        self.action_id = action_id
        self.error_message = error_message

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "pushed_via_websocket": self.pushed_via_websocket,
            "action_id": self.action_id,
            "error_message": self.error_message
        }


async def push_or_queue_action(
    db: Session,
    server_identifier: str,
    server_fk_id: Optional[int],
    customer_id: int,
    user_id: Optional[int],
    action_type: str,
    player_uuid: str,
    player_name: str,
    reason: str,
    created_by: str,
    duration: Optional[str] = None,
    expires_at: Optional[datetime] = None,
    action_params: Optional[Dict[str, Any]] = None,
    priority: int = 5,
    source_type: str = "dashboard"
) -> ActionPushResult:
    """
    Try to push action via WebSocket, fall back to queue if plugin offline.

    Args:
        db: Database session
        server_identifier: Plugin server identifier
        server_fk_id: Server FK ID (for database)
        customer_id: Customer ID
        user_id: User ID
        action_type: Type of action
        player_uuid: Target player UUID
        player_name: Target player name
        reason: Action reason
        created_by: Who created the action
        duration: Duration string
        expires_at: Expiration timestamp
        action_params: Additional parameters
        priority: Action priority
        source_type: Source of action

    Returns:
        ActionPushResult: Result indicating success and method used
    """
    from ..db.crud import create_pending_action

    # First, create the pending action in database (for audit trail)
    action = create_pending_action(
        db=db,
        customer_id=customer_id,
        user_id=user_id,
        server_fk_id=server_fk_id,
        action_type=action_type,
        player_uuid=player_uuid,
        player_name=player_name,
        reason=reason,
        created_by=created_by,
        duration=duration,
        expires_at=expires_at,
        action_params=action_params or {},
        priority=priority,
        source_type=source_type
    )

    # Try WebSocket push
    pushed = await push_action_to_plugin(
        server_identifier=server_identifier,
        action_id=action.id,
        action_type=action_type,
        player_uuid=player_uuid,
        player_name=player_name,
        reason=reason,
        duration=duration,
        expires_at=expires_at,
        action_params=action_params,
        priority=priority
    )

    if pushed:
        # Mark as claimed immediately since we pushed via WebSocket
        action.status = "claimed"
        action.claimed_by = server_identifier
        action.claimed_at = datetime.utcnow()
        db.commit()

        logger.info(f"Action {action.id} pushed via WebSocket to {server_identifier}")
        return ActionPushResult(
            success=True,
            pushed_via_websocket=True,
            action_id=action.id
        )
    else:
        # Action will be picked up by polling
        logger.info(f"Action {action.id} queued for polling (plugin offline)")
        return ActionPushResult(
            success=True,
            pushed_via_websocket=False,
            action_id=action.id
        )
