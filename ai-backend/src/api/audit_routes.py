"""
Audit Log API Endpoints
Version: 1.0.0
Created: 2025-11-24

Provides API endpoints for querying and exporting audit logs:
- GET /api/audit/logs - Paginated audit logs with filters
- GET /api/audit/logs/{log_id} - Single log detail
- GET /api/audit/export - Export as CSV
- GET /api/audit/summary - Stats (actions by type, by actor)

Authentication: JWT (Dashboard users only)
"""

from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
import csv
import io
import logging

from ..db.database import get_db
from ..db.models import AuditLog, User, Server, ApiKey
from .auth_utils import get_current_active_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/audit", tags=["Audit"])


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class AuditLogResponse(BaseModel):
    """Single audit log entry response."""
    id: int
    timestamp: datetime
    actor_email: Optional[str]
    actor_type: str
    target_type: Optional[str]
    target_id: Optional[str]
    target_name: Optional[str]
    action: str
    category: str
    description: Optional[str]
    server_id: Optional[int]
    customer_id: Optional[str]
    ip_address: Optional[str]
    success: bool
    error_message: Optional[str]
    old_value: Optional[Dict[str, Any]]
    new_value: Optional[Dict[str, Any]]
    metadata: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True


class AuditLogListResponse(BaseModel):
    """Paginated list of audit logs."""
    success: bool
    logs: List[AuditLogResponse]
    pagination: Dict[str, Any]
    filters: Dict[str, Any]


class AuditSummaryResponse(BaseModel):
    """Audit log summary statistics."""
    success: bool
    period_start: datetime
    period_end: datetime
    total_events: int
    events_by_category: Dict[str, int]
    events_by_action: Dict[str, int]
    events_by_actor: List[Dict[str, Any]]
    recent_critical_events: List[Dict[str, Any]]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_user_customer_ids(user: User, db: Session) -> List[str]:
    """Get all customer IDs associated with a user."""
    api_keys = db.query(ApiKey).filter(
        ApiKey.user_id == user.id,
        ApiKey.is_active == True
    ).all()

    customer_ids = [str(key.customer_id) for key in api_keys if key.customer_id]
    # Also include user ID as a possible customer_id reference
    customer_ids.append(str(user.id))

    return customer_ids


def audit_log_to_dict(log: AuditLog) -> Dict[str, Any]:
    """Convert AuditLog to dictionary."""
    return {
        "id": log.id,
        "timestamp": log.timestamp.isoformat() if log.timestamp else None,
        "actor_email": log.actor_email,
        "actor_type": log.actor_type,
        "target_type": log.target_type,
        "target_id": log.target_id,
        "target_name": log.target_name,
        "action": log.action,
        "category": log.category,
        "description": log.description,
        "server_id": log.server_id,
        "customer_id": log.customer_id,
        "ip_address": log.ip_address,
        "success": log.success,
        "error_message": log.error_message,
        "old_value": log.old_value,
        "new_value": log.new_value,
        "metadata": log.metadata_json
    }


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/logs", response_model=AuditLogListResponse)
async def get_audit_logs(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=100, description="Items per page"),
    category: Optional[str] = Query(None, description="Filter by category (moderation, authentication, config)"),
    action: Optional[str] = Query(None, description="Filter by action type"),
    actor_email: Optional[str] = Query(None, description="Filter by actor email"),
    target_type: Optional[str] = Query(None, description="Filter by target type"),
    target_id: Optional[str] = Query(None, description="Filter by target ID"),
    success: Optional[bool] = Query(None, description="Filter by success status"),
    server_id: Optional[int] = Query(None, description="Filter by server ID"),
    start_date: Optional[datetime] = Query(None, description="Filter from date"),
    end_date: Optional[datetime] = Query(None, description="Filter to date"),
    search: Optional[str] = Query(None, description="Search in description/target_name")
):
    """
    Get paginated list of audit logs with filters.

    Returns audit logs for the authenticated user's servers and actions.
    Supports filtering by category, action type, date range, and more.
    """
    try:
        # Get user's customer IDs for filtering
        customer_ids = get_user_customer_ids(user, db)

        # Build base query
        query = db.query(AuditLog).filter(
            AuditLog.customer_id.in_(customer_ids) |
            (AuditLog.actor_id == user.id)
        )

        # Apply filters
        if category:
            query = query.filter(AuditLog.category == category)

        if action:
            query = query.filter(AuditLog.action == action)

        if actor_email:
            query = query.filter(AuditLog.actor_email.ilike(f"%{actor_email}%"))

        if target_type:
            query = query.filter(AuditLog.target_type == target_type)

        if target_id:
            query = query.filter(AuditLog.target_id == target_id)

        if success is not None:
            query = query.filter(AuditLog.success == success)

        if server_id:
            query = query.filter(AuditLog.server_id == server_id)

        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)

        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)

        if search:
            query = query.filter(
                (AuditLog.description.ilike(f"%{search}%")) |
                (AuditLog.target_name.ilike(f"%{search}%"))
            )

        # Get total count
        total_count = query.count()

        # Apply pagination and ordering
        offset = (page - 1) * per_page
        logs = query.order_by(desc(AuditLog.timestamp)).offset(offset).limit(per_page).all()

        # Convert to response format
        logs_list = [audit_log_to_dict(log) for log in logs]

        return AuditLogListResponse(
            success=True,
            logs=logs_list,
            pagination={
                "page": page,
                "per_page": per_page,
                "total": total_count,
                "pages": (total_count + per_page - 1) // per_page
            },
            filters={
                "category": category,
                "action": action,
                "actor_email": actor_email,
                "target_type": target_type,
                "success": success,
                "server_id": server_id,
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None,
                "search": search
            }
        )

    except Exception as e:
        logger.error(f"Error fetching audit logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch audit logs: {str(e)}"
        )


@router.get("/logs/{log_id}")
async def get_audit_log_detail(
    log_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Get detailed information about a specific audit log entry.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        log = db.query(AuditLog).filter(
            AuditLog.id == log_id,
            (AuditLog.customer_id.in_(customer_ids) | (AuditLog.actor_id == user.id))
        ).first()

        if not log:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audit log not found"
            )

        return {
            "success": True,
            "log": audit_log_to_dict(log)
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching audit log detail: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch audit log: {str(e)}"
        )


@router.get("/summary")
async def get_audit_summary(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
    days: int = Query(7, ge=1, le=90, description="Number of days to summarize")
):
    """
    Get audit log summary statistics.

    Returns aggregated statistics including:
    - Total events
    - Events by category
    - Events by action type
    - Top actors
    - Recent critical events
    """
    try:
        customer_ids = get_user_customer_ids(user, db)
        start_date = datetime.utcnow() - timedelta(days=days)

        # Base query
        base_query = db.query(AuditLog).filter(
            AuditLog.timestamp >= start_date,
            (AuditLog.customer_id.in_(customer_ids) | (AuditLog.actor_id == user.id))
        )

        # Total events
        total_events = base_query.count()

        # Events by category
        category_counts = db.query(
            AuditLog.category,
            func.count(AuditLog.id)
        ).filter(
            AuditLog.timestamp >= start_date,
            (AuditLog.customer_id.in_(customer_ids) | (AuditLog.actor_id == user.id))
        ).group_by(AuditLog.category).all()

        events_by_category = {cat: count for cat, count in category_counts if cat}

        # Events by action
        action_counts = db.query(
            AuditLog.action,
            func.count(AuditLog.id)
        ).filter(
            AuditLog.timestamp >= start_date,
            (AuditLog.customer_id.in_(customer_ids) | (AuditLog.actor_id == user.id))
        ).group_by(AuditLog.action).order_by(desc(func.count(AuditLog.id))).limit(10).all()

        events_by_action = {action: count for action, count in action_counts if action}

        # Top actors
        actor_counts = db.query(
            AuditLog.actor_email,
            func.count(AuditLog.id)
        ).filter(
            AuditLog.timestamp >= start_date,
            (AuditLog.customer_id.in_(customer_ids) | (AuditLog.actor_id == user.id)),
            AuditLog.actor_email != None
        ).group_by(AuditLog.actor_email).order_by(desc(func.count(AuditLog.id))).limit(5).all()

        events_by_actor = [
            {"actor_email": email, "event_count": count}
            for email, count in actor_counts if email
        ]

        # Recent critical events (failures or security-related)
        critical_events = base_query.filter(
            (AuditLog.success == False) |
            (AuditLog.category == "security") |
            (AuditLog.action.in_(["login_failure", "security_alert", "rate_limit_exceeded"]))
        ).order_by(desc(AuditLog.timestamp)).limit(10).all()

        recent_critical = [
            {
                "id": log.id,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
                "action": log.action,
                "actor_email": log.actor_email,
                "description": log.description,
                "success": log.success
            }
            for log in critical_events
        ]

        return AuditSummaryResponse(
            success=True,
            period_start=start_date,
            period_end=datetime.utcnow(),
            total_events=total_events,
            events_by_category=events_by_category,
            events_by_action=events_by_action,
            events_by_actor=events_by_actor,
            recent_critical_events=recent_critical
        )

    except Exception as e:
        logger.error(f"Error fetching audit summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch audit summary: {str(e)}"
        )


@router.get("/export")
async def export_audit_logs(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
    format: str = Query("csv", description="Export format (csv)"),
    category: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(10000, ge=1, le=100000, description="Maximum rows to export")
):
    """
    Export audit logs as CSV.

    Downloads audit logs matching the specified filters.
    Maximum 100,000 rows per export.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        # Build query
        query = db.query(AuditLog).filter(
            AuditLog.customer_id.in_(customer_ids) |
            (AuditLog.actor_id == user.id)
        )

        if category:
            query = query.filter(AuditLog.category == category)

        if action:
            query = query.filter(AuditLog.action == action)

        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)

        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)

        # Get logs
        logs = query.order_by(desc(AuditLog.timestamp)).limit(limit).all()

        # Generate CSV
        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow([
            "timestamp", "actor_email", "actor_type", "action", "category",
            "target_type", "target_id", "target_name", "description",
            "success", "error_message", "ip_address", "server_id"
        ])

        # Data rows
        for log in logs:
            writer.writerow([
                log.timestamp.isoformat() if log.timestamp else "",
                log.actor_email or "",
                log.actor_type or "",
                log.action or "",
                log.category or "",
                log.target_type or "",
                log.target_id or "",
                log.target_name or "",
                log.description or "",
                "true" if log.success else "false",
                log.error_message or "",
                log.ip_address or "",
                log.server_id or ""
            ])

        # Create response
        output.seek(0)
        filename = f"audit_logs_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )

    except Exception as e:
        logger.error(f"Error exporting audit logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export audit logs: {str(e)}"
        )


@router.get("/categories")
async def get_audit_categories(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Get list of available audit log categories.

    Returns all unique categories for filter dropdowns.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        categories = db.query(AuditLog.category).filter(
            AuditLog.customer_id.in_(customer_ids) |
            (AuditLog.actor_id == user.id)
        ).distinct().all()

        return {
            "success": True,
            "categories": [cat[0] for cat in categories if cat[0]]
        }

    except Exception as e:
        logger.error(f"Error fetching categories: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/actions")
async def get_audit_actions(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """
    Get list of available audit log actions.

    Returns all unique action types for filter dropdowns.
    """
    try:
        customer_ids = get_user_customer_ids(user, db)

        actions = db.query(AuditLog.action).filter(
            AuditLog.customer_id.in_(customer_ids) |
            (AuditLog.actor_id == user.id)
        ).distinct().all()

        return {
            "success": True,
            "actions": [act[0] for act in actions if act[0]]
        }

    except Exception as e:
        logger.error(f"Error fetching actions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
