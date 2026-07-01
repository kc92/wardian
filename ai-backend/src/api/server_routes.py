"""
Server Management API Endpoints
Version: 1.0.0
Created: 2025-11-02

This module provides API endpoints for managing game servers across multiple platforms:
- Server CRUD operations (create, read, update, delete)
- Server status monitoring
- Per-server configuration management
- Multi-game support (Minecraft, Rust, GMod, FiveM, Discord, Zomboid)
"""

from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, validator
from sqlalchemy.orm import Session
from sqlalchemy import func
import logging

from ..db.database import get_db
from ..db.models import (
    Server, ServerConfig, GameType, ServerStatus, User
)
from .auth_utils import get_current_active_user

logger = logging.getLogger(__name__)

# Create router with prefix and tags
router = APIRouter(prefix="/api/servers", tags=["Server Management"])


# ============================================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================================

class ServerCreate(BaseModel):
    """Request to create a new server"""
    name: str = Field(..., min_length=1, max_length=255, description="Display name for server")
    game_type: str = Field(..., description="Game platform: minecraft, rust, gmod, fivem, discord, zomboid")
    server_identifier: Optional[str] = Field(None, max_length=255, description="Optional server ID from plugin/mod")
    ip_address: Optional[str] = Field(None, max_length=255, description="Server IP:port for display")

    @validator('game_type')
    def validate_game_type(cls, v):
        valid_games = ['minecraft', 'rust', 'gmod', 'fivem', 'discord', 'zomboid']
        if v not in valid_games:
            raise ValueError(f'game_type must be one of: {", ".join(valid_games)}')
        return v


class ServerUpdate(BaseModel):
    """Request to update server details"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    ip_address: Optional[str] = Field(None, max_length=255)
    server_identifier: Optional[str] = Field(None, max_length=255)
    status: Optional[str] = Field(None, description="online, offline, unknown")

    @validator('status')
    def validate_status(cls, v):
        if v and v not in ['online', 'offline', 'unknown']:
            raise ValueError('status must be one of: online, offline, unknown')
        return v


class ServerConfigUpdate(BaseModel):
    """Request to update per-server configuration"""
    automation_level: Optional[str] = Field(None, description="Override automation level")
    confidence_threshold: Optional[float] = Field(None, ge=0.0, le=1.0, description="Override confidence threshold")
    custom_blocked_words: Optional[List[str]] = Field(None, description="Custom word blocklist")
    notification_settings: Optional[dict] = Field(None, description="Notification preferences")
    enabled_actions: Optional[dict] = Field(None, description="Which actions are enabled")
    server_rules: Optional[str] = Field(None, description="Custom server rules")


class ServerResponse(BaseModel):
    """Response for server details"""
    id: int
    user_id: int
    name: str
    game_type: str
    server_identifier: Optional[str]
    ip_address: Optional[str]
    status: str
    last_ping: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ServerWithConfigResponse(ServerResponse):
    """Response including server configuration"""
    config: Optional[dict] = None


class ServerListResponse(BaseModel):
    """Response for server list with stats"""
    id: int
    name: str
    game_type: str
    status: str
    ip_address: Optional[str]
    last_ping: Optional[datetime]
    created_at: datetime

    # Stats
    total_logs: int = 0
    violations_count: int = 0
    players_count: int = 0

    class Config:
        from_attributes = True


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/", response_model=List[ServerListResponse])
async def list_servers(
    game_type: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    List all servers for the authenticated user

    Query Parameters:
    - game_type: Filter by game (minecraft, rust, etc.)
    - status: Filter by status (online, offline, unknown)

    Returns list of servers with basic stats.
    """
    try:
        query = db.query(Server).filter(Server.user_id == current_user.id)

        # Apply filters
        if game_type:
            if game_type not in ['minecraft', 'rust', 'gmod', 'fivem', 'discord', 'zomboid']:
                raise HTTPException(status_code=400, detail="Invalid game_type")
            query = query.filter(Server.game_type == game_type)

        if status:
            if status not in ['online', 'offline', 'unknown']:
                raise HTTPException(status_code=400, detail="Invalid status")
            query = query.filter(Server.status == status)

        servers = query.order_by(Server.created_at.desc()).all()

        # Enhance with stats from database
        from ..db.models import ModerationLog, PlayerHistory

        result = []
        for server in servers:
            # Calculate total logs for this server
            total_logs = db.query(func.count(ModerationLog.id)).filter(
                ModerationLog.server_fk_id == server.id
            ).scalar() or 0

            # Calculate violations (logs where action != 'none')
            violations_count = db.query(func.count(ModerationLog.id)).filter(
                ModerationLog.server_fk_id == server.id,
                ModerationLog.final_action != 'none'
            ).scalar() or 0

            # Calculate unique players
            players_count = db.query(func.count(func.distinct(PlayerHistory.player_uuid))).filter(
                PlayerHistory.server_fk_id == server.id
            ).scalar() or 0

            server_data = ServerListResponse(
                id=server.id,
                name=server.name,
                game_type=server.game_type.value,
                status=server.status.value,
                ip_address=server.ip_address,
                last_ping=server.last_ping,
                created_at=server.created_at,
                total_logs=total_logs,
                violations_count=violations_count,
                players_count=players_count
            )
            result.append(server_data)

        return result

    except Exception as e:
        logger.error(f"Error listing servers for user {current_user.id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to list servers")


@router.get("/{server_id}", response_model=ServerWithConfigResponse)
async def get_server(
    server_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get detailed information about a specific server

    Returns server details and configuration.
    """
    server = db.query(Server).filter(
        Server.id == server_id,
        Server.user_id == current_user.id
    ).first()

    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    # Get configuration if exists
    config_dict = None
    if server.config:
        config_dict = {
            "automation_level": server.config.automation_level,
            "confidence_threshold": float(server.config.confidence_threshold) if server.config.confidence_threshold else None,
            "custom_blocked_words": server.config.custom_blocked_words,
            "notification_settings": server.config.notification_settings,
            "enabled_actions": server.config.enabled_actions,
            "server_rules": server.config.server_rules
        }

    return ServerWithConfigResponse(
        id=server.id,
        user_id=server.user_id,
        name=server.name,
        game_type=server.game_type.value,
        server_identifier=server.server_identifier,
        ip_address=server.ip_address,
        status=server.status.value,
        last_ping=server.last_ping,
        created_at=server.created_at,
        updated_at=server.updated_at,
        config=config_dict
    )


@router.post("/", response_model=ServerResponse, status_code=status.HTTP_201_CREATED)
async def create_server(
    server_data: ServerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Create a new server

    Creates a server instance for the authenticated user. Also creates
    a default configuration for the server.
    """
    try:
        # Create server
        new_server = Server(
            user_id=current_user.id,
            name=server_data.name,
            game_type=GameType[server_data.game_type],
            server_identifier=server_data.server_identifier,
            ip_address=server_data.ip_address,
            status=ServerStatus.unknown
        )

        db.add(new_server)
        db.flush()  # Get server ID

        # Create default configuration
        default_config = ServerConfig(
            server_id=new_server.id,
            custom_blocked_words=[],
            notification_settings={},
            enabled_actions={"warn": True, "mute": True, "kick": True, "ban": True}
        )

        db.add(default_config)
        db.commit()
        db.refresh(new_server)

        logger.info(f"User {current_user.id} created server {new_server.id} ({server_data.game_type})")

        return ServerResponse(
            id=new_server.id,
            user_id=new_server.user_id,
            name=new_server.name,
            game_type=new_server.game_type.value,
            server_identifier=new_server.server_identifier,
            ip_address=new_server.ip_address,
            status=new_server.status.value,
            last_ping=new_server.last_ping,
            created_at=new_server.created_at,
            updated_at=new_server.updated_at
        )

    except Exception as e:
        db.rollback()
        logger.error(f"Error creating server for user {current_user.id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create server: {str(e)}")


@router.put("/{server_id}", response_model=ServerResponse)
async def update_server(
    server_id: int,
    server_data: ServerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Update server details

    Updates name, IP address, status, or identifier for a server.
    """
    server = db.query(Server).filter(
        Server.id == server_id,
        Server.user_id == current_user.id
    ).first()

    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    try:
        # Update fields if provided
        if server_data.name is not None:
            server.name = server_data.name
        if server_data.ip_address is not None:
            server.ip_address = server_data.ip_address
        if server_data.server_identifier is not None:
            server.server_identifier = server_data.server_identifier
        if server_data.status is not None:
            server.status = ServerStatus[server_data.status]

        server.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(server)

        logger.info(f"User {current_user.id} updated server {server_id}")

        return ServerResponse(
            id=server.id,
            user_id=server.user_id,
            name=server.name,
            game_type=server.game_type.value,
            server_identifier=server.server_identifier,
            ip_address=server.ip_address,
            status=server.status.value,
            last_ping=server.last_ping,
            created_at=server.created_at,
            updated_at=server.updated_at
        )

    except Exception as e:
        db.rollback()
        logger.error(f"Error updating server {server_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update server")


@router.delete("/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_server(
    server_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete a server

    Permanently deletes the server and all associated data (logs, config, etc).
    This action cannot be undone.
    """
    server = db.query(Server).filter(
        Server.id == server_id,
        Server.user_id == current_user.id
    ).first()

    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    try:
        db.delete(server)
        db.commit()

        logger.info(f"User {current_user.id} deleted server {server_id}")

        return None

    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting server {server_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete server")


@router.put("/{server_id}/config", response_model=dict)
async def update_server_config(
    server_id: int,
    config_data: ServerConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Update server-specific configuration

    Allows overriding global settings for a specific server.
    """
    server = db.query(Server).filter(
        Server.id == server_id,
        Server.user_id == current_user.id
    ).first()

    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    try:
        # Get or create config
        config = server.config
        if not config:
            config = ServerConfig(server_id=server_id)
            db.add(config)

        # Update fields if provided
        if config_data.automation_level is not None:
            config.automation_level = config_data.automation_level
        if config_data.confidence_threshold is not None:
            config.confidence_threshold = config_data.confidence_threshold
        if config_data.custom_blocked_words is not None:
            config.custom_blocked_words = config_data.custom_blocked_words
        if config_data.notification_settings is not None:
            config.notification_settings = config_data.notification_settings
        if config_data.enabled_actions is not None:
            config.enabled_actions = config_data.enabled_actions
        if config_data.server_rules is not None:
            config.server_rules = config_data.server_rules

        config.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(config)

        logger.info(f"User {current_user.id} updated config for server {server_id}")

        return {
            "success": True,
            "message": "Server configuration updated",
            "config": {
                "automation_level": config.automation_level,
                "confidence_threshold": float(config.confidence_threshold) if config.confidence_threshold else None,
                "custom_blocked_words": config.custom_blocked_words,
                "notification_settings": config.notification_settings,
                "enabled_actions": config.enabled_actions,
                "server_rules": config.server_rules
            }
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error updating config for server {server_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update server configuration")


@router.post("/{server_id}/ping", response_model=dict)
async def ping_server(
    server_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Update server's last ping timestamp

    Called by game plugins/mods to indicate server is online.
    Can be called via API key as well (not just authenticated user).
    """
    server = db.query(Server).filter(
        Server.id == server_id,
        Server.user_id == current_user.id
    ).first()

    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    try:
        server.last_ping = datetime.utcnow()
        server.status = ServerStatus.online
        server.updated_at = datetime.utcnow()

        db.commit()

        return {
            "success": True,
            "message": "Server ping updated",
            "last_ping": server.last_ping
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error pinging server {server_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update server ping")
