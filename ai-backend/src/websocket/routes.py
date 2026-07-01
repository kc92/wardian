"""
WebSocket API Routes
Version: 1.0.0
Created: 2025-11-24

Provides WebSocket endpoints for real-time communication:
- /ws/chat/{server_id} - Live chat stream for dashboard
- /ws/dashboard - Dashboard-wide notifications
- /ws/plugin/{server_identifier} - Plugin action stream

Authentication:
- Dashboard: JWT token in query parameter (?token=xxx)
- Plugin: API key in query parameter (?api_key=xxx)
"""

import asyncio
import hashlib
import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends, HTTPException, status
from sqlalchemy.orm import Session
from jose import JWTError, jwt

from ..db.database import get_db
from ..db.models import User, ApiKey, Server
from .connection_manager import get_connection_manager, ConnectionManager
from .events import EventType, EventBuilder

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ws", tags=["WebSocket"])

# JWT configuration
from ..api.auth_utils import SECRET_KEY, ALGORITHM


async def authenticate_dashboard_user(token: str, db: Session) -> Optional[User]:
    """
    Authenticate dashboard user from JWT token.

    Args:
        token: JWT token
        db: Database session

    Returns:
        User object if valid, None otherwise
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if not email:
            return None

        user = db.query(User).filter(User.email == email).first()
        return user

    except JWTError as e:
        logger.warning(f"JWT authentication failed: {e}")
        return None


async def authenticate_plugin(api_key: str, db: Session) -> Optional[dict]:
    """
    Authenticate plugin from API key.

    Args:
        api_key: API key
        db: Database session

    Returns:
        Dict with customer_id and api_key_prefix if valid, None otherwise
    """
    try:
        if not api_key.startswith("sk_"):
            return None

        key_hash = hashlib.sha256(api_key.encode('utf-8')).hexdigest()
        api_key_obj = db.query(ApiKey).filter(
            ApiKey.key_hash == key_hash,
            ApiKey.is_active == True
        ).first()

        if not api_key_obj:
            return None

        return {
            "customer_id": api_key_obj.customer_id,
            "user_id": api_key_obj.user_id,
            "api_key_prefix": api_key_obj.key_prefix
        }

    except Exception as e:
        logger.error(f"API key authentication failed: {e}")
        return None


@router.websocket("/chat/{server_id}")
async def websocket_chat_stream(
    websocket: WebSocket,
    server_id: int,
    token: str = Query(..., description="JWT token for authentication")
):
    """
    WebSocket endpoint for live chat stream from a specific server.

    Provides real-time:
    - Chat messages
    - Moderation results
    - Player join/leave events

    Query Parameters:
        token: JWT authentication token

    Path Parameters:
        server_id: Server ID to stream chat from
    """
    # Get database session
    from ..db.database import SessionLocal
    db = SessionLocal()

    try:
        # Authenticate user
        user = await authenticate_dashboard_user(token, db)
        if not user:
            await websocket.close(code=4001, reason="Authentication failed")
            return

        # Verify user has access to this server
        server = db.query(Server).filter(
            Server.id == server_id,
            Server.user_id == user.id
        ).first()

        if not server:
            await websocket.close(code=4003, reason="Server not found or access denied")
            return

        # Get connection manager
        connection_manager = await get_connection_manager()

        # Connect to server chat stream
        await connection_manager.connect_server_chat(
            websocket=websocket,
            server_id=server_id,
            user_id=user.id
        )

        logger.info(f"WebSocket chat connected: user={user.email}, server={server_id}")

        # Message handling loop
        try:
            while True:
                data = await websocket.receive_json()
                message_type = data.get("type")

                if message_type == "ping":
                    await connection_manager.heartbeat(websocket)
                    await websocket.send_json(EventBuilder.heartbeat())

                elif message_type == "heartbeat":
                    await connection_manager.heartbeat(websocket)

        except WebSocketDisconnect:
            logger.info(f"WebSocket chat disconnected: user={user.email}, server={server_id}")

    except Exception as e:
        logger.error(f"WebSocket chat error: {e}")

    finally:
        db.close()
        try:
            connection_manager = await get_connection_manager()
            await connection_manager.disconnect(websocket)
        except Exception:
            pass


@router.websocket("/dashboard")
async def websocket_dashboard(
    websocket: WebSocket,
    token: str = Query(..., description="JWT token for authentication")
):
    """
    WebSocket endpoint for dashboard-wide notifications.

    Provides real-time:
    - Action status updates
    - Audit events
    - Server status changes

    Query Parameters:
        token: JWT authentication token
    """
    from ..db.database import SessionLocal
    db = SessionLocal()

    try:
        # Authenticate user
        user = await authenticate_dashboard_user(token, db)
        if not user:
            await websocket.close(code=4001, reason="Authentication failed")
            return

        # Get connection manager
        connection_manager = await get_connection_manager()

        # Connect to dashboard stream
        await connection_manager.connect_dashboard(
            websocket=websocket,
            user_id=user.id,
            user_email=user.email
        )

        logger.info(f"WebSocket dashboard connected: user={user.email}")

        # Message handling loop
        try:
            while True:
                data = await websocket.receive_json()
                message_type = data.get("type")

                if message_type == "ping":
                    await connection_manager.heartbeat(websocket)
                    await websocket.send_json(EventBuilder.heartbeat())

                elif message_type == "heartbeat":
                    await connection_manager.heartbeat(websocket)

                elif message_type == "subscribe_server":
                    # Subscribe to specific server updates
                    server_id = data.get("server_id")
                    if server_id:
                        # Verify access
                        server = db.query(Server).filter(
                            Server.id == server_id,
                            Server.user_id == user.id
                        ).first()
                        if server:
                            await websocket.send_json({
                                "type": "subscribed",
                                "server_id": server_id
                            })

        except WebSocketDisconnect:
            logger.info(f"WebSocket dashboard disconnected: user={user.email}")

    except Exception as e:
        logger.error(f"WebSocket dashboard error: {e}")

    finally:
        db.close()
        try:
            connection_manager = await get_connection_manager()
            await connection_manager.disconnect(websocket)
        except Exception:
            pass


@router.websocket("/plugin/{server_identifier}")
async def websocket_plugin(
    websocket: WebSocket,
    server_identifier: str,
    api_key: str = Query(..., description="API key for authentication")
):
    """
    WebSocket endpoint for plugin action stream.

    Plugins connect here to receive immediate action commands.
    Replaces polling for connected plugins.

    Query Parameters:
        api_key: API key for authentication

    Path Parameters:
        server_identifier: Unique identifier for this server instance

    Message Types Received:
        - execute_action: Execute moderation action immediately
        - ping: Health check

    Message Types Sent:
        - action_ack: Acknowledge action completion/failure
        - pong: Response to ping
    """
    from ..db.database import SessionLocal
    db = SessionLocal()

    try:
        # Authenticate plugin
        auth = await authenticate_plugin(api_key, db)
        if not auth:
            await websocket.close(code=4001, reason="Authentication failed")
            return

        # Get connection manager
        connection_manager = await get_connection_manager()

        # Connect plugin
        await connection_manager.connect_plugin(
            websocket=websocket,
            server_identifier=server_identifier,
            customer_id=auth["customer_id"],
            api_key_prefix=auth["api_key_prefix"]
        )

        logger.info(f"WebSocket plugin connected: {server_identifier} (customer={auth['customer_id']})")

        # Message handling loop
        try:
            while True:
                data = await websocket.receive_json()
                message_type = data.get("type")

                if message_type == "ping":
                    await connection_manager.heartbeat(websocket)
                    await websocket.send_json({"type": "pong", "timestamp": datetime.utcnow().isoformat()})

                elif message_type == "heartbeat":
                    await connection_manager.heartbeat(websocket)

                elif message_type == "action_ack":
                    # Plugin acknowledging action completion
                    action_id = data.get("action_id")
                    action_status = data.get("status")  # completed, failed
                    error_message = data.get("error_message")
                    execution_time_ms = data.get("execution_time_ms")

                    if action_id and action_status:
                        # Update action in database
                        await handle_plugin_action_ack(
                            db=db,
                            action_id=action_id,
                            status=action_status,
                            server_identifier=server_identifier,
                            error_message=error_message,
                            execution_time_ms=execution_time_ms
                        )

                elif message_type == "chat_message":
                    # Plugin sending chat message for real-time streaming
                    # This allows the plugin to stream chat to dashboard
                    server_id = data.get("server_id")
                    if server_id:
                        await connection_manager.broadcast_to_server(server_id, {
                            "type": EventType.CHAT_MESSAGE.value,
                            "player_uuid": data.get("player_uuid"),
                            "player_name": data.get("player_name"),
                            "message": data.get("message"),
                            "timestamp": datetime.utcnow().isoformat()
                        })

        except WebSocketDisconnect:
            logger.info(f"WebSocket plugin disconnected: {server_identifier}")

    except Exception as e:
        logger.error(f"WebSocket plugin error: {e}")

    finally:
        db.close()
        try:
            connection_manager = await get_connection_manager()
            await connection_manager.disconnect(websocket)
        except Exception:
            pass


async def handle_plugin_action_ack(
    db: Session,
    action_id: int,
    status: str,
    server_identifier: str,
    error_message: Optional[str] = None,
    execution_time_ms: Optional[int] = None
):
    """
    Handle action acknowledgment from plugin.

    Updates the PendingAction record and creates execution log.
    """
    from ..db.models import PendingAction, ActionExecutionLog

    try:
        # Get action
        action = db.query(PendingAction).filter(PendingAction.id == action_id).first()
        if not action:
            logger.warning(f"Action {action_id} not found for acknowledgment")
            return

        # Update action status
        if status == "completed":
            action.status = "completed"
            action.acknowledged_at = datetime.utcnow()
        elif status == "failed":
            action.retry_count += 1
            if action.retry_count >= action.max_retries:
                action.status = "failed"
            else:
                action.status = "pending"  # Will be retried
            action.last_error = error_message

        # Create execution log
        execution_log = ActionExecutionLog(
            action_id=action_id,
            status=status,
            server_identifier=server_identifier,
            completed_at=datetime.utcnow(),
            duration_ms=execution_time_ms,
            success=(status == "completed"),
            error_message=error_message
        )
        db.add(execution_log)
        db.commit()

        logger.info(f"Action {action_id} acknowledged: {status}")

    except Exception as e:
        logger.error(f"Error handling action acknowledgment: {e}")
        db.rollback()


# ============================================================================
# HTTP ENDPOINTS FOR WEBSOCKET STATUS
# ============================================================================

@router.get("/status")
async def get_websocket_status():
    """
    Get WebSocket connection statistics.

    Returns current connection counts and status.
    """
    try:
        connection_manager = await get_connection_manager()
        stats = connection_manager.get_connection_stats()

        return {
            "success": True,
            "stats": stats,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting WebSocket status: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/plugins/online")
async def get_online_plugins():
    """
    Get list of online plugin connections.

    Returns server identifiers of all connected plugins.
    """
    try:
        connection_manager = await get_connection_manager()
        online_plugins = connection_manager.get_online_plugins()

        return {
            "success": True,
            "online_plugins": online_plugins,
            "count": len(online_plugins),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting online plugins: {e}")
        return {
            "success": False,
            "error": str(e)
        }
