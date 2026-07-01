"""
Dashboard API Endpoints
Version: 1.0.0
Created: 2025-10-25

This module provides API endpoints for the customer dashboard portal.
Endpoints return analytics, configuration, and usage statistics for
server owners to monitor their AI moderator performance.
"""

from datetime import datetime
from typing import Optional, List, Any, Dict
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, validator
from sqlalchemy.orm import Session
import logging

from ..db.database import get_db
from ..db.models import Customer, ModerationLog, CustomerConfig, User, ApiKey
from ..db.analytics import (
    get_overview_stats,
    get_time_series_data,
    get_player_profile,
    get_top_violators,
    get_action_distribution,
    get_usage_statistics,
    get_performance_metrics
)
from ..db.crud import get_customer_config
from .auth import require_api_key
from .auth_utils import get_current_active_user

logger = logging.getLogger(__name__)

# Create router with prefix and tags
router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_user_customer_ids(user: User, db: Session) -> List[str]:
    """
    Get all customer_ids associated with a user's API keys.

    Args:
        user: Authenticated user
        db: Database session

    Returns:
        List of customer_ids (can be empty if user has no API keys yet)
    """
    api_keys = db.query(ApiKey).filter(
        ApiKey.user_id == user.id,
        ApiKey.is_active == True
    ).all()

    return [key.customer_id for key in api_keys]


# ============================================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================================

class StatsData(BaseModel):
    """Statistics for dashboard summary cards"""
    total_messages: int
    filtered_messages: int
    actions_taken: int
    unique_players: int
    pre_filter_rate: float
    avg_response_time_ms: int


class TrendData(BaseModel):
    """Trend indicators for metrics"""
    messages: str
    violations: str


class OverviewResponse(BaseModel):
    """Dashboard overview response"""
    period: str
    stats: StatsData
    action_breakdown: Dict[str, int]
    trend: TrendData

    class Config:
        json_schema_extra = {
            "example": {
                "period": "24h",
                "stats": {
                    "total_messages": 1247,
                    "filtered_messages": 89,
                    "actions_taken": 23,
                    "unique_players": 45,
                    "pre_filter_rate": 0.78,
                    "avg_response_time_ms": 2834
                },
                "action_breakdown": {
                    "warn": 15,
                    "mute": 6,
                    "kick": 2,
                    "ban": 0
                },
                "trend": {
                    "messages": "+12%",
                    "violations": "-8%"
                }
            }
        }


class LogEntry(BaseModel):
    """Single moderation log entry"""
    id: int
    created_at: datetime = Field(serialization_alias='timestamp')  # Maps to 'timestamp' in JSON response
    player_uuid: str
    player_name: str
    message: str
    final_action: str
    ai_confidence: Optional[float] = None
    ai_reasoning: Optional[str] = None
    filtered_pre_llm: bool
    processing_time_ms: Optional[int] = None

    class Config:
        from_attributes = True
        populate_by_name = True


class LogsResponse(BaseModel):
    """Paginated logs response"""
    total: int
    limit: int
    offset: int
    logs: List[LogEntry]

    class Config:
        json_schema_extra = {
            "example": {
                "total": 1247,
                "limit": 50,
                "offset": 0,
                "logs": [
                    {
                        "id": 12847,
                        "timestamp": "2025-10-25T14:32:18Z",
                        "player_uuid": "550e8400-e29b-41d4-a716-446655440000",
                        "player_name": "Steve123",
                        "message": "ur mom lol",
                        "final_action": "warn",
                        "ai_confidence": 0.89,
                        "ai_reasoning": "Mild disrespect, first offense",
                        "filtered_pre_llm": False,
                        "processing_time_ms": 2745
                    }
                ]
            }
        }


class TimeSeriesPoint(BaseModel):
    """Single time-series data point"""
    date: str
    messages: int
    violations: int
    actions: int
    unique_players: int
    avg_response_time_ms: int


class AnalyticsResponse(BaseModel):
    """Analytics time-series response"""
    period: str
    granularity: str
    data: List[TimeSeriesPoint]
    totals: Dict[str, int]


class PlayerStats(BaseModel):
    """Player statistics"""
    total_messages: int
    violations: int
    actions_received: int
    first_seen: str
    last_seen: str
    violation_rate: float


class PlayerViolation(BaseModel):
    """Recent player violation"""
    timestamp: str
    message: str
    action: str
    confidence: float  # This gets mapped from ai_confidence in analytics.py
    reasoning: Optional[str] = None  # This gets mapped from ai_reasoning in analytics.py


class PlayerProfileResponse(BaseModel):
    """Player profile response"""
    uuid: str
    username: str
    stats: PlayerStats
    action_breakdown: Dict[str, int]
    recent_violations: List[PlayerViolation]


class ConfigData(BaseModel):
    """Customer configuration data"""
    server_rules: str
    automation_level: str
    confidence_threshold: float
    pre_filter_config: Dict[str, Any]
    escalation_enabled: bool
    custom_blocked_words: List[str]
    notification_settings: Dict[str, Any]


class ConfigResponse(BaseModel):
    """Configuration response"""
    customer_id: int
    tier: str
    config: ConfigData


class ConfigUpdateRequest(BaseModel):
    """Configuration update request"""
    server_rules: Optional[str] = Field(None, max_length=10000)
    automation_level: Optional[str] = None
    confidence_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    pre_filter_config: Optional[Dict[str, Any]] = None
    escalation_enabled: Optional[bool] = None
    custom_blocked_words: Optional[List[str]] = None

    @validator('automation_level')
    def validate_automation_level(cls, v):
        if v is not None:
            valid_levels = ['monitor_only', 'auto_warn', 'auto_mute', 'auto_kick', 'auto_ban']
            if v not in valid_levels:
                raise ValueError(f"automation_level must be one of: {', '.join(valid_levels)}")
        return v


class UsageData(BaseModel):
    """Usage statistics"""
    period: str
    tier: str
    total_requests: int
    limit: Optional[int]
    percentage_used: float
    claude_api_calls: int
    openai_api_calls: int
    total_cost_usd: float
    avg_response_time_ms: int
    history: List[Dict[str, Any]]


# ============================================================================
# ENDPOINT 1: GET OVERVIEW
# ============================================================================

@router.get("/overview", response_model=OverviewResponse)
async def get_overview(
    period: str = Query("24h", regex="^(24h|7d|30d|90d)$", description="Time period for statistics"),
    server_id: Optional[int] = Query(None, description="Filter by specific server (omit for all servers)"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> OverviewResponse:
    """
    Get dashboard overview statistics.

    Returns summary statistics for dashboard cards including:
    - Total messages processed
    - Messages filtered by pre-filter
    - Moderation actions taken
    - Unique active players
    - Pre-filter effectiveness rate
    - Average API response time
    - Action breakdown by type
    - Trend indicators vs previous period

    **Query Parameters:**
    - `period`: Time period (24h, 7d, 30d, 90d)
    - `server_id`: Optional - Filter by specific server, omit for aggregate across all user's servers

    **Returns:**
    - `OverviewResponse`: Dashboard overview statistics
    """
    try:
        from ..db.models import Server

        # If server_id is specified, verify user owns it
        if server_id:
            server = db.query(Server).filter(
                Server.id == server_id,
                Server.user_id == current_user.id
            ).first()

            if not server:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Server not found or you don't have access"
                )

            logger.info(f"Getting overview stats for user {current_user.id}, server {server_id}, period {period}")
            stats = get_overview_stats(db, period, server_id=server_id)
        else:
            # Aggregate across all user's servers
            logger.info(f"Getting overview stats for user {current_user.id} (all servers), period {period}")
            stats = get_overview_stats(db, period, user_id=current_user.id)

        return OverviewResponse(**stats)

    except Exception as e:
        import traceback
        logger.error(f"Error getting overview: {e}")
        logger.error(f"Full traceback:\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve overview statistics: {str(e)}"
        )


# ============================================================================
# ENDPOINT 2: GET RECENT LOGS
# ============================================================================

@router.get("/recent-logs", response_model=LogsResponse)
async def get_recent_logs(
    limit: int = Query(50, ge=1, le=100, description="Number of records to return"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    filter: str = Query("all", regex="^(all|warn|mute|kick|ban|none)$", description="Action filter"),
    player: Optional[str] = Query(None, description="Filter by player UUID"),
    start_date: Optional[datetime] = Query(None, description="Filter start date"),
    end_date: Optional[datetime] = Query(None, description="Filter end date"),
    server_id: Optional[int] = Query(None, description="Filter by specific server (omit for all servers)"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> LogsResponse:
    """
    Get recent moderation logs with pagination and filtering.

    **Query Parameters:**
    - `limit`: Number of records (1-100, default 50)
    - `offset`: Pagination offset (default 0)
    - `filter`: Action filter (all, warn, mute, kick, ban, none)
    - `player`: Filter by player UUID (optional)
    - `start_date`: Filter start date (optional)
    - `end_date`: Filter end date (optional)
    - `server_id`: Filter by specific server, omit for all user's servers (optional)

    **Returns:**
    - `LogsResponse`: Paginated list of moderation logs
    """
    try:
        from ..db.models import Server

        # Build query based on server_id or user_id
        if server_id:
            # Verify user owns the server
            server = db.query(Server).filter(
                Server.id == server_id,
                Server.user_id == current_user.id
            ).first()

            if not server:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Server not found or you don't have access"
                )

            logger.info(f"Getting logs for user {current_user.id}, server {server_id}")
            query = db.query(ModerationLog).filter(ModerationLog.server_fk_id == server_id)
        else:
            # Aggregate across all user's servers
            logger.info(f"Getting logs for user {current_user.id} (all servers)")
            user_server_ids = db.query(Server.id).filter(Server.user_id == current_user.id).subquery()
            query = db.query(ModerationLog).filter(ModerationLog.server_fk_id.in_(user_server_ids))

        # Apply filters
        if filter != "all":
            query = query.filter(ModerationLog.final_action == filter)

        if player:
            query = query.filter(ModerationLog.player_uuid == player)

        if start_date:
            query = query.filter(ModerationLog.created_at >= start_date)

        if end_date:
            query = query.filter(ModerationLog.created_at <= end_date)

        # Get total count
        total = query.count()

        # Apply pagination and ordering
        logs = query.order_by(ModerationLog.created_at.desc()).limit(limit).offset(offset).all()

        return LogsResponse(
            total=total,
            limit=limit,
            offset=offset,
            logs=[LogEntry.from_orm(log) for log in logs]
        )

    except Exception as e:
        logger.error(f"Error getting recent logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve logs: {str(e)}"
        )


# ============================================================================
# ENDPOINT 3: GET ANALYTICS
# ============================================================================

@router.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics(
    period: str = Query("7d", regex="^(24h|7d|30d|90d)$", description="Time period"),
    metrics: str = Query("actions,players,response_time", description="Comma-separated metrics"),
    granularity: str = Query("day", regex="^(hour|day|week)$", description="Time bucket size"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> AnalyticsResponse:
    """
    Get time-series analytics data for charts.

    Returns aggregated data over time for visualization:
    - Message volume trends
    - Violation patterns
    - Action frequency
    - Unique player activity
    - Response time performance

    **Query Parameters:**
    - `period`: Time period (24h, 7d, 30d, 90d)
    - `metrics`: Metrics to include (comma-separated)
    - `granularity`: Time bucket size (hour, day, week)

    **Returns:**
    - `AnalyticsResponse`: Time-series data and totals
    """
    try:
        customer_ids = get_user_customer_ids(current_user, db)
        if not customer_ids:
            # Return empty analytics if user has no API keys yet
            logger.info(f"User {current_user.id} has no API keys yet, returning empty analytics")
            return AnalyticsResponse(
                period=period,
                granularity=granularity,
                data=[],
                totals={
                    "messages": 0,
                    "violations": 0,
                    "actions": 0,
                    "unique_players": 0
                }
            )
        customer_id = customer_ids[0]
        logger.info(f"Getting analytics for customer {customer_id}, period {period}, granularity {granularity}")
        data = get_time_series_data(db, customer_id, period, granularity)
        return AnalyticsResponse(**data)

    except Exception as e:
        logger.error(f"Error getting analytics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve analytics: {str(e)}"
        )


# ============================================================================
# ENDPOINT 4: GET PLAYER PROFILE
# ============================================================================

@router.get("/player/{uuid}", response_model=PlayerProfileResponse)
async def get_player(
    uuid: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> PlayerProfileResponse:
    """
    Get individual player profile and history.

    Returns detailed statistics for a specific player:
    - Total messages sent
    - Violation count and rate
    - Actions received breakdown
    - First and last seen timestamps
    - Recent violation history

    **Path Parameters:**
    - `uuid`: Player UUID

    **Returns:**
    - `PlayerProfileResponse`: Player profile with stats and history
    """
    try:
        customer_ids = get_user_customer_ids(current_user, db)
        if not customer_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No API keys found. Please create an API key first."
            )
        customer_id = customer_ids[0]
        logger.info(f"Getting player profile for {uuid}, customer {customer_id}")
        profile = get_player_profile(db, customer_id, uuid)

        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Player {uuid} not found"
            )

        return PlayerProfileResponse(**profile)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting player profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve player profile: {str(e)}"
        )


# ============================================================================
# ENDPOINT 5: GET CONFIGURATION
# ============================================================================

@router.get("/config", response_model=ConfigResponse)
async def get_config(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> ConfigResponse:
    """
    Get current customer configuration.

    Returns the customer's moderation configuration including:
    - Server rules
    - Action thresholds
    - Feature toggles (pre-filter, RAG)
    - Custom instructions

    **Returns:**
    - `ConfigResponse`: Current configuration settings
    """
    try:
        customer_ids = get_user_customer_ids(current_user, db)
        if not customer_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No API keys found. Please create an API key first."
            )
        customer_id = customer_ids[0]
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Customer not found"
            )
        logger.info(f"Getting config for customer {customer_id}")

        # Get customer config from database
        config = db.query(CustomerConfig).filter(
            CustomerConfig.customer_id == customer_id
        ).first()

        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Configuration not found"
            )

        return ConfigResponse(
            customer_id=customer_id,
            tier=str(customer.tier),
            config=ConfigData(
                server_rules=config.server_rules,
                automation_level=str(config.automation_level),
                confidence_threshold=float(config.confidence_threshold),
                pre_filter_config=config.pre_filter_config or {},
                escalation_enabled=config.escalation_enabled,
                custom_blocked_words=config.custom_blocked_words or [],
                notification_settings=config.notification_settings or {}
            )
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting config: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve configuration: {str(e)}"
        )


# ============================================================================
# ENDPOINT 6: UPDATE CONFIGURATION
# ============================================================================

@router.put("/config", response_model=ConfigResponse)
async def update_config(
    config_update: ConfigUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> ConfigResponse:
    """
    Update customer configuration.

    Allows customers to modify their moderation settings:
    - Server rules and policies
    - Action threshold values
    - Custom moderation instructions

    **Request Body:**
    - `server_rules`: Server rules text (optional)
    - `action_thresholds`: Threshold values (optional)
    - `custom_instructions`: Custom AI instructions (optional)

    **Returns:**
    - `ConfigResponse`: Updated configuration
    """
    try:
        customer_ids = get_user_customer_ids(current_user, db)
        if not customer_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No API keys found. Please create an API key first."
            )
        customer_id = customer_ids[0]
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Customer not found"
            )
        logger.info(f"Updating config for customer {customer_id}")

        # Get existing config
        config = db.query(CustomerConfig).filter(
            CustomerConfig.customer_id == customer_id
        ).first()

        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Configuration not found"
            )

        # Update fields
        if config_update.server_rules is not None:
            config.server_rules = config_update.server_rules

        if config_update.automation_level is not None:
            from ..db.models import AutomationLevel
            config.automation_level = AutomationLevel(config_update.automation_level)

        if config_update.confidence_threshold is not None:
            config.confidence_threshold = config_update.confidence_threshold

        if config_update.pre_filter_config is not None:
            config.pre_filter_config = config_update.pre_filter_config

        if config_update.escalation_enabled is not None:
            config.escalation_enabled = config_update.escalation_enabled

        if config_update.custom_blocked_words is not None:
            config.custom_blocked_words = config_update.custom_blocked_words

        # Update timestamp
        config.updated_at = datetime.utcnow()

        # Commit changes
        db.commit()
        db.refresh(config)

        logger.info(f"Config updated successfully for customer {customer_id}")

        return ConfigResponse(
            customer_id=customer_id,
            tier=str(customer.tier),
            config=ConfigData(
                server_rules=config.server_rules,
                automation_level=str(config.automation_level),
                confidence_threshold=float(config.confidence_threshold),
                pre_filter_config=config.pre_filter_config or {},
                escalation_enabled=config.escalation_enabled,
                custom_blocked_words=config.custom_blocked_words or [],
                notification_settings=config.notification_settings or {}
            )
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating config: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update configuration: {str(e)}"
        )


# ============================================================================
# ENDPOINT 7: GET USAGE STATISTICS
# ============================================================================

@router.get("/usage", response_model=UsageData)
async def get_usage(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> UsageData:
    """
    Get usage statistics and billing information.

    Returns API usage data for the current billing period:
    - Total API calls
    - Tier limits and usage percentage
    - Claude API call count
    - OpenAI API call count
    - Estimated costs
    - Average response time
    - Historical usage (last 6 months)

    **Returns:**
    - `UsageData`: Usage statistics and billing info
    """
    try:
        customer_ids = get_user_customer_ids(current_user, db)
        if not customer_ids:
            # Return empty usage if user has no API keys yet
            logger.info(f"User {current_user.id} has no API keys yet, returning empty usage")
            return UsageData(
                period="current",
                tier="starter",
                total_requests=0,
                limit=5000,
                percentage_used=0.0,
                claude_api_calls=0,
                openai_api_calls=0,
                total_cost_usd=0.0,
                avg_response_time_ms=0,
                history=[]
            )
        customer_id = customer_ids[0]
        logger.info(f"Getting usage stats for customer {customer_id}")
        usage = get_usage_statistics(db, customer_id)
        return UsageData(**usage)

    except Exception as e:
        logger.error(f"Error getting usage: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve usage statistics: {str(e)}"
        )


# ============================================================================
# BONUS ENDPOINT: GET PERFORMANCE METRICS
# ============================================================================

@router.get("/performance")
async def get_performance(
    period: str = Query("24h", regex="^(24h|7d|30d|90d)$", description="Time period"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get API performance metrics.

    Returns detailed performance statistics:
    - Response time percentiles (p50, p95, p99)
    - Pre-filter effectiveness rate
    - Request volume

    **Query Parameters:**
    - `period`: Time period (24h, 7d, 30d, 90d)

    **Returns:**
    - Performance metrics dictionary
    """
    try:
        customer_ids = get_user_customer_ids(current_user, db)
        if not customer_ids:
            # Return empty performance metrics if user has no API keys yet
            logger.info(f"User {current_user.id} has no API keys yet, returning empty performance metrics")
            return {
                "period": period,
                "total_requests": 0,
                "avg_response_time_ms": 0,
                "p50_response_time_ms": 0,
                "p95_response_time_ms": 0,
                "p99_response_time_ms": 0,
                "pre_filter_rate": 0.0
            }
        customer_id = customer_ids[0]
        logger.info(f"Getting performance metrics for customer {customer_id}, period {period}")
        metrics = get_performance_metrics(db, customer_id, period)
        return metrics

    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve performance metrics: {str(e)}"
        )


# ============================================================================
# HEALTH CHECK ENDPOINT
# ============================================================================

@router.get("/health")
async def dashboard_health() -> Dict[str, str]:
    """
    Dashboard API health check.

    **Returns:**
    - Health status dictionary
    """
    return {
        "status": "healthy",
        "service": "dashboard",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.get("/debug-auth")
async def debug_auth(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Debug endpoint to see user and API key information"""
    customer_ids = get_user_customer_ids(current_user, db)
    return {
        "user_id": current_user.id,
        "email": current_user.email,
        "verified": current_user.verified,
        "customer_ids": customer_ids,
        "api_key_count": len(customer_ids)
    }
