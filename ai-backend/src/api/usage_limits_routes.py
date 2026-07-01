"""
Usage Limits & Cost Control API Endpoints
Version: 1.0.0
Created: 2025-11-07

Provides endpoints for querying usage limits, costs, and anomaly status.
"""

import logging
from datetime import datetime
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from ..db.database import get_db
from ..api.auth_utils import get_current_active_user
from ..db.models import User
from ..security.cost_control import check_usage_limits, get_cost_summary

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/usage", tags=["Usage & Costs"])


class UsageLimitsResponse(BaseModel):
    """Response model for usage limits."""
    customer_id: int
    tier: str
    monthly: Dict[str, Any]
    hourly: Dict[str, Any]
    at_risk: bool
    blocked: bool


class CostSummaryResponse(BaseModel):
    """Response model for cost summary."""
    customer_id: int
    period_days: int
    total_cost_usd: float
    total_messages: int
    avg_cost_per_message_usd: float
    today_cost_usd: float
    projected_monthly_cost_usd: float


@router.get("/limits", response_model=UsageLimitsResponse)
async def get_usage_limits(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Get current usage limits and status for the authenticated user.

    Returns:
        Usage limits with monthly and hourly quotas, remaining allowances,
        and risk indicators.
    """
    try:
        # Get customer_id from user's first API key
        from ..db.models import ApiKey
        api_key = db.query(ApiKey).filter(
            ApiKey.user_id == user.id,
            ApiKey.is_active == True
        ).first()

        if not api_key or not api_key.customer_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active customer account found"
            )

        usage_status = check_usage_limits(db, api_key.customer_id)

        return UsageLimitsResponse(**usage_status)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting usage limits: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get usage limits: {str(e)}"
        )


@router.get("/costs", response_model=CostSummaryResponse)
async def get_cost_summary_endpoint(
    days: int = 7,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Get cost summary for the authenticated user.

    Args:
        days: Number of days to analyze (default: 7)

    Returns:
        Cost summary with total spend, per-message cost, and projections.
    """
    try:
        # Get customer_id from user's first API key
        from ..db.models import ApiKey
        api_key = db.query(ApiKey).filter(
            ApiKey.user_id == user.id,
            ApiKey.is_active == True
        ).first()

        if not api_key or not api_key.customer_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active customer account found"
            )

        cost_summary = get_cost_summary(db, api_key.customer_id, days=days)

        return CostSummaryResponse(**cost_summary)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting cost summary: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get cost summary: {str(e)}"
        )


@router.get("/health")
async def usage_health(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Get overall usage health status.

    Returns warnings if approaching limits or experiencing cost anomalies.
    """
    try:
        # Get customer_id from user's first API key
        from ..db.models import ApiKey
        api_key = db.query(ApiKey).filter(
            ApiKey.user_id == user.id,
            ApiKey.is_active == True
        ).first()

        if not api_key or not api_key.customer_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active customer account found"
            )

        usage_status = check_usage_limits(db, api_key.customer_id)
        cost_summary = get_cost_summary(db, api_key.customer_id, days=1)

        # Determine health status
        warnings = []
        status_level = "healthy"

        # Monthly usage warnings
        if usage_status["blocked"]:
            status_level = "blocked"
            warnings.append({
                "type": "monthly_limit_exceeded",
                "severity": "critical",
                "message": f"Monthly limit exceeded: {usage_status['monthly']['current']}/{usage_status['monthly']['limit']}"
            })
        elif usage_status["at_risk"]:
            status_level = "at_risk"
            warnings.append({
                "type": "monthly_limit_warning",
                "severity": "warning",
                "message": f"Approaching monthly limit: {usage_status['monthly']['percentage']}% used"
            })

        # Hourly rate warnings
        if usage_status["hourly"]["percentage"] > 80:
            if status_level == "healthy":
                status_level = "at_risk"
            warnings.append({
                "type": "hourly_rate_warning",
                "severity": "warning",
                "message": f"High hourly rate: {usage_status['hourly']['current']}/{usage_status['hourly']['limit']}"
            })

        # Cost warnings (if unusually high)
        projected_monthly = cost_summary["projected_monthly_cost_usd"]
        if projected_monthly > 100:  # Arbitrary threshold
            warnings.append({
                "type": "cost_projection_high",
                "severity": "info",
                "message": f"Projected monthly cost: ${projected_monthly:.2f}"
            })

        return {
            "status": status_level,
            "timestamp": datetime.utcnow().isoformat(),
            "customer_id": api_key.customer_id,
            "tier": usage_status["tier"],
            "warnings": warnings,
            "usage": {
                "monthly_percentage": usage_status["monthly"]["percentage"],
                "hourly_percentage": usage_status["hourly"]["percentage"]
            },
            "costs": {
                "today_usd": cost_summary["today_cost_usd"],
                "projected_monthly_usd": projected_monthly
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting usage health: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get usage health: {str(e)}"
        )
