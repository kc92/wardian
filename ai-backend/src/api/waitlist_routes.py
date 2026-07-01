"""
Waitlist API endpoints for early access signups.
Allows potential customers to join the waitlist before launch.
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field
import logging

from src.db.database import get_db
from src.db.models import Base
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, Boolean, Enum as SQLEnum
from sqlalchemy.sql import func
import enum

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/waitlist", tags=["Waitlist"])


# ============================================================================
# MODELS
# ============================================================================

class PlatformType(str, enum.Enum):
    """Supported game platforms"""
    minecraft = "minecraft"
    discord = "discord"
    rust = "rust"
    fivem = "fivem"
    gmod = "gmod"
    zomboid = "zomboid"
    multiple = "multiple"


class CommunitySize(str, enum.Enum):
    """Community size ranges"""
    small = "small"  # 1-100 players
    medium = "medium"  # 100-500 players
    large = "large"  # 500-1000 players
    xlarge = "xlarge"  # 1000+ players


class WaitlistEntry(Base):
    """Database model for waitlist entries"""
    __tablename__ = "waitlist_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), nullable=False, index=True)
    community_name = Column(String(255), nullable=False)
    platform = Column(SQLEnum(PlatformType), nullable=False)
    community_size = Column(SQLEnum(CommunitySize), nullable=False)
    challenges = Column(Text, nullable=True)

    # Tracking fields
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    referrer = Column(String(255), nullable=True)

    # Status
    contacted = Column(Boolean, default=False, nullable=False)
    converted = Column(Boolean, default=False, nullable=False)

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    contacted_at = Column(TIMESTAMP, nullable=True)


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class WaitlistRequest(BaseModel):
    """Request model for joining the waitlist"""
    email: EmailStr = Field(..., description="Contact email address")
    community_name: str = Field(..., min_length=1, max_length=255, description="Name of the gaming community")
    platform: PlatformType = Field(..., description="Primary game platform")
    community_size: CommunitySize = Field(..., description="Size of the community")
    challenges: Optional[str] = Field(None, max_length=1000, description="Moderation challenges they face")
    referrer: Optional[str] = Field(None, description="How they heard about us")

    class Config:
        schema_extra = {
            "example": {
                "email": "admin@example.com",
                "community_name": "Awesome Gaming Server",
                "platform": "minecraft",
                "community_size": "medium",
                "challenges": "Dealing with spam and toxic players during peak hours",
                "referrer": "google"
            }
        }


class WaitlistResponse(BaseModel):
    """Response model for waitlist signup"""
    success: bool
    message: str
    position: Optional[int] = Field(None, description="Position in waitlist queue")
    estimated_wait: Optional[str] = Field(None, description="Estimated wait time")

    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "message": "You've been added to the waitlist! We'll contact you soon.",
                "position": 42,
                "estimated_wait": "1-2 weeks"
            }
        }


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_client_info(request) -> tuple[str, str]:
    """Extract client IP and user agent from request"""
    # Get IP address (considering proxies)
    ip = request.client.host
    if "X-Forwarded-For" in request.headers:
        ip = request.headers["X-Forwarded-For"].split(",")[0].strip()
    elif "X-Real-IP" in request.headers:
        ip = request.headers["X-Real-IP"]

    # Get user agent
    user_agent = request.headers.get("User-Agent", "Unknown")

    return ip, user_agent


def send_welcome_email(email: str, community_name: str, position: int):
    """Send welcome email to waitlist signup (placeholder for actual implementation)"""
    # TODO: Implement with Mailgun when ready
    logger.info(f"Would send welcome email to {email} for {community_name} (position {position})")
    # In production, this would use your Mailgun setup:
    # from src.email.client import send_email
    # send_email(
    #     to=email,
    #     subject="Welcome to the Wardian Waitlist!",
    #     html=render_waitlist_welcome_template(community_name, position)
    # )


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.post("/", response_model=WaitlistResponse)
async def join_waitlist(
    request_data: WaitlistRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    request=None  # Will be injected by FastAPI
):
    """
    Join the early access waitlist.

    This endpoint allows potential customers to sign up for early access
    before the full launch. It collects basic information about their
    community and moderation needs.
    """
    try:
        # Check if email already exists
        existing = db.query(WaitlistEntry).filter(
            WaitlistEntry.email == request_data.email
        ).first()

        if existing:
            # Already on waitlist, return success anyway (don't leak info)
            return WaitlistResponse(
                success=True,
                message="You're already on the waitlist! We'll contact you soon.",
                position=None,
                estimated_wait=None
            )

        # Get client info if request object is available
        ip_address = None
        user_agent = None
        if request:
            try:
                ip_address, user_agent = get_client_info(request)
            except:
                pass  # Fail silently if we can't get client info

        # Create new waitlist entry
        new_entry = WaitlistEntry(
            email=request_data.email,
            community_name=request_data.community_name,
            platform=request_data.platform,
            community_size=request_data.community_size,
            challenges=request_data.challenges,
            referrer=request_data.referrer,
            ip_address=ip_address,
            user_agent=user_agent
        )

        db.add(new_entry)
        db.commit()
        db.refresh(new_entry)

        # Calculate position in queue
        position = db.query(WaitlistEntry).filter(
            WaitlistEntry.contacted == False
        ).count()

        # Estimate wait time based on position
        if position <= 10:
            estimated_wait = "Within this week"
        elif position <= 50:
            estimated_wait = "1-2 weeks"
        elif position <= 100:
            estimated_wait = "2-3 weeks"
        else:
            estimated_wait = "3-4 weeks"

        # Send welcome email in background
        background_tasks.add_task(
            send_welcome_email,
            request_data.email,
            request_data.community_name,
            position
        )

        logger.info(f"New waitlist signup: {request_data.email} from {request_data.community_name}")

        return WaitlistResponse(
            success=True,
            message="🎉 You're on the list! We'll email you as soon as we open up more spots.",
            position=position,
            estimated_wait=estimated_wait
        )

    except Exception as e:
        logger.error(f"Error adding to waitlist: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="An error occurred while joining the waitlist. Please try again."
        )


@router.get("/stats", include_in_schema=False)
async def get_waitlist_stats(db: Session = Depends(get_db)):
    """
    Internal endpoint to view waitlist statistics.
    Not exposed in public API documentation.
    """
    total = db.query(WaitlistEntry).count()
    contacted = db.query(WaitlistEntry).filter(WaitlistEntry.contacted == True).count()
    converted = db.query(WaitlistEntry).filter(WaitlistEntry.converted == True).count()

    # Platform breakdown
    platform_stats = {}
    for platform in PlatformType:
        count = db.query(WaitlistEntry).filter(
            WaitlistEntry.platform == platform
        ).count()
        platform_stats[platform.value] = count

    # Size breakdown
    size_stats = {}
    for size in CommunitySize:
        count = db.query(WaitlistEntry).filter(
            WaitlistEntry.community_size == size
        ).count()
        size_stats[size.value] = count

    return {
        "total_signups": total,
        "contacted": contacted,
        "converted": converted,
        "conversion_rate": f"{(converted / contacted * 100):.1f}%" if contacted > 0 else "0%",
        "platforms": platform_stats,
        "community_sizes": size_stats,
        "waiting": total - contacted
    }