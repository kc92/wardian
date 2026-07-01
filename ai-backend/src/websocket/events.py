"""
WebSocket Event Publishing Utilities
Version: 1.0.0
Created: 2025-11-24

Provides event types and publishing utilities for WebSocket communication.

Event Types:
- CHAT_MESSAGE: Real-time chat message from server
- MODERATION_RESULT: AI moderation decision
- ACTION_UPDATE: Action status change
- PLAYER_STATUS: Player join/leave events
- AUDIT_EVENT: Audit log entry
"""

import json
import logging
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional, Callable, Awaitable
import redis.asyncio as redis

logger = logging.getLogger(__name__)


class EventType(str, Enum):
    """WebSocket event types."""

    # Chat & Moderation
    CHAT_MESSAGE = "chat_message"
    MODERATION_RESULT = "moderation_result"

    # Actions
    ACTION_CREATED = "action_created"
    ACTION_UPDATE = "action_update"
    ACTION_COMPLETED = "action_completed"
    EXECUTE_ACTION = "execute_action"

    # Player
    PLAYER_JOIN = "player_join"
    PLAYER_LEAVE = "player_leave"
    PLAYER_BANNED = "player_banned"
    PLAYER_MUTED = "player_muted"

    # Server
    SERVER_ONLINE = "server_online"
    SERVER_OFFLINE = "server_offline"

    # Audit
    AUDIT_EVENT = "audit_event"

    # System
    HEARTBEAT = "heartbeat"
    PING = "ping"
    PONG = "pong"
    ERROR = "error"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"


class EventBuilder:
    """Builder for WebSocket event messages."""

    @staticmethod
    def chat_message(
        server_id: int,
        player_uuid: str,
        player_name: str,
        message: str,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Build a chat message event."""
        return {
            "type": EventType.CHAT_MESSAGE.value,
            "server_id": server_id,
            "player_uuid": player_uuid,
            "player_name": player_name,
            "message": message,
            "timestamp": (timestamp or datetime.utcnow()).isoformat()
        }

    @staticmethod
    def moderation_result(
        server_id: int,
        player_uuid: str,
        player_name: str,
        message: str,
        decision: Dict[str, Any],
        flagged: bool,
        action_taken: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build a moderation result event."""
        return {
            "type": EventType.MODERATION_RESULT.value,
            "server_id": server_id,
            "player_uuid": player_uuid,
            "player_name": player_name,
            "message": message,
            "decision": decision,
            "flagged": flagged,
            "action_taken": action_taken,
            "timestamp": datetime.utcnow().isoformat()
        }

    @staticmethod
    def action_created(
        action_id: int,
        action_type: str,
        player_uuid: str,
        player_name: str,
        reason: str,
        server_id: Optional[int] = None,
        created_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build an action created event."""
        return {
            "type": EventType.ACTION_CREATED.value,
            "action_id": action_id,
            "action_type": action_type,
            "player_uuid": player_uuid,
            "player_name": player_name,
            "reason": reason,
            "server_id": server_id,
            "created_by": created_by,
            "timestamp": datetime.utcnow().isoformat()
        }

    @staticmethod
    def execute_action(
        action_id: int,
        action_type: str,
        player_uuid: str,
        player_name: str,
        reason: str,
        duration: Optional[str] = None,
        expires_at: Optional[str] = None,
        action_params: Optional[Dict[str, Any]] = None,
        priority: int = 5
    ) -> Dict[str, Any]:
        """Build an execute action event for plugins."""
        return {
            "type": EventType.EXECUTE_ACTION.value,
            "action_id": action_id,
            "action_type": action_type,
            "player_uuid": player_uuid,
            "player_name": player_name,
            "reason": reason,
            "duration": duration,
            "expires_at": expires_at,
            "action_params": action_params or {},
            "priority": priority,
            "timestamp": datetime.utcnow().isoformat()
        }

    @staticmethod
    def action_completed(
        action_id: int,
        action_type: str,
        player_name: str,
        success: bool,
        error_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build an action completed event."""
        return {
            "type": EventType.ACTION_COMPLETED.value,
            "action_id": action_id,
            "action_type": action_type,
            "player_name": player_name,
            "success": success,
            "error_message": error_message,
            "timestamp": datetime.utcnow().isoformat()
        }

    @staticmethod
    def player_status(
        event_type: EventType,
        server_id: int,
        player_uuid: str,
        player_name: str
    ) -> Dict[str, Any]:
        """Build a player status event (join/leave)."""
        return {
            "type": event_type.value,
            "server_id": server_id,
            "player_uuid": player_uuid,
            "player_name": player_name,
            "timestamp": datetime.utcnow().isoformat()
        }

    @staticmethod
    def audit_event(
        action: str,
        category: str,
        actor_email: Optional[str],
        target_type: Optional[str],
        target_name: Optional[str],
        description: Optional[str],
        success: bool = True
    ) -> Dict[str, Any]:
        """Build an audit event."""
        return {
            "type": EventType.AUDIT_EVENT.value,
            "action": action,
            "category": category,
            "actor_email": actor_email,
            "target_type": target_type,
            "target_name": target_name,
            "description": description,
            "success": success,
            "timestamp": datetime.utcnow().isoformat()
        }

    @staticmethod
    def heartbeat() -> Dict[str, Any]:
        """Build a heartbeat event."""
        return {
            "type": EventType.HEARTBEAT.value,
            "timestamp": datetime.utcnow().isoformat()
        }

    @staticmethod
    def error(message: str, code: Optional[str] = None) -> Dict[str, Any]:
        """Build an error event."""
        return {
            "type": EventType.ERROR.value,
            "message": message,
            "code": code,
            "timestamp": datetime.utcnow().isoformat()
        }


# ============================================================================
# EVENT PUBLISHING
# ============================================================================

async def publish_event(
    server_id: int,
    event_type: EventType,
    data: Dict[str, Any],
    connection_manager=None
):
    """
    Publish an event to server subscribers.

    Args:
        server_id: Server ID to publish to
        event_type: Type of event
        data: Event data
        connection_manager: Optional connection manager (uses global if not provided)
    """
    from .connection_manager import get_connection_manager

    if connection_manager is None:
        connection_manager = await get_connection_manager()

    message = {
        "type": event_type.value,
        **data,
        "timestamp": data.get("timestamp") or datetime.utcnow().isoformat()
    }

    await connection_manager.broadcast_to_server(server_id, message)
    logger.debug(f"Published {event_type.value} event to server {server_id}")


async def publish_to_user(
    user_id: int,
    event_type: EventType,
    data: Dict[str, Any],
    connection_manager=None
):
    """
    Publish an event to a specific user.

    Args:
        user_id: User ID to publish to
        event_type: Type of event
        data: Event data
        connection_manager: Optional connection manager
    """
    from .connection_manager import get_connection_manager

    if connection_manager is None:
        connection_manager = await get_connection_manager()

    message = {
        "type": event_type.value,
        **data,
        "timestamp": data.get("timestamp") or datetime.utcnow().isoformat()
    }

    await connection_manager.broadcast_to_user(user_id, message)
    logger.debug(f"Published {event_type.value} event to user {user_id}")


async def publish_to_plugin(
    server_identifier: str,
    event_type: EventType,
    data: Dict[str, Any],
    connection_manager=None
) -> bool:
    """
    Publish an event to a specific plugin.

    Args:
        server_identifier: Plugin server identifier
        event_type: Type of event
        data: Event data
        connection_manager: Optional connection manager

    Returns:
        bool: True if sent successfully
    """
    from .connection_manager import get_connection_manager

    if connection_manager is None:
        connection_manager = await get_connection_manager()

    message = {
        "type": event_type.value,
        **data,
        "timestamp": data.get("timestamp") or datetime.utcnow().isoformat()
    }

    success = await connection_manager.send_to_plugin(server_identifier, message)
    if success:
        logger.debug(f"Published {event_type.value} event to plugin {server_identifier}")
    else:
        logger.warning(f"Failed to publish {event_type.value} event to plugin {server_identifier} (offline)")

    return success


# ============================================================================
# EVENT SUBSCRIPTION (for integration hooks)
# ============================================================================

# Registry of event handlers
_event_handlers: Dict[EventType, list] = {}


def subscribe_to_events(event_type: EventType):
    """
    Decorator to subscribe a function to an event type.

    Usage:
        @subscribe_to_events(EventType.MODERATION_RESULT)
        async def handle_moderation(data: Dict[str, Any]):
            # Process moderation result
            pass
    """
    def decorator(func: Callable[[Dict[str, Any]], Awaitable[None]]):
        if event_type not in _event_handlers:
            _event_handlers[event_type] = []
        _event_handlers[event_type].append(func)
        return func
    return decorator


async def trigger_event_handlers(event_type: EventType, data: Dict[str, Any]):
    """
    Trigger all handlers for an event type.

    Args:
        event_type: Type of event
        data: Event data
    """
    handlers = _event_handlers.get(event_type, [])
    for handler in handlers:
        try:
            await handler(data)
        except Exception as e:
            logger.error(f"Event handler error for {event_type.value}: {e}")
