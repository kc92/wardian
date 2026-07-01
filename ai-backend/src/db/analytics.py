"""
Dashboard Analytics Module
Version: 1.0.0
Created: 2025-10-25

This module provides analytics functions for the dashboard API endpoints.
Functions execute optimized SQL queries and return formatted data for charts,
tables, and summary statistics.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from decimal import Decimal
from sqlalchemy import func, desc, and_, text
from sqlalchemy.orm import Session
import json
import logging

from .models import (
    ModerationLog,
    PlayerHistory,
    UsageTracking,
    CustomerConfig,
    Customer,
    ModerationAction,
    Server
)

logger = logging.getLogger(__name__)


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def parse_period_to_interval(period: str) -> timedelta:
    """
    Convert period string to timedelta.

    Args:
        period: Period string ('24h', '7d', '30d', '90d')

    Returns:
        timedelta object
    """
    period_map = {
        "24h": timedelta(hours=24),
        "7d": timedelta(days=7),
        "30d": timedelta(days=30),
        "90d": timedelta(days=90)
    }
    return period_map.get(period, timedelta(hours=24))


def format_trend(current: int, previous: int) -> str:
    """
    Calculate and format trend percentage.

    Args:
        current: Current period value
        previous: Previous period value

    Returns:
        Formatted string like '+12%' or '-8%'
    """
    if previous == 0:
        return "+0%"

    change_pct = ((current - previous) / previous) * 100
    sign = "+" if change_pct >= 0 else ""
    return f"{sign}{change_pct:.0f}%"


# ============================================================================
# OVERVIEW STATISTICS
# ============================================================================

def get_overview_stats(
    db: Session,
    period: str,
    customer_id: Optional[int] = None,
    server_id: Optional[int] = None,
    user_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Get dashboard overview statistics.

    Supports filtering by server_id (specific server), user_id (all user's servers),
    or customer_id (legacy, for backward compatibility).

    Args:
        db: Database session
        period: Time period ('24h', '7d', '30d', '90d')
        customer_id: Customer ID (legacy, optional)
        server_id: Specific server ID (optional)
        user_id: User ID to aggregate all servers (optional)

    Returns:
        Dictionary with summary statistics and trends
    """
    try:
        interval = parse_period_to_interval(period)
        start_time = datetime.utcnow() - interval
        prev_start = start_time - interval

        # Build base query filters
        def build_filters(query, time_filter):
            """Helper to apply consistent filters across queries"""
            query = query.filter(time_filter)

            if server_id:
                # Filter by specific server
                query = query.filter(ModerationLog.server_fk_id == server_id)
            elif user_id:
                # Filter by all user's servers
                user_server_ids = db.query(Server.id).filter(Server.user_id == user_id).subquery()
                query = query.filter(ModerationLog.server_fk_id.in_(user_server_ids))
            elif customer_id:
                # Legacy: filter by customer_id
                query = query.filter(ModerationLog.customer_id == customer_id)

            return query

        # Current period stats
        current_query = db.query(
            func.count(ModerationLog.id).label('total_messages'),
            func.count(ModerationLog.id).filter(ModerationLog.filtered_pre_llm == True).label('filtered_messages'),
            func.count(ModerationLog.id).filter(ModerationLog.final_action != 'none').label('actions_taken'),
            func.count(func.distinct(ModerationLog.player_uuid)).label('unique_players'),
            func.avg(ModerationLog.processing_time_ms).label('avg_response_time')
        )
        current_stats = build_filters(current_query, ModerationLog.created_at >= start_time).first()

        # Action breakdown
        actions_query = db.query(
            ModerationLog.final_action,
            func.count(ModerationLog.id).label('count')
        ).filter(
            and_(
                ModerationLog.created_at >= start_time,
                ModerationLog.final_action != 'none'
            )
        )

        if server_id:
            actions_query = actions_query.filter(ModerationLog.server_fk_id == server_id)
        elif user_id:
            user_server_ids = db.query(Server.id).filter(Server.user_id == user_id).subquery()
            actions_query = actions_query.filter(ModerationLog.server_fk_id.in_(user_server_ids))
        elif customer_id:
            actions_query = actions_query.filter(ModerationLog.customer_id == customer_id)

        actions = actions_query.group_by(ModerationLog.final_action).all()
        action_breakdown = {str(action): count for action, count in actions}

        # Previous period for trends
        prev_query = db.query(
            func.count(ModerationLog.id).label('total_messages'),
            func.count(ModerationLog.id).filter(ModerationLog.final_action != 'none').label('actions_taken')
        ).filter(
            and_(
                ModerationLog.created_at >= prev_start,
                ModerationLog.created_at < start_time
            )
        )

        if server_id:
            prev_query = prev_query.filter(ModerationLog.server_fk_id == server_id)
        elif user_id:
            user_server_ids = db.query(Server.id).filter(Server.user_id == user_id).subquery()
            prev_query = prev_query.filter(ModerationLog.server_fk_id.in_(user_server_ids))
        elif customer_id:
            prev_query = prev_query.filter(ModerationLog.customer_id == customer_id)

        prev_stats = prev_query.first()

        # Calculate pre-filter rate
        pre_filter_rate = 0.0
        if current_stats.total_messages and current_stats.total_messages > 0:
            pre_filter_rate = round(
                (current_stats.filtered_messages / current_stats.total_messages), 3
            )

        return {
            "period": period,
            "stats": {
                "total_messages": current_stats.total_messages or 0,
                "filtered_messages": current_stats.filtered_messages or 0,
                "actions_taken": current_stats.actions_taken or 0,
                "unique_players": current_stats.unique_players or 0,
                "pre_filter_rate": pre_filter_rate,
                "avg_response_time_ms": int(current_stats.avg_response_time) if current_stats.avg_response_time else 0
            },
            "action_breakdown": action_breakdown,
            "trend": {
                "messages": format_trend(
                    current_stats.total_messages or 0,
                    prev_stats.total_messages or 0
                ),
                "violations": format_trend(
                    current_stats.actions_taken or 0,
                    prev_stats.actions_taken or 0
                )
            }
        }

    except Exception as e:
        logger.error(f"Error getting overview stats: {e}")
        raise


# ============================================================================
# TIME-SERIES DATA
# ============================================================================

def get_time_series_data(
    db: Session,
    customer_id: int,
    period: str,
    granularity: str
) -> Dict[str, Any]:
    """
    Get time-series data for charts.

    Args:
        db: Database session
        customer_id: Customer ID
        period: Time period ('24h', '7d', '30d', '90d')
        granularity: Data granularity ('hour', 'day', 'week')

    Returns:
        Dictionary with time-series data and totals
    """
    try:
        interval = parse_period_to_interval(period)
        start_time = datetime.utcnow() - interval

        # Build query with date_trunc
        trunc_func = func.date_trunc(granularity, ModerationLog.created_at)

        data = db.query(
            trunc_func.label('date'),
            func.count(ModerationLog.id).label('messages'),
            func.count(ModerationLog.id).filter(
                (ModerationLog.filtered_pre_llm == True) | (ModerationLog.final_action != 'none')
            ).label('violations'),
            func.count(ModerationLog.id).filter(ModerationLog.final_action != 'none').label('actions'),
            func.count(func.distinct(ModerationLog.player_uuid)).label('unique_players'),
            func.avg(ModerationLog.processing_time_ms).label('avg_response_time_ms')
        ).filter(
            and_(
                ModerationLog.customer_id == customer_id,
                ModerationLog.created_at >= start_time
            )
        ).group_by(trunc_func).order_by(trunc_func).all()

        # Format data
        date_format = "%Y-%m-%d" if granularity == "day" else "%Y-%m-%d %H:00"
        formatted_data = [
            {
                "date": row.date.strftime(date_format),
                "messages": row.messages,
                "violations": row.violations,
                "actions": row.actions,
                "unique_players": row.unique_players,
                "avg_response_time_ms": int(row.avg_response_time_ms) if row.avg_response_time_ms else 0
            }
            for row in data
        ]

        # Calculate totals
        totals = {
            "messages": sum(d["messages"] for d in formatted_data),
            "violations": sum(d["violations"] for d in formatted_data),
            "actions": sum(d["actions"] for d in formatted_data)
        }

        return {
            "period": period,
            "granularity": granularity,
            "data": formatted_data,
            "totals": totals
        }

    except Exception as e:
        logger.error(f"Error getting time-series data: {e}")
        raise


# ============================================================================
# PLAYER PROFILE
# ============================================================================

def get_player_profile(
    db: Session,
    customer_id: int,
    player_uuid: str
) -> Optional[Dict[str, Any]]:
    """
    Get individual player profile and history.

    Args:
        db: Database session
        customer_id: Customer ID
        player_uuid: Player UUID

    Returns:
        Dictionary with player stats and history, or None if not found
    """
    try:
        # Get player stats
        stats = db.query(
            func.count(ModerationLog.id).label('total_messages'),
            func.count(ModerationLog.id).filter(
                (ModerationLog.filtered_pre_llm == True) | (ModerationLog.final_action != 'none')
            ).label('violations'),
            func.count(ModerationLog.id).filter(ModerationLog.final_action != 'none').label('actions_received'),
            func.min(ModerationLog.created_at).label('first_seen'),
            func.max(ModerationLog.created_at).label('last_seen')
        ).filter(
            and_(
                ModerationLog.customer_id == customer_id,
                ModerationLog.player_uuid == player_uuid
            )
        ).first()

        if not stats or stats.total_messages == 0:
            return None

        # Get username from most recent log
        recent_log = db.query(ModerationLog).filter(
            and_(
                ModerationLog.customer_id == customer_id,
                ModerationLog.player_uuid == player_uuid
            )
        ).order_by(desc(ModerationLog.created_at)).first()

        username = recent_log.player_name if recent_log else "Unknown"

        # Get action breakdown
        actions = db.query(
            ModerationLog.final_action,
            func.count(ModerationLog.id).label('count')
        ).filter(
            and_(
                ModerationLog.customer_id == customer_id,
                ModerationLog.player_uuid == player_uuid,
                ModerationLog.final_action != 'none'
            )
        ).group_by(ModerationLog.final_action).all()

        action_breakdown = {str(action): count for action, count in actions}

        # Get recent violations (last 10)
        recent_violations = db.query(ModerationLog).filter(
            and_(
                ModerationLog.customer_id == customer_id,
                ModerationLog.player_uuid == player_uuid,
                ModerationLog.final_action != 'none'
            )
        ).order_by(desc(ModerationLog.created_at)).limit(10).all()

        # Calculate violation rate
        violation_rate = stats.violations / stats.total_messages if stats.total_messages > 0 else 0

        return {
            "uuid": player_uuid,
            "username": username,
            "stats": {
                "total_messages": stats.total_messages,
                "violations": stats.violations,
                "actions_received": stats.actions_received,
                "first_seen": stats.first_seen.isoformat() + "Z" if stats.first_seen else None,
                "last_seen": stats.last_seen.isoformat() + "Z" if stats.last_seen else None,
                "violation_rate": round(violation_rate, 3)
            },
            "action_breakdown": action_breakdown,
            "recent_violations": [
                {
                    "timestamp": v.created_at.isoformat() + "Z",
                    "message": v.message,
                    "action": str(v.final_action),
                    "confidence": float(v.ai_confidence) if v.ai_confidence else 0.0,
                    "reasoning": v.ai_reasoning
                }
                for v in recent_violations
            ]
        }

    except Exception as e:
        logger.error(f"Error getting player profile: {e}")
        raise


# ============================================================================
# TOP VIOLATORS
# ============================================================================

def get_top_violators(
    db: Session,
    customer_id: int,
    period: str,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """
    Get players with most violations.

    Args:
        db: Database session
        customer_id: Customer ID
        period: Time period ('24h', '7d', '30d', '90d')
        limit: Number of results to return

    Returns:
        List of dictionaries with violator stats
    """
    try:
        interval = parse_period_to_interval(period)
        start_time = datetime.utcnow() - interval

        violators = db.query(
            ModerationLog.player_uuid,
            ModerationLog.player_name,
            func.count(ModerationLog.id).label('total_messages'),
            func.count(ModerationLog.id).filter(
                (ModerationLog.filtered_pre_llm == True) | (ModerationLog.final_action != 'none')
            ).label('violations'),
            func.count(ModerationLog.id).filter(ModerationLog.final_action != 'none').label('actions_received'),
            func.max(ModerationLog.created_at).label('last_violation')
        ).filter(
            and_(
                ModerationLog.customer_id == customer_id,
                ModerationLog.created_at >= start_time
            )
        ).group_by(
            ModerationLog.player_uuid,
            ModerationLog.player_name
        ).having(
            func.count(ModerationLog.id).filter(
                (ModerationLog.filtered_pre_llm == True) | (ModerationLog.final_action != 'none')
            ) > 0
        ).order_by(
            desc('violations')
        ).limit(limit).all()

        return [
            {
                "uuid": v.player_uuid,
                "username": v.player_name,
                "total_messages": v.total_messages,
                "violations": v.violations,
                "actions_received": v.actions_received,
                "violation_rate_pct": round((v.violations / v.total_messages * 100) if v.total_messages > 0 else 0, 2),
                "last_violation": v.last_violation.isoformat() + "Z"
            }
            for v in violators
        ]

    except Exception as e:
        logger.error(f"Error getting top violators: {e}")
        raise


# ============================================================================
# ACTION DISTRIBUTION
# ============================================================================

def get_action_distribution(
    db: Session,
    customer_id: int,
    period: str
) -> List[Dict[str, Any]]:
    """
    Get distribution of moderation actions.

    Args:
        db: Database session
        customer_id: Customer ID
        period: Time period ('24h', '7d', '30d', '90d')

    Returns:
        List of dictionaries with action counts and percentages
    """
    try:
        interval = parse_period_to_interval(period)
        start_time = datetime.utcnow() - interval

        # Get total count
        total = db.query(func.count(ModerationLog.id)).filter(
            and_(
                ModerationLog.customer_id == customer_id,
                ModerationLog.created_at >= start_time,
                ModerationLog.final_action != 'none'
            )
        ).scalar()

        if not total or total == 0:
            return []

        # Get action breakdown
        actions = db.query(
            ModerationLog.final_action,
            func.count(ModerationLog.id).label('count')
        ).filter(
            and_(
                ModerationLog.customer_id == customer_id,
                ModerationLog.created_at >= start_time,
                ModerationLog.final_action != 'none'
            )
        ).group_by(ModerationLog.final_action).order_by(desc('count')).all()

        return [
            {
                "action": str(action),
                "count": count,
                "percentage": round((count / total * 100), 2)
            }
            for action, count in actions
        ]

    except Exception as e:
        logger.error(f"Error getting action distribution: {e}")
        raise


# ============================================================================
# USAGE STATISTICS
# ============================================================================

def get_usage_statistics(
    db: Session,
    customer_id: int,
    period: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get usage statistics for a period.

    Args:
        db: Database session
        customer_id: Customer ID
        period: Period string (YYYY-MM format), defaults to current month

    Returns:
        Dictionary with usage statistics
    """
    try:
        if period is None:
            period = datetime.utcnow().strftime("%Y-%m")

        # Get customer tier
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise ValueError(f"Customer {customer_id} not found")

        # Get usage data
        usage = db.query(UsageTracking).filter(
            and_(
                UsageTracking.customer_id == customer_id,
                UsageTracking.period == period
            )
        ).first()

        # Tier limits
        tier_limits = {
            "starter": 100000,
            "growth": 500000,
            "enterprise": float('inf')
        }

        limit = tier_limits.get(str(customer.tier), 100000)
        api_calls = usage.messages_analyzed if usage else 0

        # Calculate estimated cost (example: $0.001 per request)
        estimated_cost = round(api_calls * 0.001, 2)

        # Get usage history (last 6 months)
        history = db.query(UsageTracking).filter(
            UsageTracking.customer_id == customer_id
        ).order_by(desc(UsageTracking.period)).limit(6).all()

        return {
            "period": period,
            "tier": str(customer.tier),
            "total_requests": api_calls,
            "limit": limit if limit != float('inf') else None,
            "percentage_used": round((api_calls / limit * 100), 2) if limit != float('inf') else 0,
            "claude_api_calls": usage.llm_calls if usage else 0,  # LLM calls maps to claude_api_calls for backwards compatibility
            "openai_api_calls": 0,  # Not tracked separately in current schema
            "total_cost_usd": float(usage.total_cost_usd) if usage and usage.total_cost_usd else estimated_cost,
            "avg_response_time_ms": 0,  # Not available in usage_tracking, would need to query moderation_logs
            "history": [
                {
                    "period": h.period,
                    "total_requests": h.messages_analyzed,
                    "cost_usd": float(h.total_cost_usd) if h.total_cost_usd else 0
                }
                for h in history
            ]
        }

    except Exception as e:
        logger.error(f"Error getting usage statistics: {e}")
        raise


# ============================================================================
# PERFORMANCE METRICS
# ============================================================================

def get_performance_metrics(
    db: Session,
    customer_id: int,
    period: str
) -> Dict[str, Any]:
    """
    Get API performance metrics.

    Args:
        db: Database session
        customer_id: Customer ID
        period: Time period ('24h', '7d', '30d', '90d')

    Returns:
        Dictionary with performance statistics
    """
    try:
        interval = parse_period_to_interval(period)
        start_time = datetime.utcnow() - interval

        # Get response time percentiles using raw SQL for better performance
        query = text("""
            SELECT
                COUNT(*) as total_requests,
                ROUND(AVG(processing_time_ms)::NUMERIC, 0) as avg_response_time,
                ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY processing_time_ms)::NUMERIC, 0) as p50,
                ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY processing_time_ms)::NUMERIC, 0) as p95,
                ROUND(PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY processing_time_ms)::NUMERIC, 0) as p99,
                MIN(processing_time_ms) as min_time,
                MAX(processing_time_ms) as max_time,
                COUNT(*) FILTER (WHERE filtered_pre_llm = true) as pre_filtered_count,
                COUNT(*) FILTER (WHERE filtered_pre_llm = false) as llm_sent_count
            FROM moderation_logs
            WHERE customer_id = :customer_id
              AND created_at >= :start_time
        """)

        result = db.execute(
            query,
            {"customer_id": customer_id, "start_time": start_time}
        ).first()

        total = result.total_requests if result else 0
        pre_filter_rate = 0
        if total > 0 and result:
            pre_filter_rate = round((result.pre_filtered_count / total * 100), 2)

        return {
            "period": period,
            "total_requests": total,
            "avg_response_time": int(result.avg_response_time) if result and result.avg_response_time else 0,
            "p50_response_time": int(result.p50) if result and result.p50 else 0,
            "p95_response_time": int(result.p95) if result and result.p95 else 0,
            "p99_response_time": int(result.p99) if result and result.p99 else 0,
            "min_response_time": result.min_time if result else 0,
            "max_response_time": result.max_time if result else 0,
            "pre_filtered_count": result.pre_filtered_count if result else 0,
            "llm_sent_count": result.llm_sent_count if result else 0,
            "pre_filter_rate": pre_filter_rate
        }

    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        raise
