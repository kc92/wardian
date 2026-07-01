"""
Usage Limit Management API Endpoints
Version: 1.0.0
Created: 2025-11-02

This module provides API endpoints for managing usage limits:
- Check if customer is over monthly message limit
- Get current usage statistics
- Track usage across subscription period
"""

from datetime import datetime
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func
import logging

from ..db.database import get_db
from ..db.models import (
    User, Subscription, SubscriptionTier, SubscriptionStatus,
    UserUsageTracking, ModerationLog, ApiKey
)
from .auth_utils import get_current_active_user

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/usage", tags=["Usage"])


# ============================================================================
# TIER LIMITS CONFIGURATION
# ============================================================================

TIER_LIMITS = {
    SubscriptionTier.starter: 5000,
    SubscriptionTier.growth: 30000,
    SubscriptionTier.pro: 100000,
}


# ============================================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================================

class UsageLimitResponse(BaseModel):
    """Response for usage limit check"""
    over_limit: bool
    messages_used: int
    messages_limit: int
    usage_percentage: float
    period_start: datetime
    period_end: datetime
    tier: str
    days_until_reset: int


class UsageDetailsResponse(BaseModel):
    """Detailed usage statistics"""
    messages_used: int
    messages_limit: int
    usage_percentage: float
    over_limit: bool
    tier: str

    # Period info
    period_start: datetime
    period_end: datetime
    days_until_reset: int
    days_in_period: int

    # Breakdown
    messages_today: int
    messages_this_week: int
    average_per_day: int

    # Status
    status: str  # "healthy", "warning", "critical", "over_limit"


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_user_subscription(user: User, db: Session) -> Subscription:
    """Get active subscription for user, raise 404 if none"""
    subscription = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.status == SubscriptionStatus.active
    ).first()

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found"
        )

    return subscription


def get_current_usage(subscription: Subscription, db: Session) -> UserUsageTracking:
    """Get or create current period usage tracking"""
    usage = db.query(UserUsageTracking).filter(
        UserUsageTracking.subscription_id == subscription.id,
        UserUsageTracking.period_start == subscription.current_period_start
    ).first()

    if not usage:
        # Create new usage tracking for current period
        usage = UserUsageTracking(
            user_id=subscription.user_id,
            subscription_id=subscription.id,
            period_start=subscription.current_period_start,
            period_end=subscription.current_period_end,
            messages_processed=0
        )
        db.add(usage)
        db.commit()
        db.refresh(usage)

    return usage


def check_limit_exceeded(subscription: Subscription, usage: UserUsageTracking) -> bool:
    """Check if usage has exceeded tier limit"""
    limit = TIER_LIMITS.get(subscription.tier, 5000)
    return usage.messages_processed >= limit


def get_usage_status(percentage: float) -> str:
    """Determine usage status based on percentage"""
    if percentage >= 100:
        return "over_limit"
    elif percentage >= 90:
        return "critical"
    elif percentage >= 80:
        return "warning"
    else:
        return "healthy"


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/check-limit", response_model=UsageLimitResponse)
async def check_usage_limit(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Check if user has exceeded monthly message limit.

    Returns current usage statistics and whether user is over limit.
    Used by frontend to show warnings and by backend to enforce limits.

    **Returns:**
    - over_limit: boolean indicating if limit is exceeded
    - messages_used: number of messages processed this period
    - messages_limit: tier-based message limit
    - usage_percentage: percentage of limit used
    - period_start/end: current billing period
    - tier: subscription tier name
    - days_until_reset: days until period resets

    **Raises:**
    - 404: No active subscription found
    """
    try:
        subscription = get_user_subscription(user, db)
        usage = get_current_usage(subscription, db)
        limit = TIER_LIMITS.get(subscription.tier, 5000)

        # Calculate usage percentage
        usage_percentage = (usage.messages_processed / limit * 100) if limit > 0 else 0

        # Calculate days until reset
        now = datetime.utcnow()
        days_until_reset = (subscription.current_period_end - now).days

        return UsageLimitResponse(
            over_limit=check_limit_exceeded(subscription, usage),
            messages_used=usage.messages_processed,
            messages_limit=limit,
            usage_percentage=round(usage_percentage, 2),
            period_start=subscription.current_period_start,
            period_end=subscription.current_period_end,
            tier=subscription.tier.value,
            days_until_reset=max(0, days_until_reset)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking usage limit: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check usage limit: {str(e)}"
        )


@router.get("/current-period", response_model=UsageDetailsResponse)
async def get_current_period_usage(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Get detailed usage statistics for current billing period.

    Includes daily/weekly breakdowns and usage trends.
    Used by frontend Usage dashboard page.

    **Returns:**
    - Detailed usage statistics
    - Daily and weekly breakdowns
    - Status indicators (healthy, warning, critical, over_limit)

    **Raises:**
    - 404: No active subscription found
    """
    try:
        subscription = get_user_subscription(user, db)
        usage = get_current_usage(subscription, db)
        limit = TIER_LIMITS.get(subscription.tier, 5000)

        # Calculate usage percentage
        usage_percentage = (usage.messages_processed / limit * 100) if limit > 0 else 0

        # Calculate days
        now = datetime.utcnow()
        days_until_reset = (subscription.current_period_end - now).days
        total_days = (subscription.current_period_end - subscription.current_period_start).days
        days_elapsed = total_days - days_until_reset

        # Get messages today (from moderation_logs)
        # Get user's API keys to find customer_ids
        api_keys = db.query(ApiKey).filter(
            ApiKey.user_id == user.id,
            ApiKey.is_active == True
        ).all()
        customer_ids = [key.customer_id for key in api_keys if key.customer_id]

        messages_today = 0
        messages_this_week = 0

        if customer_ids:
            today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            week_start = today_start.replace(day=today_start.day - 7) if today_start.day > 7 else subscription.current_period_start

            messages_today = db.query(func.count(ModerationLog.id)).filter(
                ModerationLog.customer_id.in_(customer_ids),
                ModerationLog.created_at >= today_start
            ).scalar() or 0

            messages_this_week = db.query(func.count(ModerationLog.id)).filter(
                ModerationLog.customer_id.in_(customer_ids),
                ModerationLog.created_at >= week_start
            ).scalar() or 0

        # Calculate average
        average_per_day = usage.messages_processed // days_elapsed if days_elapsed > 0 else 0

        return UsageDetailsResponse(
            messages_used=usage.messages_processed,
            messages_limit=limit,
            usage_percentage=round(usage_percentage, 2),
            over_limit=check_limit_exceeded(subscription, usage),
            tier=subscription.tier.value,
            period_start=subscription.current_period_start,
            period_end=subscription.current_period_end,
            days_until_reset=max(0, days_until_reset),
            days_in_period=total_days,
            messages_today=messages_today,
            messages_this_week=messages_this_week,
            average_per_day=average_per_day,
            status=get_usage_status(usage_percentage)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting usage details: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get usage details: {str(e)}"
        )


@router.post("/increment")
async def increment_usage(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Increment message count for current period.

    Called after processing a moderation request.
    Internal endpoint - not exposed to public API.

    **Returns:**
    - Success message
    - Updated usage count

    **Raises:**
    - 404: No active subscription found
    """
    try:
        subscription = get_user_subscription(user, db)
        usage = get_current_usage(subscription, db)

        # Increment counter
        usage.messages_processed += 1
        db.commit()

        logger.info(f"Incremented usage for user {user.id}: {usage.messages_processed} messages")

        return {
            "success": True,
            "messages_processed": usage.messages_processed,
            "message": "Usage incremented successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error incrementing usage: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to increment usage: {str(e)}"
        )
