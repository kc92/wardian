"""
API Cost Control & Usage Limit Enforcement
Version: 1.0.0
Created: 2025-11-07

Prevents runaway API costs and enforces subscription limits.

Features:
- Real-time usage tracking per customer
- Monthly limit enforcement
- Cost anomaly detection
- Rate limiting per customer
- Usage alerts at thresholds
- Emergency circuit breaker

Critical Protection Layers:
1. Request-level validation (before processing)
2. Monthly usage limits (subscription tier)
3. Hourly rate limits (prevent abuse)
4. Cost anomaly detection (unusual spikes)
5. Emergency kill switch (manual override)
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..db.database import get_db
from ..db.models import Customer, UsageTracking, CustomerTier
from ..monitoring.metrics import track_request, track_usage_limit_rejection

logger = logging.getLogger(__name__)


class UsageLimitExceeded(HTTPException):
    """Exception raised when usage limits are exceeded."""

    def __init__(
        self,
        detail: str,
        current_usage: int,
        limit: int,
        reset_date: datetime
    ):
        self.current_usage = current_usage
        self.limit = limit
        self.reset_date = reset_date

        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
            headers={
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": str(max(0, limit - current_usage)),
                "X-RateLimit-Reset": reset_date.isoformat(),
                "Retry-After": str(int((reset_date - datetime.utcnow()).total_seconds()))
            }
        )


class CostAnomalyDetected(Exception):
    """Exception raised when cost anomaly is detected."""
    pass


# Subscription tier limits (messages per month)
TIER_LIMITS = {
    CustomerTier.starter: 10_000,
    CustomerTier.growth: 50_000,
    CustomerTier.business: 250_000,
    CustomerTier.enterprise: 1_000_000,
}

# Hourly rate limits (messages per hour) - prevent burst abuse
HOURLY_LIMITS = {
    CustomerTier.starter: 500,
    CustomerTier.growth: 2_000,
    CustomerTier.business: 10_000,
    CustomerTier.enterprise: 50_000,
}

# Cost anomaly thresholds (dollars per hour)
COST_ANOMALY_THRESHOLDS = {
    CustomerTier.starter: 5.0,  # $5/hour
    CustomerTier.growth: 25.0,  # $25/hour
    CustomerTier.business: 100.0,  # $100/hour
    CustomerTier.enterprise: 500.0,  # $500/hour
}

# Emergency kill switch (set to True to block ALL API requests)
EMERGENCY_KILL_SWITCH = False


class CostControlMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce usage limits and prevent runaway costs.

    Applied to moderation endpoints only (not health checks, metrics, etc.)
    """

    def __init__(self, app):
        super().__init__(app)
        self.exempt_paths = [
            "/health",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/v1/auth",
        ]

    async def dispatch(self, request: Request, call_next):
        """Process request with cost controls."""

        # Check emergency kill switch
        if EMERGENCY_KILL_SWITCH:
            logger.critical("EMERGENCY KILL SWITCH ACTIVATED - Blocking all API requests")
            return JSONResponse(
                status_code=503,
                content={
                    "error": "Service temporarily unavailable",
                    "message": "API usage temporarily disabled for maintenance",
                    "retry_after": 3600
                }
            )

        # Skip exempt paths
        if any(request.url.path.startswith(path) for path in self.exempt_paths):
            return await call_next(request)

        # Only apply to moderation endpoint
        if request.url.path != "/v1/moderate":
            return await call_next(request)

        # Get customer from request
        try:
            customer = await self._get_customer_from_request(request)

            if customer:
                # Check usage limits BEFORE processing request
                self._check_usage_limits(customer)

                # Check for cost anomalies
                self._check_cost_anomalies(customer)

        except UsageLimitExceeded as e:
            # Track rejection in metrics
            track_usage_limit_rejection(
                customer_id=customer.id if customer else None,
                tier=customer.tier.value if customer else "unknown",
                limit_type="monthly"
            )

            logger.warning(
                f"Usage limit exceeded for customer {customer.id if customer else 'unknown'}: "
                f"{e.current_usage}/{e.limit} messages"
            )

            return JSONResponse(
                status_code=e.status_code,
                content={
                    "error": "usage_limit_exceeded",
                    "message": e.detail,
                    "current_usage": e.current_usage,
                    "limit": e.limit,
                    "reset_date": e.reset_date.isoformat(),
                    "upgrade_url": "/subscription/upgrade"
                },
                headers=dict(e.headers)
            )

        except CostAnomalyDetected as e:
            logger.error(
                f"Cost anomaly detected for customer {customer.id if customer else 'unknown'}: {str(e)}"
            )

            # Send alert email (implement separately)
            # send_cost_alert_email(customer, str(e))

            return JSONResponse(
                status_code=429,
                content={
                    "error": "cost_anomaly_detected",
                    "message": "Unusual usage pattern detected. Please contact support.",
                    "support_email": "support@wardian.ai"
                }
            )

        except Exception as e:
            logger.error(f"Error in cost control middleware: {e}", exc_info=True)
            # Don't block requests on middleware errors
            pass

        # Process request
        response = await call_next(request)
        return response

    async def _get_customer_from_request(self, request: Request) -> Optional[Customer]:
        """Extract customer from API key in request."""
        # Get API key from header
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            return None

        # Get customer from database
        db = next(get_db())
        try:
            from ..db.crud import get_customer_by_api_key
            customer = get_customer_by_api_key(db, api_key)
            return customer
        finally:
            db.close()

    def _check_usage_limits(self, customer: Customer):
        """
        Check if customer has exceeded usage limits.

        Raises:
            UsageLimitExceeded: If limits are exceeded
        """
        db = next(get_db())
        try:
            # Get current month's usage
            current_month = datetime.utcnow().strftime("%Y-%m")

            usage = db.query(UsageTracking).filter(
                UsageTracking.customer_id == customer.id,
                UsageTracking.period == current_month
            ).first()

            current_usage = usage.messages_analyzed if usage else 0

            # Get limit for customer's tier
            monthly_limit = TIER_LIMITS.get(customer.tier, 10_000)

            # Check monthly limit
            if current_usage >= monthly_limit:
                # Calculate reset date (first day of next month)
                today = datetime.utcnow()
                if today.month == 12:
                    reset_date = datetime(today.year + 1, 1, 1)
                else:
                    reset_date = datetime(today.year, today.month + 1, 1)

                raise UsageLimitExceeded(
                    detail=f"Monthly usage limit exceeded. You've used {current_usage}/{monthly_limit} messages this month.",
                    current_usage=current_usage,
                    limit=monthly_limit,
                    reset_date=reset_date
                )

            # Check hourly rate limit (prevent burst abuse)
            hourly_limit = HOURLY_LIMITS.get(customer.tier, 500)
            one_hour_ago = datetime.utcnow() - timedelta(hours=1)

            from ..db.models import ModerationLog
            recent_count = db.query(func.count(ModerationLog.id)).filter(
                ModerationLog.customer_id == customer.id,
                ModerationLog.created_at >= one_hour_ago
            ).scalar() or 0

            if recent_count >= hourly_limit:
                raise UsageLimitExceeded(
                    detail=f"Hourly rate limit exceeded. You've made {recent_count} requests in the last hour. Limit: {hourly_limit}/hour.",
                    current_usage=recent_count,
                    limit=hourly_limit,
                    reset_date=datetime.utcnow() + timedelta(hours=1)
                )

            # Warn at thresholds (80%, 90%, 95%)
            usage_percent = (current_usage / monthly_limit) * 100

            if usage_percent >= 95 and usage_percent < 100:
                logger.warning(
                    f"Customer {customer.id} at 95% of monthly limit: {current_usage}/{monthly_limit}"
                )
                # TODO: Send email alert
            elif usage_percent >= 90 and usage_percent < 95:
                logger.warning(
                    f"Customer {customer.id} at 90% of monthly limit: {current_usage}/{monthly_limit}"
                )
            elif usage_percent >= 80 and usage_percent < 90:
                logger.info(
                    f"Customer {customer.id} at 80% of monthly limit: {current_usage}/{monthly_limit}"
                )

        finally:
            db.close()

    def _check_cost_anomalies(self, customer: Customer):
        """
        Detect unusual cost patterns that might indicate abuse or misconfiguration.

        Raises:
            CostAnomalyDetected: If anomaly is detected
        """
        db = next(get_db())
        try:
            # Check cost in last hour
            one_hour_ago = datetime.utcnow() - timedelta(hours=1)

            from ..db.models import ModerationLog

            hourly_cost = db.query(
                func.sum(ModerationLog.llm_cost_usd)
            ).filter(
                ModerationLog.customer_id == customer.id,
                ModerationLog.created_at >= one_hour_ago
            ).scalar() or 0.0

            # Get threshold for customer's tier
            threshold = COST_ANOMALY_THRESHOLDS.get(customer.tier, 5.0)

            if float(hourly_cost) > threshold:
                raise CostAnomalyDetected(
                    f"Hourly cost ${hourly_cost:.2f} exceeds threshold ${threshold:.2f}"
                )

            # Check for sudden spike (5x average)
            seven_days_ago = datetime.utcnow() - timedelta(days=7)

            weekly_avg_cost = db.query(
                func.avg(ModerationLog.llm_cost_usd)
            ).filter(
                ModerationLog.customer_id == customer.id,
                ModerationLog.created_at >= seven_days_ago
            ).scalar() or 0.0

            if weekly_avg_cost > 0 and hourly_cost > (weekly_avg_cost * 5):
                raise CostAnomalyDetected(
                    f"Hourly cost ${hourly_cost:.2f} is 5x higher than 7-day average ${weekly_avg_cost:.2f}"
                )

        finally:
            db.close()


def check_usage_limits(db: Session, customer_id: int) -> Dict[str, Any]:
    """
    Check usage limits for a customer and return status.

    Args:
        db: Database session
        customer_id: Customer ID

    Returns:
        dict: Usage status with current usage, limit, and percentage
    """
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        return {"error": "Customer not found"}

    # Get current month's usage
    current_month = datetime.utcnow().strftime("%Y-%m")

    usage = db.query(UsageTracking).filter(
        UsageTracking.customer_id == customer_id,
        UsageTracking.period == current_month
    ).first()

    current_usage = usage.messages_analyzed if usage else 0
    monthly_limit = TIER_LIMITS.get(customer.tier, 10_000)
    hourly_limit = HOURLY_LIMITS.get(customer.tier, 500)

    # Get hourly usage
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    from ..db.models import ModerationLog

    hourly_usage = db.query(func.count(ModerationLog.id)).filter(
        ModerationLog.customer_id == customer_id,
        ModerationLog.created_at >= one_hour_ago
    ).scalar() or 0

    # Calculate reset dates
    today = datetime.utcnow()
    if today.month == 12:
        monthly_reset = datetime(today.year + 1, 1, 1)
    else:
        monthly_reset = datetime(today.year, today.month + 1, 1)

    hourly_reset = datetime.utcnow() + timedelta(hours=1)

    return {
        "customer_id": customer_id,
        "tier": customer.tier.value,
        "monthly": {
            "current": current_usage,
            "limit": monthly_limit,
            "remaining": max(0, monthly_limit - current_usage),
            "percentage": round((current_usage / monthly_limit) * 100, 2),
            "reset_date": monthly_reset.isoformat()
        },
        "hourly": {
            "current": hourly_usage,
            "limit": hourly_limit,
            "remaining": max(0, hourly_limit - hourly_usage),
            "percentage": round((hourly_usage / hourly_limit) * 100, 2),
            "reset_date": hourly_reset.isoformat()
        },
        "at_risk": current_usage >= (monthly_limit * 0.9),  # 90% threshold
        "blocked": current_usage >= monthly_limit
    }


def get_cost_summary(db: Session, customer_id: int, days: int = 7) -> Dict[str, Any]:
    """
    Get cost summary for a customer.

    Args:
        db: Database session
        customer_id: Customer ID
        days: Number of days to analyze

    Returns:
        dict: Cost summary with daily breakdown
    """
    from ..db.models import ModerationLog

    start_date = datetime.utcnow() - timedelta(days=days)

    # Total cost
    total_cost = db.query(
        func.sum(ModerationLog.llm_cost_usd)
    ).filter(
        ModerationLog.customer_id == customer_id,
        ModerationLog.created_at >= start_date
    ).scalar() or 0.0

    # Total messages
    total_messages = db.query(
        func.count(ModerationLog.id)
    ).filter(
        ModerationLog.customer_id == customer_id,
        ModerationLog.created_at >= start_date
    ).scalar() or 0

    # Average cost per message
    avg_cost = (total_cost / total_messages) if total_messages > 0 else 0.0

    # Cost today
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    today_cost = db.query(
        func.sum(ModerationLog.llm_cost_usd)
    ).filter(
        ModerationLog.customer_id == customer_id,
        ModerationLog.created_at >= today_start
    ).scalar() or 0.0

    return {
        "customer_id": customer_id,
        "period_days": days,
        "total_cost_usd": round(float(total_cost), 4),
        "total_messages": total_messages,
        "avg_cost_per_message_usd": round(float(avg_cost), 6),
        "today_cost_usd": round(float(today_cost), 4),
        "projected_monthly_cost_usd": round(float(today_cost) * 30, 2)
    }
