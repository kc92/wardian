"""
Pre-Filter Configuration API Routes

Provides endpoints for managing per-server pre-filter configuration,
testing pre-filter rules, and managing URL whitelists.
"""

from fastapi import APIRouter, Depends, HTTPException, status as http_status
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
import logging

from ..db.database import get_db
from ..db.crud import get_effective_prefilter_config, get_customer_config
from ..db.models import Server, ServerConfig, UrlWhitelist, User
from .auth_utils import require_jwt_auth
from ..ai.prefilter import PreFilter
from ..ai.game_rules import get_game_rules
from ..ai.tolerance_levels import get_tolerance_level, get_default_tolerance_for_game

# Import Redis cache for configuration caching
try:
    from ..cache import ConfigCache, get_redis_cache
    CACHE_AVAILABLE = True
except ImportError:
    CACHE_AVAILABLE = False

logger = logging.getLogger(__name__)

# Initialize config cache if Redis available
_config_cache = None
if CACHE_AVAILABLE:
    redis_cache = get_redis_cache()
    if redis_cache and redis_cache.health_check():
        _config_cache = ConfigCache(redis_cache, default_ttl=1800)  # 30 minute TTL
        logger.info("✓ Pre-filter configuration caching enabled (Redis)")
    else:
        logger.warning("Redis unavailable - configuration caching disabled")

router = APIRouter(prefix="/api", tags=["Pre-Filter Configuration"])


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class PreFilterConfigUpdate(BaseModel):
    """Update pre-filter configuration for a server."""
    enabled: Optional[bool] = Field(None, description="Enable/disable pre-filter")
    block_urls: Optional[bool] = Field(None, description="Block URLs")
    block_spam: Optional[bool] = Field(None, description="Block spam patterns")
    max_caps_percentage: Optional[int] = Field(None, ge=0, le=100, description="Max caps percentage")
    tolerance_level: Optional[str] = Field(None, description="Tolerance level: strict/moderate/lenient")
    custom_blocked_words: Optional[List[str]] = Field(None, description="Custom blocked words")


class PreFilterConfigResponse(BaseModel):
    """Pre-filter configuration response."""
    server_id: Optional[int]
    server_name: Optional[str]
    game_type: str
    config: Dict[str, Any]
    inherited_from: str  # "server", "customer", or "game_default"
    effective_config: Dict[str, Any]


class TestMessageRequest(BaseModel):
    """Test a message against pre-filter rules."""
    message: str = Field(..., max_length=500, description="Message to test")
    server_id: Optional[int] = Field(None, description="Server ID for server-specific config")
    game_type: Optional[str] = Field("minecraft", description="Game type")
    tolerance_level: Optional[str] = Field(None, description="Override tolerance level")


class TestMessageResponse(BaseModel):
    """Result of testing a message."""
    message: str
    would_be_filtered: bool
    action: Optional[str]
    category: Optional[str]
    severity: Optional[int]
    confidence: Optional[float]
    reasoning: Optional[str]
    filtered_pre_llm: bool
    matched_pattern: Optional[str]


class GamePatternInfo(BaseModel):
    """Information about game-specific patterns."""
    game_type: str
    pattern_count: int
    patterns: List[Dict[str, str]]


class UrlWhitelistEntry(BaseModel):
    """URL whitelist entry."""
    domain: str = Field(..., max_length=255)
    category: str = Field(..., description="gaming_platform, media_hosting, community, etc.")
    description: Optional[str] = None
    is_global: bool = Field(False, description="Applies to all games")


class UrlWhitelistResponse(BaseModel):
    """URL whitelist response."""
    id: int
    game_type: str
    domain: str
    category: str
    description: Optional[str]
    is_active: bool
    is_global: bool


# ============================================================================
# PRE-FILTER CONFIG ENDPOINTS
# ============================================================================

@router.get("/servers/{server_id}/prefilter-config", response_model=PreFilterConfigResponse)
async def get_server_prefilter_config(
    server_id: int,
    user: Dict = Depends(require_jwt_auth),
    db: Session = Depends(get_db)
):
    """
    Get effective pre-filter configuration for a server.

    Returns the merged configuration considering inheritance:
    server config → customer config → game defaults

    Caching: Configurations are cached for 30 minutes to reduce database load.
    """
    # Generate cache key
    cache_key = f"server_{server_id}"

    # Try to get from cache
    if _config_cache:
        try:
            cached_config = _config_cache.get("prefilter", cache_key)
            if cached_config:
                logger.info(f"Cache HIT: Pre-filter config for server {server_id}")
                return PreFilterConfigResponse(**cached_config)
        except Exception as e:
            logger.warning(f"Cache GET error for server config {server_id}: {e}")

    # Verify server ownership
    server = db.query(Server).join(User).filter(
        Server.id == server_id,
        User.id == user["user_id"]
    ).first()

    if not server:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Server not found"
        )

    # Get effective config
    effective_config = get_effective_prefilter_config(
        db=db,
        customer_id=user["customer_id"],
        server_id=server_id,
        game_type=server.game_type
    )

    # Determine inheritance source
    server_config = db.query(ServerConfig).filter(
        ServerConfig.server_id == server_id
    ).first()

    if server_config and server_config.pre_filter_config:
        inherited_from = "server"
        config = server_config.pre_filter_config
    else:
        customer_config = get_customer_config(db, user["customer_id"])
        if customer_config and customer_config.pre_filter_config:
            inherited_from = "customer"
            config = customer_config.pre_filter_config
        else:
            inherited_from = "game_default"
            config = {}

    # Build response
    response_data = {
        "server_id": server_id,
        "server_name": server.name,
        "game_type": server.game_type,
        "config": config,
        "inherited_from": inherited_from,
        "effective_config": effective_config
    }

    # Cache the configuration (30 minute TTL)
    if _config_cache:
        try:
            _config_cache.set("prefilter", cache_key, response_data)
            logger.info(f"Cache MISS: Pre-filter config for server {server_id} cached")
        except Exception as e:
            logger.warning(f"Cache SET error for server config {server_id}: {e}")

    return PreFilterConfigResponse(**response_data)


@router.put("/servers/{server_id}/prefilter-config", response_model=PreFilterConfigResponse)
async def update_server_prefilter_config(
    server_id: int,
    config_update: PreFilterConfigUpdate,
    user: Dict = Depends(require_jwt_auth),
    db: Session = Depends(get_db)
):
    """
    Update pre-filter configuration for a specific server.

    Creates or updates server-specific overrides.
    """
    # Verify server ownership
    server = db.query(Server).join(User).filter(
        Server.id == server_id,
        User.id == user["user_id"]
    ).first()

    if not server:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Server not found"
        )

    # Get or create server config
    server_config = db.query(ServerConfig).filter(
        ServerConfig.server_id == server_id
    ).first()

    if not server_config:
        server_config = ServerConfig(server_id=server_id)
        db.add(server_config)

    # Initialize pre_filter_config if None
    if server_config.pre_filter_config is None:
        server_config.pre_filter_config = {}

    # Update config fields (only update provided fields)
    config_dict = config_update.dict(exclude_unset=True)
    server_config.pre_filter_config.update(config_dict)

    # Mark as modified (for SQLAlchemy to detect JSONB change)
    from sqlalchemy.orm.attributes import flag_modified
    flag_modified(server_config, "pre_filter_config")

    db.commit()
    db.refresh(server_config)

    logger.info(f"Updated pre-filter config for server {server_id}: {config_dict}")

    # Invalidate cache (config changed)
    if _config_cache:
        try:
            cache_key = f"server_{server_id}"
            _config_cache.invalidate("prefilter", cache_key)
            logger.info(f"Cache invalidated for server {server_id} pre-filter config")
        except Exception as e:
            logger.warning(f"Cache invalidation error for server {server_id}: {e}")

    # Return updated effective config
    return await get_server_prefilter_config(server_id, user, db)


@router.delete("/servers/{server_id}/prefilter-config")
async def reset_server_prefilter_config(
    server_id: int,
    user: Dict = Depends(require_jwt_auth),
    db: Session = Depends(get_db)
):
    """
    Reset server-specific pre-filter config to inherit from customer defaults.

    Removes all server-specific overrides.
    """
    # Verify server ownership
    server = db.query(Server).join(User).filter(
        Server.id == server_id,
        User.id == user["user_id"]
    ).first()

    if not server:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Server not found"
        )

    # Get server config
    server_config = db.query(ServerConfig).filter(
        ServerConfig.server_id == server_id
    ).first()

    if server_config:
        server_config.pre_filter_config = None
        db.commit()
        logger.info(f"Reset pre-filter config for server {server_id} to inherit from customer defaults")

    # Invalidate cache (config reset)
    if _config_cache:
        try:
            cache_key = f"server_{server_id}"
            _config_cache.invalidate("prefilter", cache_key)
            logger.info(f"Cache invalidated for server {server_id} pre-filter config (reset)")
        except Exception as e:
            logger.warning(f"Cache invalidation error for server {server_id}: {e}")

    return {"message": "Pre-filter configuration reset to defaults"}


# ============================================================================
# TESTING ENDPOINTS
# ============================================================================

@router.post("/prefilter/test", response_model=TestMessageResponse)
async def test_message_prefilter(
    request: TestMessageRequest,
    user: Dict = Depends(require_jwt_auth),
    db: Session = Depends(get_db)
):
    """
    Test a message against pre-filter rules.

    Useful for testing configuration before applying it.
    Does not log or affect any statistics.
    """
    # Get effective config
    if request.server_id:
        # Verify server ownership
        server = db.query(Server).join(User).filter(
            Server.id == request.server_id,
            User.id == user["user_id"]
        ).first()

        if not server:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Server not found"
            )

        game_type = server.game_type
        config = get_effective_prefilter_config(
            db=db,
            customer_id=user["customer_id"],
            server_id=request.server_id,
            game_type=game_type
        )
    else:
        game_type = request.game_type
        config = get_effective_prefilter_config(
            db=db,
            customer_id=user["customer_id"],
            game_type=game_type
        )

    # Override tolerance level if provided
    tolerance_level = request.tolerance_level or config.get("tolerance_level")

    # Initialize pre-filter
    pre_filter = PreFilter()

    # Test message
    result = pre_filter.check_message(
        message=request.message,
        config=config,
        game_type=game_type,
        tolerance_level=tolerance_level,
        db=db
    )

    if result:
        # Message was filtered
        return TestMessageResponse(
            message=request.message,
            would_be_filtered=True,
            action=result.get("action"),
            category=result.get("category"),
            severity=result.get("severity"),
            confidence=result.get("confidence"),
            reasoning=result.get("reasoning"),
            filtered_pre_llm=True,
            matched_pattern=result.get("matched_pattern")
        )
    else:
        # Message passed pre-filter (would go to LLM)
        return TestMessageResponse(
            message=request.message,
            would_be_filtered=False,
            action=None,
            category=None,
            severity=None,
            confidence=None,
            reasoning="Message passed pre-filter and would be sent to AI for analysis",
            filtered_pre_llm=False,
            matched_pattern=None
        )


@router.get("/prefilter/patterns", response_model=List[GamePatternInfo])
async def get_game_patterns(
    user: Dict = Depends(require_jwt_auth)
):
    """
    Get list of all game-specific spam patterns.

    Useful for understanding what each game's rules detect.
    """
    game_types = ["minecraft", "rust", "zomboid", "gmod", "fivem"]
    patterns_info = []

    for game_type in game_types:
        rules = get_game_rules(game_type)

        patterns = []
        for i, pattern in enumerate(rules.spam_patterns):
            patterns.append({
                "id": f"{game_type}_{i}",
                "pattern": pattern[:100],  # Truncate long patterns
                "description": f"Pattern {i+1}"
            })

        patterns_info.append(GamePatternInfo(
            game_type=game_type,
            pattern_count=len(rules.spam_patterns),
            patterns=patterns
        ))

    return patterns_info


# ============================================================================
# URL WHITELIST ENDPOINTS
# ============================================================================

@router.get("/url-whitelist", response_model=List[UrlWhitelistResponse])
async def get_url_whitelist(
    game_type: Optional[str] = None,
    category: Optional[str] = None,
    user: Dict = Depends(require_jwt_auth),
    db: Session = Depends(get_db)
):
    """
    Get URL whitelist entries.

    Can be filtered by game type or category.
    """
    query = db.query(UrlWhitelist).filter(UrlWhitelist.is_active == True)

    if game_type:
        # Get global + game-specific entries
        query = query.filter(
            (UrlWhitelist.game_type == game_type) | (UrlWhitelist.is_global == True)
        )

    if category:
        query = query.filter(UrlWhitelist.category == category)

    entries = query.order_by(UrlWhitelist.domain).all()

    return [
        UrlWhitelistResponse(
            id=entry.id,
            game_type=entry.game_type,
            domain=entry.domain,
            category=entry.category,
            description=entry.description,
            is_active=entry.is_active,
            is_global=entry.is_global
        )
        for entry in entries
    ]


@router.post("/url-whitelist", response_model=UrlWhitelistResponse, status_code=http_status.HTTP_201_CREATED)
async def add_url_whitelist(
    entry: UrlWhitelistEntry,
    game_type: str,
    user: Dict = Depends(require_jwt_auth),
    db: Session = Depends(get_db)
):
    """
    Add a domain to the URL whitelist.

    Note: This is a global operation (admin only in future).
    For now, users can add custom whitelists to their server config.
    """
    # Check if domain already exists for this game type
    existing = db.query(UrlWhitelist).filter(
        UrlWhitelist.domain == entry.domain,
        UrlWhitelist.game_type == game_type
    ).first()

    if existing:
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail=f"Domain {entry.domain} already whitelisted for {game_type}"
        )

    # Create new whitelist entry
    new_entry = UrlWhitelist(
        game_type=game_type,
        domain=entry.domain.lower(),
        category=entry.category,
        description=entry.description,
        is_global=entry.is_global,
        is_active=True
    )

    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)

    logger.info(f"Added URL whitelist entry: {entry.domain} for {game_type}")

    return UrlWhitelistResponse(
        id=new_entry.id,
        game_type=new_entry.game_type,
        domain=new_entry.domain,
        category=new_entry.category,
        description=new_entry.description,
        is_active=new_entry.is_active,
        is_global=new_entry.is_global
    )


@router.delete("/url-whitelist/{entry_id}", status_code=http_status.HTTP_204_NO_CONTENT)
async def remove_url_whitelist(
    entry_id: int,
    user: Dict = Depends(require_jwt_auth),
    db: Session = Depends(get_db)
):
    """
    Remove a domain from the URL whitelist.

    Note: This is a global operation (admin only in future).
    """
    entry = db.query(UrlWhitelist).filter(UrlWhitelist.id == entry_id).first()

    if not entry:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Whitelist entry not found"
        )

    db.delete(entry)
    db.commit()

    logger.info(f"Removed URL whitelist entry: {entry.domain}")

    return None
