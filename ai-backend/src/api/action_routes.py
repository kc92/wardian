"""
Action Polling API Endpoints
Version: 1.0.0
Created: 2025-11-03

This module provides API endpoints for plugin action execution polling:
- Plugins poll for pending actions (ban, kick, mute, etc.)
- Plugins acknowledge successful/failed execution
- Automatic retry logic for failed actions
- Complete audit trail of all executions

Authentication: API Key (SHA-256 hashed)
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Header, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
import logging

from ..db.database import get_db
from ..db.models import PendingAction, Server, ApiKey, User
from ..db.crud import (
    get_pending_actions, acknowledge_action, update_action_status,
    create_pending_action
)
from .auth import validate_api_key
from .auth_utils import get_current_active_user

# WebSocket imports for real-time action push
import asyncio
from ..websocket.action_pusher import (
    push_action_to_plugin, notify_dashboard_of_action,
    get_plugin_status, get_all_plugin_statuses
)
from ..security.audit import AuditLogger, AuditAction

logger = logging.getLogger(__name__)

# Create router with prefix and tags
router = APIRouter(prefix="/api/v1/actions", tags=["Action Polling"])


# ============================================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================================

class PendingActionResponse(BaseModel):
    """Individual pending action for plugin execution"""
    id: int
    action_type: str
    player_uuid: str
    player_name: Optional[str]
    reason: str
    duration: Optional[str]
    expires_at: Optional[datetime]
    action_params: Dict[str, Any]
    priority: int
    created_at: datetime
    created_by: str

    class Config:
        from_attributes = True


class PollActionsResponse(BaseModel):
    """Response from polling endpoint"""
    success: bool
    actions: List[PendingActionResponse]
    count: int
    server_info: Dict[str, Any]


class AcknowledgeRequest(BaseModel):
    """Request to acknowledge action execution"""
    status: str = Field(..., description="'completed' or 'failed'")
    execution_time_ms: Optional[int] = Field(None, description="Execution duration in milliseconds")
    error_message: Optional[str] = Field(None, description="Error description if failed")
    error_code: Optional[str] = Field(None, description="Error code: PLAYER_OFFLINE, EXECUTION_ERROR, etc.")
    execution_context: Optional[Dict[str, Any]] = Field(None, description="Server state metadata")


class AcknowledgeResponse(BaseModel):
    """Response after acknowledging action"""
    success: bool
    action_id: int
    final_status: str
    message: str


class StatusUpdateRequest(BaseModel):
    """Request to update action status during execution"""
    status: str = Field(..., description="New status (e.g., 'executing')")
    progress: Optional[float] = Field(None, ge=0.0, le=1.0, description="Progress from 0.0 to 1.0")
    message: Optional[str] = Field(None, description="Status message")


class StatusUpdateResponse(BaseModel):
    """Response after updating status"""
    success: bool
    action_id: int
    status: str


# ============================================================================
# API ENDPOINTS
# ============================================================================

@router.get("/pending", response_model=PollActionsResponse)
async def poll_pending_actions(
    db: Session = Depends(get_db),
    x_api_key: str = Header(..., alias="X-API-Key"),
    x_server_identifier: Optional[str] = Header(None, alias="X-Server-Identifier"),
    limit: int = Query(10, ge=1, le=50, description="Maximum actions to retrieve")
):
    """
    Poll for pending actions to execute

    Plugins call this endpoint periodically to retrieve pending moderation actions.
    Actions are automatically claimed when retrieved, preventing duplicate execution.

    **Authentication**: API Key in X-API-Key header
    **Headers**:
    - X-API-Key: API key for authentication
    - X-Server-Identifier: Optional server identifier (for multi-server users)

    **Query Parameters**:
    - limit: Maximum actions to retrieve (1-50, default 10)

    **Returns**:
    - List of pending actions for execution
    - Actions are automatically transitioned from 'pending' to 'claimed'

    **Rate Limit**: 1 request per 5 seconds recommended
    """
    try:
        # Validate API key
        auth = validate_api_key(x_api_key, db)
        customer_id = auth["customer_id"]
        user_id = auth.get("user_id")

        # Get server for multi-server users
        server_fk_id = None
        if user_id and x_server_identifier:
            from ..db.crud import get_or_create_server_for_user
            server = get_or_create_server_for_user(
                db=db,
                user_id=user_id,
                server_identifier=x_server_identifier,
                game_type="minecraft"  # Default, can be enhanced later
            )
            server_fk_id = server.id

            # Update server last_ping
            from ..db.models import ServerStatus
            server.last_ping = datetime.utcnow()
            server.status = ServerStatus.online
            db.commit()

        # Get pending actions (automatically claims them)
        actions = get_pending_actions(
            db=db,
            customer_id=customer_id,
            server_fk_id=server_fk_id,
            server_identifier=x_server_identifier or f"server-{customer_id}",
            limit=limit
        )

        # Convert to response format
        action_responses = [
            PendingActionResponse(
                id=action.id,
                action_type=action.action_type,
                player_uuid=action.player_uuid,
                player_name=action.player_name,
                reason=action.reason,
                duration=action.duration,
                expires_at=action.expires_at,
                action_params=action.action_params,
                priority=action.priority,
                created_at=action.created_at,
                created_by=action.created_by
            )
            for action in actions
        ]

        logger.info(f"API key {auth['api_key'][:8]}... polled {len(actions)} actions")

        return PollActionsResponse(
            success=True,
            actions=action_responses,
            count=len(actions),
            server_info={
                "server_fk_id": server_fk_id,
                "server_identifier": x_server_identifier,
                "last_poll": datetime.utcnow().isoformat()
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error polling actions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to poll actions: {str(e)}"
        )


@router.post("/{action_id}/acknowledge", response_model=AcknowledgeResponse)
async def acknowledge_action_endpoint(
    action_id: int,
    request: AcknowledgeRequest,
    db: Session = Depends(get_db),
    x_api_key: str = Header(..., alias="X-API-Key"),
    x_server_identifier: Optional[str] = Header(None, alias="X-Server-Identifier")
):
    """
    Acknowledge action execution (success or failure)

    Plugins call this endpoint after executing an action to report the result.
    Successful actions are marked as 'completed'. Failed actions may be retried
    automatically based on the error code.

    **Authentication**: API Key in X-API-Key header

    **Path Parameters**:
    - action_id: ID of the action to acknowledge

    **Request Body**:
    - status: 'completed' or 'failed'
    - execution_time_ms: Time taken to execute (optional)
    - error_message: Error description if failed (optional)
    - error_code: Error code if failed (optional)
    - execution_context: Server metadata (optional)

    **Retry Logic**:
    - Retryable errors: API_TIMEOUT, EXECUTION_ERROR, NETWORK_ERROR
    - Non-retryable: PLAYER_OFFLINE (for kick/warn), PERMISSION_DENIED
    - Max retries: 3 (configurable per action)

    **Returns**:
    - Acknowledgment confirmation with final action status
    """
    try:
        # Validate API key
        auth = validate_api_key(x_api_key, db)
        customer_id = auth["customer_id"]

        # Validate status
        if request.status not in ['completed', 'failed']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Status must be 'completed' or 'failed'"
            )

        # Acknowledge the action
        action = acknowledge_action(
            db=db,
            action_id=action_id,
            customer_id=customer_id,
            status=request.status,
            server_identifier=x_server_identifier,
            execution_time_ms=request.execution_time_ms,
            error_message=request.error_message,
            error_code=request.error_code,
            execution_context=request.execution_context
        )

        message = "Action acknowledged successfully"
        if action.status == 'pending':
            message = f"Action will be retried (attempt {action.retry_count}/{action.max_retries})"

        logger.info(
            f"Action {action_id} acknowledged as {request.status} by "
            f"{x_server_identifier or 'unknown'} (final: {action.status})"
        )

        return AcknowledgeResponse(
            success=True,
            action_id=action_id,
            final_status=action.status,
            message=message
        )

    except ValueError as e:
        # Action not found or unauthorized
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error acknowledging action {action_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to acknowledge action: {str(e)}"
        )


@router.post("/{action_id}/status", response_model=StatusUpdateResponse)
async def update_action_status_endpoint(
    action_id: int,
    request: StatusUpdateRequest,
    db: Session = Depends(get_db),
    x_api_key: str = Header(..., alias="X-API-Key"),
    x_server_identifier: Optional[str] = Header(None, alias="X-Server-Identifier")
):
    """
    Update action status during execution

    Plugins can call this endpoint to update the status of long-running actions
    (e.g., transitioning from 'claimed' to 'executing'). This is optional but
    helpful for monitoring and debugging.

    **Authentication**: API Key in X-API-Key header

    **Path Parameters**:
    - action_id: ID of the action to update

    **Request Body**:
    - status: New status (e.g., 'executing')
    - progress: Optional progress indicator (0.0 to 1.0)
    - message: Optional status message

    **Returns**:
    - Confirmation of status update
    """
    try:
        # Validate API key
        auth = validate_api_key(x_api_key, db)
        customer_id = auth["customer_id"]

        # Update status
        action = update_action_status(
            db=db,
            action_id=action_id,
            customer_id=customer_id,
            status=request.status,
            server_identifier=x_server_identifier
        )

        logger.info(
            f"Action {action_id} status updated to '{request.status}' by "
            f"{x_server_identifier or 'unknown'}"
        )

        return StatusUpdateResponse(
            success=True,
            action_id=action_id,
            status=action.status
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating action {action_id} status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update action status: {str(e)}"
        )


# ============================================================================
# DASHBOARD ENDPOINTS (JWT Authentication)
# ============================================================================

@router.get("/dashboard/list")
async def list_actions_for_dashboard(
    db: Session = Depends(get_db),
    user: "User" = Depends(get_current_active_user),
    status_filter: Optional[str] = Query(None, description="Filter by status: pending, claimed, executing, completed, failed"),
    action_type: Optional[str] = Query(None, description="Filter by type: ban, unban, kick, mute, unmute, warn"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=100, description="Items per page")
):
    """
    List all actions for dashboard viewing (JWT authenticated)

    Returns paginated list of all actions with filtering options.
    Unlike the plugin polling endpoint, this does NOT claim actions.
    """
    try:
        from .auth_utils import get_current_active_user
        from ..db.models import User, ApiKey

        # Get user's customer IDs
        api_keys = db.query(ApiKey).filter(
            ApiKey.user_id == user.id,
            ApiKey.is_active == True
        ).all()

        customer_ids = [key.customer_id for key in api_keys if key.customer_id]
        if not customer_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No active API keys or customer accounts found"
            )

        # Build query
        query = db.query(PendingAction).filter(
            PendingAction.customer_id.in_(customer_ids)
        )

        # Apply filters
        if status_filter:
            query = query.filter(PendingAction.status == status_filter)

        if action_type:
            query = query.filter(PendingAction.action_type == action_type)

        # Get total count
        total_count = query.count()

        # Apply pagination and ordering
        offset = (page - 1) * per_page
        actions = query.order_by(
            PendingAction.priority.asc(),
            PendingAction.created_at.desc()
        ).offset(offset).limit(per_page).all()

        # Format response
        actions_list = []
        for action in actions:
            actions_list.append({
                "id": action.id,
                "action_type": action.action_type,
                "player_uuid": action.player_uuid,
                "player_name": action.player_name,
                "reason": action.reason,
                "duration": action.duration,
                "expires_at": action.expires_at,
                "status": action.status,
                "priority": action.priority,
                "created_at": action.created_at,
                "created_by": action.created_by,
                "claimed_at": action.claimed_at,
                "claimed_by": action.claimed_by,
                "acknowledged_at": action.acknowledged_at,
                "retry_count": action.retry_count,
                "max_retries": action.max_retries,
                "last_error": action.last_error,
                "next_retry_at": action.next_retry_at,
                "action_params": action.action_params,
                "server_fk_id": action.server_fk_id
            })

        return {
            "success": True,
            "actions": actions_list,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total_count,
                "pages": (total_count + per_page - 1) // per_page
            },
            "filters": {
                "status": status_filter,
                "action_type": action_type
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing actions for dashboard: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list actions: {str(e)}"
        )


@router.delete("/dashboard/{action_id}/cancel")
async def cancel_pending_action(
    action_id: int,
    db: Session = Depends(get_db),
    user: "User" = Depends(get_current_active_user)
):
    """
    Cancel a pending action (JWT authenticated)

    Allows dashboard users to cancel actions that haven't been executed yet.
    Only works for actions in 'pending' or 'claimed' status.
    """
    try:
        from .auth_utils import get_current_active_user
        from ..db.models import User, ApiKey

        # Get user's customer IDs
        api_keys = db.query(ApiKey).filter(
            ApiKey.user_id == user.id,
            ApiKey.is_active == True
        ).all()

        customer_ids = [key.customer_id for key in api_keys if key.customer_id]
        if not customer_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No active API keys or customer accounts found"
            )

        # Find action
        action = db.query(PendingAction).filter(
            PendingAction.id == action_id,
            PendingAction.customer_id.in_(customer_ids)
        ).first()

        if not action:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Action not found"
            )

        # Check if action can be canceled
        if action.status not in ['pending', 'claimed', 'executing']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot cancel action in '{action.status}' status"
            )

        # Cancel action
        action.status = 'failed'
        action.last_error = f"Canceled by {user.email}"
        action.acknowledged_at = datetime.utcnow()

        db.commit()

        logger.info(f"Action {action_id} canceled by {user.email}")

        return {
            "success": True,
            "message": "Action canceled successfully",
            "action_id": action_id
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error canceling action {action_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel action: {str(e)}"
        )


# ============================================================================
# EXECUTE ACTION ENDPOINT (Dashboard creates and pushes actions)
# ============================================================================

class ExecuteActionRequest(BaseModel):
    """Request to execute an action on a player"""
    action_type: str = Field(..., description="Action type: ban, kick, mute, warn")
    player_uuid: str = Field(..., description="Target player UUID")
    player_name: Optional[str] = Field(None, description="Target player name")
    reason: str = Field(..., min_length=1, max_length=500, description="Action reason")
    duration: Optional[str] = Field(None, description="Duration: 1h, 6h, 1d, 7d, 30d, permanent")
    server_id: Optional[int] = Field(None, description="Specific server ID (null = all servers)")
    action_params: Optional[Dict[str, Any]] = Field(None, description="Additional parameters")


class ExecuteActionResponse(BaseModel):
    """Response after creating an action"""
    success: bool
    action_id: int
    pushed_via_websocket: bool
    message: str


@router.post("/dashboard/execute", response_model=ExecuteActionResponse)
async def execute_action_from_dashboard(
    request: ExecuteActionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Execute an action from the dashboard (JWT authenticated)

    Creates a pending action and attempts to push it to connected plugins
    via WebSocket for immediate execution. Falls back to queue if plugin
    is offline.

    **Authentication**: JWT token (dashboard users only)

    **Request Body**:
    - action_type: Type of action (ban, kick, mute, warn)
    - player_uuid: Target player UUID
    - player_name: Target player name (optional)
    - reason: Action reason
    - duration: Duration for temp bans/mutes (optional)
    - server_id: Specific server ID or null for all servers
    - action_params: Additional parameters (optional)

    **Returns**:
    - Action ID and push status
    """
    try:
        # Get user's customer IDs
        api_keys = db.query(ApiKey).filter(
            ApiKey.user_id == user.id,
            ApiKey.is_active == True
        ).all()

        customer_ids = [key.customer_id for key in api_keys if key.customer_id]
        if not customer_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No active API keys or customer accounts found"
            )

        customer_id = customer_ids[0]

        # Calculate expires_at if duration provided
        expires_at = None
        if request.duration and request.duration != 'permanent':
            from datetime import timedelta
            duration_map = {
                '1h': timedelta(hours=1),
                '6h': timedelta(hours=6),
                '1d': timedelta(days=1),
                '7d': timedelta(days=7),
                '30d': timedelta(days=30),
            }
            if request.duration in duration_map:
                expires_at = datetime.utcnow() + duration_map[request.duration]

        # Determine priority based on action type
        priority_map = {
            'ban': 1,
            'kick': 2,
            'mute': 5,
            'warn': 8
        }
        priority = priority_map.get(request.action_type, 5)

        # Create the pending action
        action = create_pending_action(
            db=db,
            customer_id=customer_id,
            user_id=user.id,
            action_type=request.action_type,
            player_uuid=request.player_uuid,
            player_name=request.player_name or request.player_uuid,
            reason=request.reason,
            duration=request.duration,
            expires_at=expires_at,
            action_params=request.action_params or {},
            created_by=user.email,
            source_type='dashboard_execute',
            priority=priority
        )

        logger.info(f"Action {action.id} ({request.action_type}) created by {user.email}")

        # Audit logging
        AuditLogger.log(
            action=AuditAction.PLAYER_KICKED if request.action_type == 'kick'
                   else AuditAction.PLAYER_BANNED if request.action_type == 'ban'
                   else AuditAction.PLAYER_MUTED if request.action_type == 'mute'
                   else AuditAction.PLAYER_WARNED,
            user_id=user.id,
            customer_id=customer_id,
            resource_type="player",
            resource_id=request.player_uuid,
            resource_name=request.player_name,
            details={
                "action_type": request.action_type,
                "reason": request.reason,
                "duration": request.duration,
                "source": "dashboard_execute"
            },
            db=db,
            actor_email=user.email
        )

        # Try WebSocket push for immediate execution
        pushed_via_websocket = False

        if request.server_id:
            # Push to specific server
            server = db.query(Server).filter(
                Server.id == request.server_id,
                Server.user_id == user.id
            ).first()

            if server and server.server_identifier:
                try:
                    pushed_via_websocket = await push_action_to_plugin(
                        server_identifier=server.server_identifier,
                        action_id=action.id,
                        action_type=request.action_type,
                        player_uuid=request.player_uuid,
                        player_name=request.player_name or request.player_uuid,
                        reason=request.reason,
                        duration=request.duration,
                        expires_at=expires_at,
                        action_params=request.action_params,
                        priority=priority
                    )
                    if pushed_via_websocket:
                        action.status = 'claimed'
                        action.claimed_by = server.server_identifier
                        action.claimed_at = datetime.utcnow()
                        db.commit()
                except Exception as ws_error:
                    logger.warning(f"WebSocket push failed: {ws_error}")
        else:
            # Push to all user's servers
            servers = db.query(Server).filter(Server.user_id == user.id).all()
            for server in servers:
                if server.server_identifier:
                    try:
                        pushed = await push_action_to_plugin(
                            server_identifier=server.server_identifier,
                            action_id=action.id,
                            action_type=request.action_type,
                            player_uuid=request.player_uuid,
                            player_name=request.player_name or request.player_uuid,
                            reason=request.reason,
                            duration=request.duration,
                            expires_at=expires_at,
                            action_params=request.action_params,
                            priority=priority
                        )
                        if pushed:
                            pushed_via_websocket = True
                    except Exception as ws_error:
                        logger.warning(f"WebSocket push to {server.server_identifier} failed: {ws_error}")

        # Notify dashboard user
        asyncio.create_task(notify_dashboard_of_action(
            user_id=user.id,
            action_id=action.id,
            action_type=request.action_type,
            player_name=request.player_name or request.player_uuid,
            status='executing' if pushed_via_websocket else 'created'
        ))

        return ExecuteActionResponse(
            success=True,
            action_id=action.id,
            pushed_via_websocket=pushed_via_websocket,
            message=f"Action created. {'Pushed to plugin for immediate execution.' if pushed_via_websocket else 'Queued for plugin polling.'}"
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error executing action: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute action: {str(e)}"
        )


# ============================================================================
# PLUGIN STATUS ENDPOINTS
# ============================================================================

@router.get("/dashboard/plugin-status/{server_identifier}")
async def get_single_plugin_status(
    server_identifier: str,
    user: User = Depends(get_current_active_user)
):
    """
    Get status of a specific plugin connection (JWT authenticated)

    Returns whether a plugin is currently connected via WebSocket.

    **Authentication**: JWT token (dashboard users only)

    **Path Parameters**:
    - server_identifier: The server identifier to check

    **Returns**:
    - online: Whether the plugin is connected
    - server_identifier: The identifier checked
    - checked_at: Timestamp of the check
    """
    try:
        status_info = await get_plugin_status(server_identifier)
        return {
            "success": True,
            **status_info
        }
    except Exception as e:
        logger.error(f"Error getting plugin status: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "online": False,
            "server_identifier": server_identifier
        }


@router.get("/dashboard/plugin-status")
async def get_all_plugins_status(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Get status of all plugins for the user (JWT authenticated)

    Returns connection status for all of the user's servers.

    **Authentication**: JWT token (dashboard users only)

    **Returns**:
    - servers: List of servers with their connection status
    - online_count: Number of online plugins
    - total_count: Total number of servers
    """
    try:
        # Get all plugins statuses (from WebSocket manager)
        all_statuses = await get_all_plugin_statuses()

        # Get user's servers
        servers = db.query(Server).filter(Server.user_id == user.id).all()

        server_statuses = []
        online_count = 0

        for server in servers:
            is_online = server.server_identifier in all_statuses if server.server_identifier else False
            if is_online:
                online_count += 1

            server_statuses.append({
                "id": server.id,
                "name": server.name,
                "server_identifier": server.server_identifier,
                "game_type": server.game_type,
                "online": is_online,
                "last_ping": server.last_ping.isoformat() if server.last_ping else None,
                "status": server.status.value if server.status else "unknown"
            })

        return {
            "success": True,
            "servers": server_statuses,
            "online_count": online_count,
            "total_count": len(servers),
            "checked_at": datetime.utcnow().isoformat()
        }

    except Exception as e:
        logger.error(f"Error getting all plugin statuses: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get plugin statuses: {str(e)}"
        )
