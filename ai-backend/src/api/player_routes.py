"""
Player Management API Endpoints
Version: 1.0.0
Created: 2025-11-02

This module provides API endpoints for managing players, including:
- Player listing and search
- Ban/unban operations
- Muting players
- Player notes and tags
- Player profiles and violation history
"""

from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, validator
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, and_, desc
import logging

from ..db.database import get_db
from ..db.models import (
    Customer, Ban, Mute, PlayerNote, PlayerTag, PlayerHistory,
    ModerationLog, User, ApiKey, Server
)
from ..db.crud import (
    get_active_mute, create_mute, unmute_player, calculate_mute_expiry,
    get_mute_history, get_active_mutes_for_customer,
    create_pending_action
)
from .auth_utils import get_current_active_user

# WebSocket imports for real-time action push
import asyncio
from ..websocket.action_pusher import push_action_to_plugin, notify_dashboard_of_action
from ..security.audit import AuditLogger, AuditAction

# Import Redis cache for player context caching
try:
    from ..cache import PlayerContextCache, get_redis_cache
    CACHE_AVAILABLE = True
except ImportError:
    CACHE_AVAILABLE = False

logger = logging.getLogger(__name__)

# Initialize player cache if Redis available
_player_cache = None
if CACHE_AVAILABLE:
    redis_cache = get_redis_cache()
    if redis_cache and redis_cache.health_check():
        _player_cache = PlayerContextCache(redis_cache, default_ttl=600)  # 10 minute TTL
        logger.info("✓ Player profile caching enabled (Redis)")
    else:
        logger.warning("Redis unavailable - player profile caching disabled")

# Create router with prefix and tags
router = APIRouter(prefix="/api/players", tags=["Player Management"])


# ============================================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================================

class BanRequest(BaseModel):
    """Request to ban a player"""
    reason: str = Field(..., min_length=1, max_length=500, description="Ban reason")
    duration: Optional[str] = Field(None, description="Ban duration: 1h, 6h, 1d, 7d, 30d, permanent")
    ban_type: str = Field("player", description="Ban type: player, ip, both")
    ip_address: Optional[str] = Field(None, description="IP address for IP bans")
    server_id: Optional[str] = Field(None, description="Specific server ID, null = all servers")

    @validator('duration')
    def validate_duration(cls, v):
        if v and v not in ['1h', '6h', '1d', '7d', '30d', 'permanent']:
            raise ValueError('Duration must be one of: 1h, 6h, 1d, 7d, 30d, permanent')
        return v

    @validator('ban_type')
    def validate_ban_type(cls, v):
        if v not in ['player', 'ip', 'both']:
            raise ValueError('Ban type must be: player, ip, or both')
        return v


class MuteRequest(BaseModel):
    """Request to mute a player"""
    reason: str = Field(..., min_length=1, max_length=500)
    duration: str = Field("1h", description="Mute duration: 1h, 6h, 1d, 7d")
    server_id: Optional[str] = Field(None, description="Specific server ID, null = all servers")


class NoteRequest(BaseModel):
    """Request to add a player note"""
    note: str = Field(..., min_length=1, max_length=2000, description="Admin note/annotation")


class TagRequest(BaseModel):
    """Request to add a player tag"""
    tag: str = Field(..., min_length=1, max_length=50, description="Tag name (e.g., VIP, Staff, Suspicious)")


class PlayerListResponse(BaseModel):
    """Response for player list"""
    player_uuid: str
    player_name: Optional[str]
    total_violations: int
    last_seen: Optional[datetime]
    is_banned: bool
    is_muted: bool
    tags: List[str]

    class Config:
        from_attributes = True


class PlayerProfileResponse(BaseModel):
    """Detailed player profile response"""
    player_uuid: str
    player_name: Optional[str]
    total_violations: int
    last_seen: Optional[datetime]
    first_seen: Optional[datetime]

    # Ban info
    is_banned: bool
    active_ban: Optional[Dict[str, Any]]
    ban_history: List[Dict[str, Any]]

    # Mute info
    is_muted: bool

    # Violation breakdown
    violation_breakdown: Dict[str, int]
    action_breakdown: Dict[str, int]

    # Notes and tags
    notes: List[Dict[str, Any]]
    tags: List[str]

    # Recent violations
    recent_violations: List[Dict[str, Any]]


class BanResponse(BaseModel):
    """Response after banning a player"""
    success: bool
    message: str
    ban_id: int
    expires_at: Optional[datetime]


class UnbanResponse(BaseModel):
    """Response after unbanning a player"""
    success: bool
    message: str


class MuteResponse(BaseModel):
    """Response after muting a player"""
    success: bool
    message: str
    mute_id: int
    expires_at: Optional[datetime]


class UnmuteResponse(BaseModel):
    """Response after unmuting a player"""
    success: bool
    message: str


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def invalidate_player_cache(customer_id: int, player_uuid: str):
    """Invalidate cached player profile when player data changes."""
    if _player_cache:
        try:
            if _player_cache.invalidate(player_uuid):
                logger.info(f"Cache invalidated for player {player_uuid}")
        except Exception as e:
            logger.warning(f"Cache invalidation error for player {player_uuid}: {e}")


def get_user_customer_ids(user: User, db: Session) -> List[int]:
    """Get all customer_ids associated with a user's API keys"""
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

    return customer_ids


def calculate_ban_expiry(duration: Optional[str]) -> Optional[datetime]:
    """Calculate ban expiry datetime from duration string"""
    if not duration or duration == 'permanent':
        return None

    duration_map = {
        '1h': timedelta(hours=1),
        '6h': timedelta(hours=6),
        '1d': timedelta(days=1),
        '7d': timedelta(days=7),
        '30d': timedelta(days=30),
    }

    return datetime.utcnow() + duration_map.get(duration, timedelta(hours=1))


def get_active_ban_query(db: Session, player_uuid: str, customer_ids: List[int]):
    """
    Get query for active bans that haven't expired.

    A ban is considered active if:
    - is_active = True
    - expires_at is NULL (permanent) OR expires_at > now
    """
    return db.query(Ban).filter(
        Ban.player_uuid == player_uuid,
        Ban.customer_id.in_(customer_ids),
        Ban.is_active == True,
        or_(
            Ban.expires_at.is_(None),  # Permanent ban
            Ban.expires_at > datetime.utcnow()  # Temporary ban not yet expired
        )
    )


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("", response_model=Dict[str, Any])
async def list_players(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
    search: Optional[str] = Query(None, description="Search by player name or UUID"),
    banned: Optional[bool] = Query(None, description="Filter by ban status"),
    tag: Optional[str] = Query(None, description="Filter by tag"),
    sort_by: str = Query("last_seen", description="Sort by: last_seen, violations, name"),
    order: str = Query("desc", description="Order: asc, desc"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=100, description="Items per page")
):
    """
    List all players with optional filtering and search

    Returns paginated list of players with violation counts, ban status, and tags.
    Server owners can search, filter, and sort their player base.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Build base query - get all unique players from player_history
        query = db.query(
            PlayerHistory.player_uuid,
            PlayerHistory.player_name,
            func.count(PlayerHistory.id).label('total_violations'),
            func.max(PlayerHistory.created_at).label('last_seen')
        ).filter(
            PlayerHistory.customer_id.in_(customer_ids)
        ).group_by(
            PlayerHistory.player_uuid,
            PlayerHistory.player_name
        )

        # Apply search filter
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    PlayerHistory.player_name.ilike(search_term),
                    PlayerHistory.player_uuid.ilike(search_term)
                )
            )

        # Get total count before pagination
        total_count = query.count()

        # Apply sorting
        if sort_by == "last_seen":
            order_col = func.max(PlayerHistory.created_at)
        elif sort_by == "violations":
            order_col = func.count(PlayerHistory.id)
        else:  # name
            order_col = PlayerHistory.player_name

        if order == "desc":
            query = query.order_by(desc(order_col))
        else:
            query = query.order_by(order_col)

        # Apply pagination
        offset = (page - 1) * per_page
        players = query.offset(offset).limit(per_page).all()

        # Enrich with ban status and tags
        result_players = []
        for player in players:
            # Check if player is banned (and ban hasn't expired)
            active_ban = get_active_ban_query(db, player.player_uuid, customer_ids).first()

            # Get player tags
            tags = db.query(PlayerTag.tag).filter(
                PlayerTag.player_uuid == player.player_uuid,
                PlayerTag.customer_id.in_(customer_ids)
            ).all()

            # Apply banned filter if specified
            if banned is not None and (active_ban is not None) != banned:
                continue

            # Apply tag filter if specified
            tag_list = [t.tag for t in tags]
            if tag and tag not in tag_list:
                continue

            # Check if player is muted
            active_mute = get_active_mute(db, customer_ids[0], player.player_uuid) if customer_ids else None

            result_players.append({
                "player_uuid": player.player_uuid,
                "player_name": player.player_name,
                "total_violations": player.total_violations,
                "last_seen": player.last_seen,
                "is_banned": active_ban is not None,
                "is_muted": active_mute is not None,
                "tags": tag_list
            })

        return {
            "players": result_players,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total_count,
                "pages": (total_count + per_page - 1) // per_page
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing players: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list players: {str(e)}"
        )


@router.get("/{player_uuid}", response_model=PlayerProfileResponse)
async def get_player_profile(
    player_uuid: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Get detailed player profile with full violation history

    Returns comprehensive player information including:
    - Ban and mute status
    - Violation breakdown by category
    - Action history
    - Admin notes and tags
    - Recent violations with context

    Caching: Player profiles are cached for 10 minutes to reduce database load.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Generate cache key (include customer_id for multi-tenancy)
        cache_key = f"{customer_ids[0]}:{player_uuid}"

        # Try to get from cache
        if _player_cache:
            try:
                cached_profile = _player_cache.get(cache_key)
                if cached_profile:
                    logger.info(f"Cache HIT: Player profile {player_uuid}")
                    return PlayerProfileResponse(**cached_profile)
            except Exception as e:
                logger.warning(f"Cache GET error for player {player_uuid}: {e}")

        # Get player history summary
        history = db.query(
            func.count(PlayerHistory.id).label('total_violations'),
            func.max(PlayerHistory.created_at).label('last_seen'),
            func.min(PlayerHistory.created_at).label('first_seen')
        ).filter(
            PlayerHistory.player_uuid == player_uuid,
            PlayerHistory.customer_id.in_(customer_ids)
        ).first()

        if not history or history.total_violations == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Player not found"
            )

        # Get player name (most recent)
        player_name = db.query(PlayerHistory.player_name).filter(
            PlayerHistory.player_uuid == player_uuid,
            PlayerHistory.customer_id.in_(customer_ids)
        ).order_by(desc(PlayerHistory.created_at)).first()

        # Get active ban (that hasn't expired)
        active_ban = get_active_ban_query(db, player_uuid, customer_ids).first()

        active_ban_dict = None
        if active_ban:
            active_ban_dict = {
                "id": active_ban.id,
                "reason": active_ban.reason,
                "duration": active_ban.duration,
                "banned_at": active_ban.banned_at,
                "expires_at": active_ban.expires_at,
                "banned_by": active_ban.banned_by,
                "ban_type": active_ban.ban_type
            }

        # Get active mute (that hasn't expired)
        active_mute = get_active_mute(db, customer_ids[0], player_uuid) if customer_ids else None

        # Get ban history
        ban_history = db.query(Ban).filter(
            Ban.player_uuid == player_uuid,
            Ban.customer_id.in_(customer_ids)
        ).order_by(desc(Ban.banned_at)).all()

        ban_history_list = [
            {
                "id": ban.id,
                "reason": ban.reason,
                "duration": ban.duration,
                "banned_at": ban.banned_at,
                "unbanned_at": ban.unbanned_at,
                "banned_by": ban.banned_by,
                "unbanned_by": ban.unbanned_by,
                "is_active": ban.is_active
            }
            for ban in ban_history
        ]

        # Get violation breakdown (by category from moderation_logs)
        violation_logs = db.query(ModerationLog).filter(
            ModerationLog.player_uuid == player_uuid,
            ModerationLog.customer_id.in_(customer_ids),
            ModerationLog.is_violation == True
        ).all()

        violation_breakdown = {}
        action_breakdown = {"warn": 0, "mute": 0, "kick": 0, "ban": 0}

        for log in violation_logs:
            # Count by category
            if log.categories:
                for category in log.categories:
                    violation_breakdown[category] = violation_breakdown.get(category, 0) + 1

            # Count by action
            if log.action_taken:
                action_breakdown[log.action_taken] = action_breakdown.get(log.action_taken, 0) + 1

        # Get player notes
        notes = db.query(PlayerNote).filter(
            PlayerNote.player_uuid == player_uuid,
            PlayerNote.customer_id.in_(customer_ids)
        ).order_by(desc(PlayerNote.created_at)).all()

        notes_list = [
            {
                "id": note.id,
                "note": note.note,
                "created_by": note.created_by,
                "created_at": note.created_at
            }
            for note in notes
        ]

        # Get player tags
        tags = db.query(PlayerTag.tag).filter(
            PlayerTag.player_uuid == player_uuid,
            PlayerTag.customer_id.in_(customer_ids)
        ).all()

        # Get recent violations (last 20)
        recent_violations = db.query(ModerationLog).filter(
            ModerationLog.player_uuid == player_uuid,
            ModerationLog.customer_id.in_(customer_ids),
            ModerationLog.is_violation == True
        ).order_by(desc(ModerationLog.created_at)).limit(20).all()

        recent_violations_list = [
            {
                "id": log.id,
                "message": log.message,
                "categories": log.categories,
                "confidence_score": log.confidence_score,
                "action_taken": log.action_taken,
                "created_at": log.created_at
            }
            for log in recent_violations
        ]

        # Build response
        profile_data = {
            "player_uuid": player_uuid,
            "player_name": player_name[0] if player_name else None,
            "total_violations": history.total_violations,
            "last_seen": history.last_seen,
            "first_seen": history.first_seen,
            "is_banned": active_ban is not None,
            "active_ban": active_ban_dict,
            "ban_history": ban_history_list,
            "is_muted": active_mute is not None,
            "violation_breakdown": violation_breakdown,
            "action_breakdown": action_breakdown,
            "notes": notes_list,
            "tags": [t.tag for t in tags],
            "recent_violations": recent_violations_list
        }

        # Cache the profile (10 minute TTL)
        if _player_cache:
            try:
                _player_cache.set(cache_key, profile_data)
                logger.info(f"Cache MISS: Player profile {player_uuid} cached")
            except Exception as e:
                logger.warning(f"Cache SET error for player {player_uuid}: {e}")

        return PlayerProfileResponse(**profile_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting player profile: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get player profile: {str(e)}"
        )


@router.post("/{player_uuid}/ban", response_model=BanResponse)
async def ban_player(
    player_uuid: str,
    ban_request: BanRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Ban a player with specified reason and duration

    Creates a ban record with automatic expiry handling.
    Supports player bans, IP bans, and multi-server bans.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Check if player already has active ban (that hasn't expired)
        existing_ban = get_active_ban_query(db, player_uuid, customer_ids).first()

        if existing_ban:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Player already has an active ban"
            )

        # Calculate expiry
        expires_at = calculate_ban_expiry(ban_request.duration)

        # Get player name from most recent record
        player_record = db.query(PlayerHistory).filter(
            PlayerHistory.player_uuid == player_uuid,
            PlayerHistory.customer_id.in_(customer_ids)
        ).order_by(desc(PlayerHistory.created_at)).first()

        player_name = player_record.player_name if player_record else None

        # Create ban record (use first customer_id for simplicity)
        ban = Ban(
            player_uuid=player_uuid,
            player_name=player_name,
            customer_id=customer_ids[0],
            server_id=ban_request.server_id,
            reason=ban_request.reason,
            duration=ban_request.duration or 'permanent',
            expires_at=expires_at,
            banned_by=user.email,
            is_active=True,
            ban_type=ban_request.ban_type,
            ip_address=ban_request.ip_address
        )

        db.add(ban)
        db.commit()
        db.refresh(ban)

        logger.info(f"Player {player_uuid} banned by {user.email} for: {ban_request.reason}")

        # Invalidate player cache (ban status changed)
        invalidate_player_cache(customer_ids[0], player_uuid)

        # Create pending action for plugin execution
        action = create_pending_action(
            db=db,
            customer_id=customer_ids[0],
            user_id=user.id,
            action_type='ban',
            player_uuid=player_uuid,
            player_name=player_name or player_uuid,
            reason=ban_request.reason,
            duration=ban_request.duration or 'permanent',
            expires_at=expires_at,
            action_params={
                'ban_type': ban_request.ban_type,
                'ip_address': ban_request.ip_address,
                'server_id': ban_request.server_id
            },
            created_by=user.email,
            source_type='player_ban',
            source_id=ban.id,
            priority=1  # Bans are highest priority
        )

        logger.info(f"Created pending ban action {action.id} for player {player_uuid}")

        # Audit logging (database persistence)
        AuditLogger.log_player_action(
            action=AuditAction.PLAYER_BANNED,
            user_id=user.id,
            customer_id=customer_ids[0],
            player_uuid=player_uuid,
            player_name=player_name,
            reason=ban_request.reason,
            duration=ban_request.duration or 'permanent',
            db=db,
            actor_email=user.email
        )

        # Try WebSocket push for immediate execution
        pushed_via_websocket = False
        if ban_request.server_id:
            # Find server by identifier
            server = db.query(Server).filter(
                Server.server_identifier == ban_request.server_id,
                Server.user_id == user.id
            ).first()

            if server and server.server_identifier:
                try:
                    pushed_via_websocket = await push_action_to_plugin(
                        server_identifier=server.server_identifier,
                        action_id=action.id,
                        action_type='ban',
                        player_uuid=player_uuid,
                        player_name=player_name or player_uuid,
                        reason=ban_request.reason,
                        duration=ban_request.duration or 'permanent',
                        expires_at=expires_at,
                        action_params={
                            'ban_type': ban_request.ban_type,
                            'ip_address': ban_request.ip_address
                        },
                        priority=1
                    )
                    if pushed_via_websocket:
                        action.status = 'claimed'
                        action.claimed_by = server.server_identifier
                        db.commit()
                        logger.info(f"Ban action {action.id} pushed via WebSocket to {server.server_identifier}")
                except Exception as ws_error:
                    logger.warning(f"WebSocket push failed for ban action {action.id}: {ws_error}")
        else:
            # Push to all user's servers
            servers = db.query(Server).filter(Server.user_id == user.id).all()
            for server in servers:
                if server.server_identifier:
                    try:
                        pushed = await push_action_to_plugin(
                            server_identifier=server.server_identifier,
                            action_id=action.id,
                            action_type='ban',
                            player_uuid=player_uuid,
                            player_name=player_name or player_uuid,
                            reason=ban_request.reason,
                            duration=ban_request.duration or 'permanent',
                            expires_at=expires_at,
                            action_params={
                                'ban_type': ban_request.ban_type,
                                'ip_address': ban_request.ip_address
                            },
                            priority=1
                        )
                        if pushed:
                            pushed_via_websocket = True
                            logger.info(f"Ban action pushed to server {server.server_identifier}")
                    except Exception as ws_error:
                        logger.warning(f"WebSocket push failed for server {server.server_identifier}: {ws_error}")

        # Notify dashboard user of action status
        asyncio.create_task(notify_dashboard_of_action(
            user_id=user.id,
            action_id=action.id,
            action_type='ban',
            player_name=player_name or player_uuid,
            status='created' if not pushed_via_websocket else 'executing'
        ))

        return BanResponse(
            success=True,
            message=f"Player banned successfully. {'Action pushed to plugin.' if pushed_via_websocket else 'Action queued for plugin execution.'}",
            ban_id=ban.id,
            expires_at=expires_at
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error banning player: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ban player: {str(e)}"
        )


@router.delete("/{player_uuid}/ban", response_model=UnbanResponse)
async def unban_player(
    player_uuid: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Unban a player by deactivating their active ban

    Sets the ban as inactive and records who unbanned the player.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Find active ban (that hasn't expired)
        active_ban = get_active_ban_query(db, player_uuid, customer_ids).first()

        if not active_ban:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active ban found for this player"
            )

        # Deactivate ban
        active_ban.is_active = False
        active_ban.unbanned_at = datetime.utcnow()
        active_ban.unbanned_by = user.email

        db.commit()

        logger.info(f"Player {player_uuid} unbanned by {user.email}")

        # Invalidate player cache (ban status changed)
        invalidate_player_cache(customer_ids[0], player_uuid)

        # Create pending action for plugin execution
        action = create_pending_action(
            db=db,
            customer_id=customer_ids[0],
            user_id=user.id,
            action_type='unban',
            player_uuid=player_uuid,
            player_name=active_ban.player_name or player_uuid,
            reason=f"Ban lifted by {user.email}",
            created_by=user.email,
            source_type='player_unban',
            source_id=active_ban.id,
            priority=2  # Unbans are high priority
        )

        logger.info(f"Created pending unban action {action.id} for player {player_uuid}")

        # Audit logging (database persistence)
        AuditLogger.log_player_action(
            action=AuditAction.PLAYER_UNBANNED,
            user_id=user.id,
            customer_id=customer_ids[0],
            player_uuid=player_uuid,
            player_name=active_ban.player_name,
            reason=f"Ban lifted by {user.email}",
            db=db,
            actor_email=user.email
        )

        # Try WebSocket push for immediate execution (to all user's servers)
        pushed_via_websocket = False
        servers = db.query(Server).filter(Server.user_id == user.id).all()
        for server in servers:
            if server.server_identifier:
                try:
                    pushed = await push_action_to_plugin(
                        server_identifier=server.server_identifier,
                        action_id=action.id,
                        action_type='unban',
                        player_uuid=player_uuid,
                        player_name=active_ban.player_name or player_uuid,
                        reason=f"Ban lifted by {user.email}",
                        priority=2
                    )
                    if pushed:
                        pushed_via_websocket = True
                        logger.info(f"Unban action pushed to server {server.server_identifier}")
                except Exception as ws_error:
                    logger.warning(f"WebSocket push failed for server {server.server_identifier}: {ws_error}")

        # Notify dashboard user of action status
        asyncio.create_task(notify_dashboard_of_action(
            user_id=user.id,
            action_id=action.id,
            action_type='unban',
            player_name=active_ban.player_name or player_uuid,
            status='created' if not pushed_via_websocket else 'executing'
        ))

        return UnbanResponse(
            success=True,
            message=f"Player unbanned successfully. {'Action pushed to plugin.' if pushed_via_websocket else 'Action queued for plugin execution.'}"
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error unbanning player: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to unban player: {str(e)}"
        )


@router.post("/{player_uuid}/mute", response_model=MuteResponse)
async def mute_player(
    player_uuid: str,
    mute_request: MuteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Mute a player with specified reason and duration

    Creates a mute record with automatic expiry handling.
    Players can be muted server-wide or on specific servers.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Check if player already has active mute (that hasn't expired)
        existing_mute = get_active_mute(db, customer_ids[0], player_uuid)

        if existing_mute:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Player already has an active mute"
            )

        # Get player name from most recent record
        player_record = db.query(PlayerHistory).filter(
            PlayerHistory.player_uuid == player_uuid,
            PlayerHistory.customer_id.in_(customer_ids)
        ).order_by(desc(PlayerHistory.created_at)).first()

        if not player_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Player not found"
            )

        player_name = player_record.player_name

        # Create mute using CRUD function
        mute = create_mute(
            db=db,
            customer_id=customer_ids[0],
            player_uuid=player_uuid,
            player_name=player_name,
            reason=mute_request.reason,
            duration=mute_request.duration,
            issued_by=user.email,
            server_id=mute_request.server_id
        )

        logger.info(f"Player {player_uuid} muted by {user.email} for {mute_request.duration}: {mute_request.reason}")

        # Invalidate player cache (mute status changed)
        invalidate_player_cache(customer_ids[0], player_uuid)

        # Create pending action for plugin execution
        action = create_pending_action(
            db=db,
            customer_id=customer_ids[0],
            user_id=user.id,
            action_type='mute',
            player_uuid=player_uuid,
            player_name=player_name,
            reason=mute_request.reason,
            duration=mute_request.duration,
            expires_at=mute.expires_at,
            action_params={'server_id': mute_request.server_id},
            created_by=user.email,
            source_type='player_mute',
            source_id=mute.id,
            priority=5  # Mutes are moderate priority
        )

        logger.info(f"Created pending mute action {action.id} for player {player_uuid}")

        # Audit logging (database persistence)
        AuditLogger.log_player_action(
            action=AuditAction.PLAYER_MUTED,
            user_id=user.id,
            customer_id=customer_ids[0],
            player_uuid=player_uuid,
            player_name=player_name,
            reason=mute_request.reason,
            duration=mute_request.duration,
            db=db,
            actor_email=user.email
        )

        # Try WebSocket push for immediate execution
        pushed_via_websocket = False
        if mute_request.server_id:
            # Find server by identifier
            server = db.query(Server).filter(
                Server.server_identifier == mute_request.server_id,
                Server.user_id == user.id
            ).first()

            if server and server.server_identifier:
                try:
                    pushed_via_websocket = await push_action_to_plugin(
                        server_identifier=server.server_identifier,
                        action_id=action.id,
                        action_type='mute',
                        player_uuid=player_uuid,
                        player_name=player_name,
                        reason=mute_request.reason,
                        duration=mute_request.duration,
                        expires_at=mute.expires_at,
                        priority=5
                    )
                    if pushed_via_websocket:
                        action.status = 'claimed'
                        action.claimed_by = server.server_identifier
                        db.commit()
                        logger.info(f"Mute action {action.id} pushed via WebSocket to {server.server_identifier}")
                except Exception as ws_error:
                    logger.warning(f"WebSocket push failed for mute action {action.id}: {ws_error}")
        else:
            # Push to all user's servers
            servers = db.query(Server).filter(Server.user_id == user.id).all()
            for server in servers:
                if server.server_identifier:
                    try:
                        pushed = await push_action_to_plugin(
                            server_identifier=server.server_identifier,
                            action_id=action.id,
                            action_type='mute',
                            player_uuid=player_uuid,
                            player_name=player_name,
                            reason=mute_request.reason,
                            duration=mute_request.duration,
                            expires_at=mute.expires_at,
                            priority=5
                        )
                        if pushed:
                            pushed_via_websocket = True
                            logger.info(f"Mute action pushed to server {server.server_identifier}")
                    except Exception as ws_error:
                        logger.warning(f"WebSocket push failed for server {server.server_identifier}: {ws_error}")

        # Notify dashboard user of action status
        asyncio.create_task(notify_dashboard_of_action(
            user_id=user.id,
            action_id=action.id,
            action_type='mute',
            player_name=player_name,
            status='created' if not pushed_via_websocket else 'executing'
        ))

        return MuteResponse(
            success=True,
            message=f"Player muted successfully for {mute_request.duration}. {'Action pushed to plugin.' if pushed_via_websocket else 'Action queued for plugin execution.'}",
            mute_id=mute.id,
            expires_at=mute.expires_at
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error muting player: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to mute player: {str(e)}"
        )


@router.delete("/{player_uuid}/mute", response_model=UnmuteResponse)
async def unmute_player_endpoint(
    player_uuid: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Unmute a player by deactivating their active mute

    Sets the mute as inactive and records who unmuted the player.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Find active mute (that hasn't expired)
        active_mute = get_active_mute(db, customer_ids[0], player_uuid)

        if not active_mute:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active mute found for this player"
            )

        # Unmute using CRUD function
        unmute_player(
            db=db,
            customer_id=customer_ids[0],
            player_uuid=player_uuid,
            unmuted_by=user.email,
            server_id=active_mute.server_id
        )

        logger.info(f"Player {player_uuid} unmuted by {user.email}")

        # Invalidate player cache (mute status changed)
        invalidate_player_cache(customer_ids[0], player_uuid)

        # Create pending action for plugin execution
        action = create_pending_action(
            db=db,
            customer_id=customer_ids[0],
            user_id=user.id,
            action_type='unmute',
            player_uuid=player_uuid,
            player_name=active_mute.player_name or player_uuid,
            reason=f"Mute lifted by {user.email}",
            created_by=user.email,
            source_type='player_unmute',
            source_id=active_mute.id,
            priority=5  # Unmutes are moderate priority
        )

        logger.info(f"Created pending unmute action {action.id} for player {player_uuid}")

        # Audit logging (database persistence)
        AuditLogger.log_player_action(
            action=AuditAction.PLAYER_UNMUTED,
            user_id=user.id,
            customer_id=customer_ids[0],
            player_uuid=player_uuid,
            player_name=active_mute.player_name,
            reason=f"Mute lifted by {user.email}",
            db=db,
            actor_email=user.email
        )

        # Try WebSocket push for immediate execution (to all user's servers)
        pushed_via_websocket = False
        servers = db.query(Server).filter(Server.user_id == user.id).all()
        for server in servers:
            if server.server_identifier:
                try:
                    pushed = await push_action_to_plugin(
                        server_identifier=server.server_identifier,
                        action_id=action.id,
                        action_type='unmute',
                        player_uuid=player_uuid,
                        player_name=active_mute.player_name or player_uuid,
                        reason=f"Mute lifted by {user.email}",
                        priority=5
                    )
                    if pushed:
                        pushed_via_websocket = True
                        logger.info(f"Unmute action pushed to server {server.server_identifier}")
                except Exception as ws_error:
                    logger.warning(f"WebSocket push failed for server {server.server_identifier}: {ws_error}")

        # Notify dashboard user of action status
        asyncio.create_task(notify_dashboard_of_action(
            user_id=user.id,
            action_id=action.id,
            action_type='unmute',
            player_name=active_mute.player_name or player_uuid,
            status='created' if not pushed_via_websocket else 'executing'
        ))

        return UnmuteResponse(
            success=True,
            message=f"Player unmuted successfully. {'Action pushed to plugin.' if pushed_via_websocket else 'Action queued for plugin execution.'}"
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error unmuting player: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to unmute player: {str(e)}"
        )


@router.get("/{player_uuid}/mute-history")
async def get_player_mute_history(
    player_uuid: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of records")
):
    """
    Get mute history for a player

    Returns all mutes (active and historical) for the specified player,
    ordered by most recent first.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Get mute history
        mutes = get_mute_history(db, customer_ids[0], player_uuid, limit)

        # Format response
        mutes_list = []
        active_count = 0
        for mute in mutes:
            is_expired = False
            if mute.expires_at and datetime.utcnow() > mute.expires_at:
                is_expired = True

            if mute.is_active and not is_expired:
                active_count += 1

            mutes_list.append({
                "id": mute.id,
                "reason": mute.reason,
                "issued_by": mute.issued_by,
                "issued_at": mute.issued_at,
                "expires_at": mute.expires_at,
                "unmuted_at": mute.unmuted_at,
                "unmuted_by": mute.unmuted_by,
                "is_active": mute.is_active and not is_expired,
                "server_id": mute.server_id
            })

        return {
            "success": True,
            "total_mutes": len(mutes),
            "active_count": active_count,
            "mutes": mutes_list
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting mute history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get mute history: {str(e)}"
        )


@router.post("/{player_uuid}/notes")
async def add_player_note(
    player_uuid: str,
    note_request: NoteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Add an admin note to a player's profile

    Notes are visible to all admins and help track player behavior patterns.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Create note (use first customer_id)
        note = PlayerNote(
            player_uuid=player_uuid,
            customer_id=customer_ids[0],
            created_by=user.email,
            note=note_request.note
        )

        db.add(note)
        db.commit()
        db.refresh(note)

        logger.info(f"Note added to player {player_uuid} by {user.email}")

        # Invalidate player cache (note added)
        invalidate_player_cache(customer_ids[0], player_uuid)

        return {
            "success": True,
            "message": "Note added successfully",
            "note_id": note.id,
            "created_at": note.created_at
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error adding player note: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add note: {str(e)}"
        )


@router.post("/{player_uuid}/tags")
async def add_player_tag(
    player_uuid: str,
    tag_request: TagRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Add a tag to a player (VIP, Staff, Suspicious, etc.)

    Tags help categorize and filter players in the dashboard.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Check if tag already exists
        existing_tag = db.query(PlayerTag).filter(
            PlayerTag.player_uuid == player_uuid,
            PlayerTag.customer_id.in_(customer_ids),
            PlayerTag.tag == tag_request.tag
        ).first()

        if existing_tag:
            return {
                "success": True,
                "message": "Tag already exists",
                "tag_id": existing_tag.id
            }

        # Create tag (use first customer_id)
        tag = PlayerTag(
            player_uuid=player_uuid,
            customer_id=customer_ids[0],
            tag=tag_request.tag,
            created_by=user.email
        )

        db.add(tag)
        db.commit()
        db.refresh(tag)

        logger.info(f"Tag '{tag_request.tag}' added to player {player_uuid} by {user.email}")

        # Invalidate player cache (tag added)
        invalidate_player_cache(customer_ids[0], player_uuid)

        return {
            "success": True,
            "message": "Tag added successfully",
            "tag_id": tag.id,
            "created_at": tag.created_at
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error adding player tag: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add tag: {str(e)}"
        )


@router.delete("/{player_uuid}/tags/{tag}")
async def remove_player_tag(
    player_uuid: str,
    tag: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Remove a tag from a player
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Find and delete tag
        tag_record = db.query(PlayerTag).filter(
            PlayerTag.player_uuid == player_uuid,
            PlayerTag.customer_id.in_(customer_ids),
            PlayerTag.tag == tag
        ).first()

        if not tag_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tag not found"
            )

        db.delete(tag_record)
        db.commit()

        logger.info(f"Tag '{tag}' removed from player {player_uuid} by {user.email}")

        # Invalidate player cache (tag removed)
        invalidate_player_cache(customer_ids[0], player_uuid)

        return {
            "success": True,
            "message": "Tag removed successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error removing player tag: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove tag: {str(e)}"
        )


# ============================================================================
# MUTE MANAGEMENT ENDPOINTS (Separate from player-specific routes)
# ============================================================================

# Create a separate router for mute-specific endpoints (not player-specific)
mutes_router = APIRouter(prefix="/api/mutes", tags=["Mute Management"])


@mutes_router.get("/active")
async def list_active_mutes(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=100, description="Items per page")
):
    """
    List all active mutes for the customer

    Returns paginated list of all currently active mutes across all players.
    Useful for dashboard overview of muted players.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Calculate offset
        offset = (page - 1) * per_page

        # Get active mutes
        mutes = get_active_mutes_for_customer(
            db,
            customer_ids[0],
            limit=per_page,
            offset=offset
        )

        # Get total count for pagination
        total_count = db.query(Mute).filter(
            Mute.customer_id.in_(customer_ids),
            Mute.is_active == True,
            or_(
                Mute.expires_at.is_(None),
                Mute.expires_at > datetime.utcnow()
            )
        ).count()

        # Format response
        mutes_list = []
        for mute in mutes:
            # Calculate remaining time
            remaining_minutes = None
            if mute.expires_at:
                remaining_delta = mute.expires_at - datetime.utcnow()
                remaining_minutes = max(0, int(remaining_delta.total_seconds() / 60))

            mutes_list.append({
                "id": mute.id,
                "player_uuid": mute.player_uuid,
                "player_name": mute.player_name,
                "reason": mute.reason,
                "issued_by": mute.issued_by,
                "issued_at": mute.issued_at,
                "expires_at": mute.expires_at,
                "remaining_minutes": remaining_minutes,
                "server_id": mute.server_id,
                "is_global": mute.server_id is None
            })

        return {
            "success": True,
            "mutes": mutes_list,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total_count,
                "pages": (total_count + per_page - 1) // per_page
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing active mutes: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list active mutes: {str(e)}"
        )
