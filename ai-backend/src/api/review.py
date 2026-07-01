"""
Manual Review Queue API Endpoints
Version: 1.0.0
Created: 2025-10-26

This module provides API endpoints for managing the manual review queue,
allowing admins to review, approve, reject, or customize AI moderation decisions.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from pydantic import BaseModel, Field
import logging

from src.api.auth import require_api_key
from src.api.auth_utils import get_current_active_user
from src.db.database import get_db
from src.db.models import (
    ManualReview, ModerationLog, Customer, ReviewStatus, ModerationAction, User, ApiKey
)
from src.db.crud import (
    get_pending_reviews, create_manual_review, complete_manual_review,
    create_pending_action, calculate_mute_expiry
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/review", tags=["Manual Review"])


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


def validate_review_access(review: ManualReview, customer_ids: List[str]) -> bool:
    """
    Check if review belongs to one of the user's customers.

    Args:
        review: The review to check
        customer_ids: List of customer IDs the user has access to

    Returns:
        True if user has access, False otherwise
    """
    return review.customer_id in customer_ids


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class ReviewListItem(BaseModel):
    """Summary of a manual review item for list view."""
    id: int
    log_id: int
    status: str
    assigned_to: Optional[str]
    created_at: datetime

    # Log details for quick reference
    player_uuid: str
    player_name: Optional[str]
    message: str
    ai_category: Optional[str]
    ai_severity: Optional[int]
    ai_confidence: Optional[float]
    recommended_action: Optional[str]

    class Config:
        from_attributes = True


class ReviewDetail(BaseModel):
    """Detailed review information."""
    id: int
    log_id: int
    customer_id: int
    status: str
    assigned_to: Optional[str]
    review_comments: Optional[str]
    custom_action: Optional[str]
    created_at: datetime
    reviewed_at: Optional[datetime]

    # Complete moderation log details
    log: Dict[str, Any]

    class Config:
        from_attributes = True


class PendingReviewsResponse(BaseModel):
    """Response for pending reviews list."""
    reviews: List[ReviewListItem]
    total: int
    pending_count: int


class ApproveReviewRequest(BaseModel):
    """Request to approve AI recommendation."""
    reviewed_by: str = Field(..., description="Email or name of reviewer")
    comments: Optional[str] = Field(None, description="Review comments")


class RejectReviewRequest(BaseModel):
    """Request to reject/dismiss a review."""
    reviewed_by: str = Field(..., description="Email or name of reviewer")
    comments: Optional[str] = Field(None, description="Reason for rejection")


class CustomizeActionRequest(BaseModel):
    """Request to apply custom action."""
    reviewed_by: str = Field(..., description="Email or name of reviewer")
    custom_action: str = Field(..., description="Custom action to take (warn/mute/kick/ban/none)")
    comments: Optional[str] = Field(None, description="Explanation for custom action")


class ReviewResponse(BaseModel):
    """Response after review action."""
    success: bool
    review_id: int
    status: str
    message: str
    review: Optional[ReviewDetail] = None


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_review_by_id(db: Session, review_id: int, customer_id: int) -> Optional[ManualReview]:
    """
    Get a manual review by ID with authorization check.

    Args:
        db: Database session
        review_id: Review ID
        customer_id: Customer ID for authorization

    Returns:
        ManualReview object or None
    """
    review = db.query(ManualReview).filter(
        ManualReview.id == review_id,
        ManualReview.customer_id == customer_id
    ).first()

    return review


def format_review_list_item(review: ManualReview) -> ReviewListItem:
    """Format ManualReview with log data for list view."""
    log = review.log
    return ReviewListItem(
        id=review.id,
        log_id=review.log_id,
        status=review.status.value,
        assigned_to=review.assigned_to,
        created_at=review.created_at,
        player_uuid=log.player_uuid,
        player_name=log.player_name,
        message=log.message,
        ai_category=log.ai_category,
        ai_severity=log.ai_severity,
        ai_confidence=float(log.ai_confidence) if log.ai_confidence else None,
        recommended_action=log.recommended_action
    )


def format_review_detail(review: ManualReview) -> ReviewDetail:
    """Format ManualReview with complete log data for detail view."""
    log = review.log

    # Convert log to dict with all fields
    log_dict = {
        "id": log.id,
        "customer_id": log.customer_id,
        "player_uuid": log.player_uuid,
        "player_name": log.player_name,
        "message": log.message,
        "timestamp": log.timestamp.isoformat() if log.timestamp else None,
        "ai_category": log.ai_category,
        "ai_severity": log.ai_severity,
        "ai_confidence": float(log.ai_confidence) if log.ai_confidence else None,
        "ai_reasoning": log.ai_reasoning,
        "recommended_action": log.recommended_action,
        "final_action": log.final_action,
        "filtered_pre_llm": log.filtered_pre_llm,
        "llm_cost_usd": float(log.llm_cost_usd) if log.llm_cost_usd else None,
        "processing_time_ms": log.processing_time_ms,
        "player_context": log.player_context,
        "manual_review_required": log.manual_review_required,
        "manual_review_status": log.manual_review_status,
        "manual_reviewed_by": log.manual_reviewed_by,
        "manual_reviewed_at": log.manual_reviewed_at.isoformat() if log.manual_reviewed_at else None,
        "created_at": log.created_at.isoformat() if log.created_at else None
    }

    return ReviewDetail(
        id=review.id,
        log_id=review.log_id,
        customer_id=review.customer_id,
        status=review.status.value,
        assigned_to=review.assigned_to,
        review_comments=review.review_comments,
        custom_action=review.custom_action,
        created_at=review.created_at,
        reviewed_at=review.reviewed_at,
        log=log_dict
    )


def dismiss_review(
    db: Session,
    review_id: int,
    reviewed_by: str,
    comments: Optional[str] = None
) -> Optional[ManualReview]:
    """
    Dismiss a manual review without taking action.

    Args:
        db: Database session
        review_id: Review ID
        reviewed_by: Email/name of reviewer
        comments: Reason for dismissal

    Returns:
        Updated ManualReview object or None
    """
    review = db.query(ManualReview).filter(ManualReview.id == review_id).first()
    if not review:
        return None

    review.status = ReviewStatus.dismissed
    review.reviewed_at = datetime.utcnow()
    review.review_comments = comments

    # Update related moderation log
    if review.log:
        review.log.manual_review_status = 'dismissed'
        review.log.manual_reviewed_by = reviewed_by
        review.log.manual_reviewed_at = datetime.utcnow()

    db.commit()
    db.refresh(review)

    return review


def approve_review(
    db: Session,
    review_id: int,
    reviewed_by: str,
    comments: Optional[str] = None
) -> Optional[ManualReview]:
    """
    Approve AI recommendation and execute it.

    Args:
        db: Database session
        review_id: Review ID
        reviewed_by: Email/name of reviewer
        comments: Review comments

    Returns:
        Updated ManualReview object or None
    """
    review = db.query(ManualReview).filter(ManualReview.id == review_id).first()
    if not review:
        return None

    # Execute AI recommendation by setting final_action = recommended_action
    if review.log and review.log.recommended_action:
        review.log.final_action = review.log.recommended_action

    # Complete the review
    review.status = ReviewStatus.completed
    review.reviewed_at = datetime.utcnow()
    review.review_comments = comments
    review.custom_action = None  # Using AI recommendation, not custom

    # Update related moderation log
    if review.log:
        review.log.manual_review_status = 'approved'
        review.log.manual_reviewed_by = reviewed_by
        review.log.manual_reviewed_at = datetime.utcnow()

    db.commit()
    db.refresh(review)

    return review


# ============================================================================
# API ENDPOINTS
# ============================================================================

@router.get("/pending", response_model=PendingReviewsResponse)
async def get_pending_reviews_endpoint(
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get pending manual reviews for the authenticated user's customers.

    Returns a list of reviews that are in 'pending' status, ordered by creation time (oldest first).

    **Query Parameters:**
    - `limit`: Maximum number of reviews to return (default: 50, max: 100)
    - `offset`: Number of reviews to skip for pagination (default: 0)

    **Response:**
    - `reviews`: List of review items with basic log information
    - `total`: Total number of pending reviews
    - `pending_count`: Same as total (for consistency)

    **Example:**
    ```
    GET /v1/review/pending?limit=20&offset=0
    ```
    """
    # Get customer IDs from user's API keys
    api_keys = db.query(ApiKey).filter(
        ApiKey.user_id == current_user.id,
        ApiKey.is_active == True
    ).all()
    customer_ids = [key.customer_id for key in api_keys]

    if not customer_ids:
        return PendingReviewsResponse(
            reviews=[],
            total=0,
            pending_count=0
        )

    # Validate limit
    if limit > 100:
        limit = 100

    # Get pending reviews for all of user's customers with eager loading (prevents N+1 query)
    reviews = db.query(ManualReview).filter(
        ManualReview.customer_id.in_(customer_ids),
        ManualReview.status == ReviewStatus.pending
    ).options(joinedload(ManualReview.log)).order_by(ManualReview.created_at.asc()).offset(offset).limit(limit).all()

    # Count total pending
    total = db.query(ManualReview).filter(
        ManualReview.customer_id.in_(customer_ids),
        ManualReview.status == ReviewStatus.pending
    ).count()

    # Format reviews
    review_items = [format_review_list_item(review) for review in reviews]

    logger.info(f"User {current_user.id} retrieved {len(review_items)} pending reviews (total: {total})")

    return PendingReviewsResponse(
        reviews=review_items,
        total=total,
        pending_count=total
    )


@router.get("/{review_id}", response_model=ReviewDetail)
async def get_review_details(
    review_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific manual review.

    Returns complete review information including the full moderation log,
    AI analysis, and review history.

    **Path Parameters:**
    - `review_id`: The ID of the review to retrieve

    **Response:**
    - Complete review details with full moderation log
    - AI analysis (category, severity, confidence, reasoning)
    - Review status and history
    - Player information and context

    **Errors:**
    - `404`: Review not found or not owned by user's customers

    **Example:**
    ```
    GET /v1/review/123
    ```
    """
    customer_ids = get_user_customer_ids(current_user, db)
    if not customer_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No API keys found. Please create an API key first."
        )

    review = db.query(ManualReview).filter(ManualReview.id == review_id).first()

    if not review or not validate_review_access(review, customer_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review {review_id} not found"
        )

    logger.info(f"User {current_user.id} retrieved review {review_id} details")

    return format_review_detail(review)


@router.post("/{review_id}/approve", response_model=ReviewResponse)
async def approve_review_endpoint(
    review_id: int,
    request: ApproveReviewRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Approve the AI's recommendation and execute the suggested action.

    This endpoint approves the AI's analysis and sets the final_action to match
    the recommended_action. The action will be executed in the game server.

    **Path Parameters:**
    - `review_id`: The ID of the review to approve

    **Request Body:**
    - `reviewed_by`: Email or name of the person approving (required)
    - `comments`: Optional comments about the approval

    **Actions:**
    1. Marks review as 'completed'
    2. Sets final_action = recommended_action in the log
    3. Records reviewer and timestamp
    4. Action is sent to game server via plugin polling

    **Errors:**
    - `404`: Review not found or not owned by user's customers
    - `400`: Review is not in pending status

    **Example:**
    ```json
    POST /v1/review/123/approve
    {
        "reviewed_by": "admin@example.com",
        "comments": "Agreed with AI assessment"
    }
    ```
    """
    customer_ids = get_user_customer_ids(current_user, db)
    if not customer_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No API keys found. Please create an API key first."
        )

    # Get review with authorization check
    review = db.query(ManualReview).filter(ManualReview.id == review_id).first()

    if not review or not validate_review_access(review, customer_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review {review_id} not found"
        )

    # Check if review is in pending status
    if review.status != ReviewStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Review {review_id} is not pending (current status: {review.status.value})"
        )

    # Approve the review
    updated_review = approve_review(
        db=db,
        review_id=review_id,
        reviewed_by=request.reviewed_by,
        comments=request.comments
    )

    logger.info(
        f"User {current_user.id} approved review {review_id} "
        f"(action: {updated_review.log.final_action}) by {request.reviewed_by}"
    )

    # Create pending action for plugin execution (if action requires execution)
    if updated_review.log.final_action in ['ban', 'kick', 'mute', 'warn']:
        # Determine duration and expiry based on action type
        duration = None
        expires_at = None
        priority = 5

        if updated_review.log.final_action == 'ban':
            duration = '7d'  # Default 7-day ban from review
            from ..db.crud import calculate_ban_expiry
            expires_at = calculate_ban_expiry(duration)
            priority = 1
        elif updated_review.log.final_action == 'mute':
            duration = '1h'  # Default 1-hour mute from review
            expires_at = calculate_mute_expiry(duration)
            priority = 5
        elif updated_review.log.final_action == 'kick':
            priority = 3

        action = create_pending_action(
            db=db,
            customer_id=updated_review.customer_id,
            user_id=current_user.id,
            server_fk_id=updated_review.server_fk_id,
            action_type=updated_review.log.final_action,
            player_uuid=updated_review.log.player_uuid,
            player_name=updated_review.log.player_name,
            reason=updated_review.log.ai_reasoning or "Manual review approved",
            duration=duration,
            expires_at=expires_at,
            created_by=request.reviewed_by,
            source_type='manual_review',
            source_id=review_id,
            priority=priority
        )

        logger.info(
            f"Created pending {updated_review.log.final_action} action {action.id} "
            f"for player {updated_review.log.player_name} from review {review_id}"
        )

    return ReviewResponse(
        success=True,
        review_id=review_id,
        status="approved",
        message=f"Review approved. Action '{updated_review.log.final_action}' will be executed.",
        review=format_review_detail(updated_review)
    )


@router.post("/{review_id}/reject", response_model=ReviewResponse)
async def reject_review_endpoint(
    review_id: int,
    request: RejectReviewRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Reject/dismiss a review without taking action.

    This endpoint dismisses a review, indicating that no action should be taken
    on the flagged message. The message will be allowed without moderation action.

    **Path Parameters:**
    - `review_id`: The ID of the review to reject

    **Request Body:**
    - `reviewed_by`: Email or name of the person rejecting (required)
    - `comments`: Reason for rejection (recommended)

    **Actions:**
    1. Marks review as 'dismissed'
    2. Records reviewer and timestamp
    3. No action is taken in the game

    **Errors:**
    - `404`: Review not found or not owned by user's customers
    - `400`: Review is not in pending status

    **Example:**
    ```json
    POST /v1/review/123/reject
    {
        "reviewed_by": "admin@example.com",
        "comments": "False positive - friendly banter"
    }
    ```
    """
    customer_ids = get_user_customer_ids(current_user, db)
    if not customer_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No API keys found. Please create an API key first."
        )

    # Get review with authorization check
    review = db.query(ManualReview).filter(ManualReview.id == review_id).first()

    if not review or not validate_review_access(review, customer_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review {review_id} not found"
        )

    # Check if review is in pending status
    if review.status != ReviewStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Review {review_id} is not pending (current status: {review.status.value})"
        )

    # Dismiss the review
    updated_review = dismiss_review(
        db=db,
        review_id=review_id,
        reviewed_by=request.reviewed_by,
        comments=request.comments
    )

    logger.info(
        f"User {current_user.id} rejected review {review_id} by {request.reviewed_by}"
    )

    return ReviewResponse(
        success=True,
        review_id=review_id,
        status="dismissed",
        message="Review dismissed. No action will be taken.",
        review=format_review_detail(updated_review)
    )


@router.post("/{review_id}/customize", response_model=ReviewResponse)
async def customize_action_endpoint(
    review_id: int,
    request: CustomizeActionRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Apply a custom moderation action different from the AI's recommendation.

    This endpoint allows admins to override the AI's recommendation with a custom
    action. Use this when you agree there's a violation but want a different severity.

    **Path Parameters:**
    - `review_id`: The ID of the review to customize

    **Request Body:**
    - `reviewed_by`: Email or name of the person customizing (required)
    - `custom_action`: Custom action to take (required)
        - Options: `none`, `warn`, `mute`, `kick`, `ban`
    - `comments`: Explanation for custom action (recommended)

    **Actions:**
    1. Marks review as 'completed'
    2. Sets final_action to the custom action
    3. Records custom_action and reviewer
    4. Custom action is sent to game server

    **Errors:**
    - `404`: Review not found or not owned by user's customers
    - `400`: Review is not in pending status or invalid action

    **Example:**
    ```json
    POST /v1/review/123/customize
    {
        "reviewed_by": "admin@example.com",
        "custom_action": "warn",
        "comments": "First offense, warning is sufficient"
    }
    ```
    """
    # Validate custom_action
    valid_actions = ["none", "warn", "mute", "kick", "ban"]
    if request.custom_action not in valid_actions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid action '{request.custom_action}'. Must be one of: {', '.join(valid_actions)}"
        )

    customer_ids = get_user_customer_ids(current_user, db)
    if not customer_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No API keys found. Please create an API key first."
        )

    # Get review with authorization check
    review = db.query(ManualReview).filter(ManualReview.id == review_id).first()

    if not review or not validate_review_access(review, customer_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review {review_id} not found"
        )

    # Check if review is in pending status
    if review.status != ReviewStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Review {review_id} is not pending (current status: {review.status.value})"
        )

    # Apply custom action
    updated_review = complete_manual_review(
        db=db,
        review_id=review_id,
        reviewed_by=request.reviewed_by,
        comments=request.comments,
        custom_action=request.custom_action
    )

    logger.info(
        f"User {current_user.id} customized review {review_id} "
        f"(custom action: {request.custom_action}) by {request.reviewed_by}"
    )

    # Create pending action for plugin execution (if action requires execution)
    if request.custom_action in ['ban', 'kick', 'mute', 'warn']:
        # Determine duration and expiry based on action type
        duration = None
        expires_at = None
        priority = 5

        if request.custom_action == 'ban':
            duration = '7d'  # Default 7-day ban from review
            from ..db.crud import calculate_ban_expiry
            expires_at = calculate_ban_expiry(duration)
            priority = 1
        elif request.custom_action == 'mute':
            duration = '1h'  # Default 1-hour mute from review
            expires_at = calculate_mute_expiry(duration)
            priority = 5
        elif request.custom_action == 'kick':
            priority = 3

        action = create_pending_action(
            db=db,
            customer_id=updated_review.customer_id,
            user_id=current_user.id,
            server_fk_id=updated_review.server_fk_id,
            action_type=request.custom_action,
            player_uuid=updated_review.log.player_uuid,
            player_name=updated_review.log.player_name,
            reason=request.comments or "Custom moderation action",
            duration=duration,
            expires_at=expires_at,
            created_by=request.reviewed_by,
            source_type='manual_review',
            source_id=review_id,
            priority=priority
        )

        logger.info(
            f"Created pending {request.custom_action} action {action.id} "
            f"for player {updated_review.log.player_name} from review {review_id}"
        )

    return ReviewResponse(
        success=True,
        review_id=review_id,
        status="customized",
        message=f"Custom action '{request.custom_action}' will be executed.",
        review=format_review_detail(updated_review)
    )
