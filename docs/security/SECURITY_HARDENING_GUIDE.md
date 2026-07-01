# Security Hardening Implementation Guide

**Version:** 1.0
**Last Updated:** October 25, 2025
**Priority:** HIGH - Implement before production deployment

This document provides specific code changes and configurations required to address the security findings identified in the Security Audit Report. Each section includes the exact code to implement, files to modify, and testing procedures.

---

## Table of Contents

1. [Critical Priority: API Key Hashing Migration](#1-critical-priority-api-key-hashing-migration)
2. [Critical Priority: Rate Limiting Implementation](#2-critical-priority-rate-limiting-implementation)
3. [High Priority: Input Validation Improvements](#3-high-priority-input-validation-improvements)
4. [High Priority: CORS Security Configuration](#4-high-priority-cors-security-configuration)
5. [Medium Priority: Security Headers](#5-medium-priority-security-headers)
6. [Medium Priority: Timing-Safe Comparisons](#6-medium-priority-timing-safe-comparisons)
7. [GDPR Compliance: Data Retention](#7-gdpr-compliance-data-retention)
8. [Security Monitoring and Logging](#8-security-monitoring-and-logging)
9. [Testing Procedures](#9-testing-procedures)
10. [Deployment Checklist](#10-deployment-checklist)

---

## 1. Critical Priority: API Key Hashing Migration

**Addresses:** SEC-001
**Estimated Time:** 4 hours
**Risk Level:** HIGH

### Step 1.1: Update API Key Hashing Functions

**File:** `ai-backend/src/db/crud.py`

Replace the existing bcrypt-based functions:

```python
import secrets
import hashlib
from datetime import datetime
from typing import Optional, List, Dict, Any
from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc

# Remove: import bcrypt

from .models import (
    Customer, ApiKey, CustomerConfig, UsageTracking,
    ModerationLog, PlayerHistory, AdminUser, ManualReview,
    CustomerStatus, CustomerTier, AutomationLevel,
    ModerationAction, ReviewStatus, AdminRole
)


# ============================================================================
# API KEY UTILITIES (UPDATED)
# ============================================================================

def generate_api_key(prefix: str = "sk_live") -> str:
    """
    Generate a secure random API key.

    Args:
        prefix: Prefix for the key (e.g., 'sk_live', 'sk_test')

    Returns:
        str: Generated API key (e.g., 'sk_live_abc123...')
    """
    # Generate 32 random bytes and encode as hex (64 characters)
    random_part = secrets.token_hex(32)
    return f"{prefix}_{random_part}"


def hash_api_key(api_key: str) -> str:
    """
    Hash an API key using SHA-256.

    Args:
        api_key: Plain text API key

    Returns:
        str: SHA-256 hash of the key (hex encoded)
    """
    return hashlib.sha256(api_key.encode('utf-8')).hexdigest()


def verify_api_key(api_key: str, key_hash: str) -> bool:
    """
    Verify an API key against its hash using constant-time comparison.

    Args:
        api_key: Plain text API key
        key_hash: SHA-256 hash to verify against

    Returns:
        bool: True if key matches hash
    """
    computed_hash = hash_api_key(api_key)
    return secrets.compare_digest(computed_hash, key_hash)


def get_key_prefix(api_key: str) -> str:
    """
    Extract the prefix from an API key for identification.

    Args:
        api_key: Full API key

    Returns:
        str: First 16 characters of the key
    """
    return api_key[:16] if len(api_key) >= 16 else api_key


# ============================================================================
# CUSTOMER OPERATIONS (UPDATED)
# ============================================================================

def get_customer_by_api_key(db: Session, api_key: str) -> Optional[Customer]:
    """
    Get customer by API key (authenticates and returns customer).

    UPDATED: Uses SHA-256 with O(1) database lookup instead of bcrypt linear scan.

    Args:
        db: Database session
        api_key: Plain text API key

    Returns:
        Customer: Customer object if key is valid and active, None otherwise
    """
    # Hash the API key
    key_hash = hash_api_key(api_key)

    # Single database query with index on key_hash
    key_obj = db.query(ApiKey).filter(
        and_(
            ApiKey.key_hash == key_hash,
            ApiKey.is_active == True
        )
    ).first()

    if key_obj:
        # Verify using constant-time comparison (defense in depth)
        if secrets.compare_digest(key_hash, key_obj.key_hash):
            # Update last_used_at
            key_obj.last_used_at = datetime.utcnow()
            db.commit()
            return key_obj.customer

    return None
```

### Step 1.2: Keep bcrypt for Admin Passwords

Admin user passwords should STILL use bcrypt. Only API keys use SHA-256.

```python
# ============================================================================
# ADMIN USER OPERATIONS (UNCHANGED - STILL USES BCRYPT)
# ============================================================================

import bcrypt  # Import only for admin passwords

def create_admin_user(
    db: Session,
    customer_id: int,
    email: str,
    password: str,
    name: str,
    role: AdminRole = AdminRole.admin
) -> AdminUser:
    """
    Create an admin user for a customer.

    Args:
        db: Database session
        customer_id: Customer ID
        email: Admin email
        password: Plain text password (will be hashed with bcrypt)
        name: Admin name
        role: Admin role

    Returns:
        AdminUser: Created admin user
    """
    # Hash password with bcrypt (CORRECT for human passwords)
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(12)).decode('utf-8')

    admin = AdminUser(
        customer_id=customer_id,
        email=email,
        password_hash=password_hash,
        name=name,
        role=role
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return admin


def verify_admin_credentials(
    db: Session,
    email: str,
    password: str
) -> Optional[AdminUser]:
    """
    Verify admin credentials and return admin user if valid.

    Args:
        db: Database session
        email: Admin email
        password: Plain text password

    Returns:
        AdminUser: Admin user if credentials are valid, None otherwise
    """
    admin = db.query(AdminUser).filter(
        and_(
            AdminUser.email == email,
            AdminUser.is_active == True
        )
    ).first()

    if not admin:
        return None

    # Verify password with bcrypt (CORRECT for human passwords)
    if bcrypt.checkpw(password.encode('utf-8'), admin.password_hash.encode('utf-8')):
        # Update last login
        admin.last_login_at = datetime.utcnow()
        db.commit()
        return admin

    return None
```

### Step 1.3: Create Database Migration

**File:** `ai-backend/alembic/versions/YYYYMMDD_migrate_api_key_hashing.py`

```python
"""Migrate API key hashing from bcrypt to SHA-256

Revision ID: 20251025_001
Revises: previous_revision
Create Date: 2025-10-25

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session
import hashlib

# revision identifiers, used by Alembic.
revision = '20251025_001'
down_revision = 'previous_revision'  # Update to your latest revision
branch_labels = None
depends_on = None


def upgrade():
    """
    WARNING: This migration will INVALIDATE all existing API keys!
    Customers will need to generate new API keys.

    Steps:
    1. Add index on key_hash column
    2. Deactivate all existing API keys
    3. Notify customers to regenerate keys
    """
    # Add index for O(1) lookups
    op.create_index(
        'idx_api_keys_key_hash_active',
        'api_keys',
        ['key_hash', 'is_active'],
        unique=False
    )

    # Deactivate all existing API keys
    # (They are bcrypt hashes and cannot be converted to SHA-256)
    op.execute("""
        UPDATE api_keys
        SET is_active = FALSE,
            description = CONCAT(
                COALESCE(description, ''),
                ' [DEPRECATED: Deactivated during security migration to SHA-256]'
            )
        WHERE is_active = TRUE
    """)

    # Add a notification flag to customers table
    op.add_column('customers', sa.Column(
        'requires_key_rotation',
        sa.Boolean(),
        server_default='TRUE',
        nullable=False
    ))

    print("""
    ========================================
    API KEY MIGRATION COMPLETE
    ========================================
    All existing API keys have been deactivated.
    Customers MUST generate new API keys.

    Action Required:
    1. Send email to all customers about key rotation
    2. Provide key regeneration instructions
    3. Update documentation
    ========================================
    """)


def downgrade():
    """
    WARNING: Downgrade is NOT possible.
    SHA-256 hashes cannot be converted back to bcrypt.
    """
    op.drop_index('idx_api_keys_key_hash_active', table_name='api_keys')
    op.drop_column('customers', 'requires_key_rotation')

    print("""
    ========================================
    WARNING: DOWNGRADE COMPLETED
    ========================================
    API keys are still SHA-256 hashed.
    You CANNOT restore bcrypt hashing.
    All API keys must be regenerated.
    ========================================
    """)
```

### Step 1.4: Create Key Regeneration Script

**File:** `ai-backend/scripts/regenerate_api_keys.py`

```python
"""
Script to help customers regenerate API keys after SHA-256 migration.
Run manually per customer or provide self-service endpoint.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.db.database import SessionLocal
from src.db.crud import create_api_key, get_customer_by_email


def regenerate_customer_key(customer_email: str, key_name: str = "Production Key"):
    """
    Generate a new API key for a customer.

    Args:
        customer_email: Customer's email address
        key_name: Name for the new key
    """
    db = SessionLocal()

    try:
        # Find customer
        customer = get_customer_by_email(db, customer_email)
        if not customer:
            print(f"ERROR: Customer with email {customer_email} not found")
            return

        # Determine prefix based on environment
        prefix = "sk_live"  # or "sk_test" for test keys

        # Create new API key
        api_key_obj, plaintext_key = create_api_key(
            db=db,
            customer_id=customer.id,
            name=key_name,
            description=f"Generated during SHA-256 migration",
            prefix=prefix
        )

        # Clear rotation flag
        customer.requires_key_rotation = False
        db.commit()

        print(f"""
========================================
NEW API KEY GENERATED
========================================
Customer: {customer.email}
Key ID: {api_key_obj.id}
Key Name: {key_name}

API Key: {plaintext_key}

IMPORTANT: Save this key now!
It will NOT be shown again.
========================================
        """)

        return plaintext_key

    except Exception as e:
        print(f"ERROR: Failed to generate key: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python regenerate_api_keys.py <customer_email> [key_name]")
        sys.exit(1)

    email = sys.argv[1]
    key_name = sys.argv[2] if len(sys.argv) > 2 else "Production Key"

    regenerate_customer_key(email, key_name)
```

### Step 1.5: Update Requirements

**File:** `ai-backend/requirements.txt`

```txt
# Remove or comment out (still needed for admin passwords)
# bcrypt==4.1.1

# Add if not present (for secrets.compare_digest)
# (Already in Python 3.6+ stdlib, no package needed)
```

### Step 1.6: Testing the Migration

```bash
# 1. Create migration
cd ai-backend
alembic revision --autogenerate -m "migrate_api_key_hashing"

# 2. Review generated migration
# Edit the file to match the template above

# 3. Test on development database
alembic upgrade head

# 4. Verify index created
psql -d aimoderator_dev -c "\\d api_keys"
# Should show: idx_api_keys_key_hash_active

# 5. Generate test key
python scripts/regenerate_api_keys.py test@example.com

# 6. Test authentication
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_live_..." \
  -H "Content-Type: application/json" \
  -d '{"message": "test", "player": {"uuid": "test", "name": "test"}, "timestamp": "2025-10-25T00:00:00Z"}'

# 7. Measure performance improvement
python -m pytest tests/performance/test_auth_speed.py -v
```

---

## 2. Critical Priority: Rate Limiting Implementation

**Addresses:** SEC-002
**Estimated Time:** 6 hours
**Risk Level:** HIGH

### Step 2.1: Install Dependencies

```bash
cd ai-backend
pip install slowapi redis
pip freeze > requirements.txt
```

### Step 2.2: Configure Redis (Optional but Recommended)

**File:** `docker-compose.yml` (add Redis service)

```yaml
version: '3.8'

services:
  postgres:
    # ... existing postgres config ...

  redis:
    image: redis:7-alpine
    container_name: aimoderator_redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 3

volumes:
  postgres_data:
  redis_data:  # Add this
```

### Step 2.3: Create Rate Limiter Module

**File:** `ai-backend/src/api/rate_limiter.py`

```python
"""
Rate limiting middleware for API endpoints.
Uses Redis for distributed rate limiting (optional) or in-memory fallback.
"""

import os
import logging
from typing import Callable
from fastapi import Request, HTTPException
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

logger = logging.getLogger(__name__)


# ============================================================================
# RATE LIMITER CONFIGURATION
# ============================================================================

def get_customer_id_from_request(request: Request) -> str:
    """
    Extract customer ID from request for rate limiting.
    Falls back to IP address if not authenticated.

    Args:
        request: FastAPI request object

    Returns:
        str: Customer ID or IP address
    """
    # Try to get customer ID from auth state (set by require_api_key dependency)
    if hasattr(request.state, "customer_info"):
        customer_id = request.state.customer_info.get("customer_id")
        if customer_id:
            return f"customer_{customer_id}"

    # Fallback to IP address for unauthenticated requests
    return get_remote_address(request)


# Initialize limiter
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

try:
    limiter = Limiter(
        key_func=get_customer_id_from_request,
        storage_uri=REDIS_URL,
        strategy="fixed-window",  # or "moving-window" for more accurate limiting
        headers_enabled=True,  # Add X-RateLimit-* headers to responses
    )
    logger.info(f"Rate limiter initialized with Redis: {REDIS_URL}")
except Exception as e:
    logger.warning(f"Redis connection failed, using in-memory rate limiting: {e}")
    limiter = Limiter(
        key_func=get_customer_id_from_request,
        storage_uri="memory://",
        strategy="fixed-window",
    )


# ============================================================================
# TIER-BASED RATE LIMITS
# ============================================================================

# Rate limits per tier (requests per minute)
TIER_LIMITS = {
    "starter": "60/minute",
    "professional": "300/minute",
    "enterprise": "1000/minute",
    "unlimited": "10000/minute",
}

# Default limit for unauthenticated requests
DEFAULT_LIMIT = "20/minute"


def get_rate_limit_for_tier(tier: str) -> str:
    """
    Get rate limit string for a customer tier.

    Args:
        tier: Customer tier name

    Returns:
        str: Rate limit (e.g., "60/minute")
    """
    return TIER_LIMITS.get(tier, DEFAULT_LIMIT)


# ============================================================================
# CUSTOM RATE LIMIT HANDLER
# ============================================================================

async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """
    Custom handler for rate limit exceeded errors.

    Args:
        request: FastAPI request
        exc: RateLimitExceeded exception

    Returns:
        JSONResponse with 429 status
    """
    from src.api.errors import RateLimitError

    logger.warning(
        f"Rate limit exceeded for {get_customer_id_from_request(request)}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "limit": str(exc.detail),
        }
    )

    raise RateLimitError()


# ============================================================================
# DYNAMIC RATE LIMITING DECORATOR
# ============================================================================

def dynamic_rate_limit(request: Request) -> str:
    """
    Dynamically determine rate limit based on customer tier.

    Args:
        request: FastAPI request with customer info in state

    Returns:
        str: Rate limit string (e.g., "60/minute")
    """
    if hasattr(request.state, "customer_info"):
        tier = request.state.customer_info.get("tier", "starter")
        return get_rate_limit_for_tier(tier)

    return DEFAULT_LIMIT
```

### Step 2.4: Update Main Application

**File:** `ai-backend/src/main.py`

```python
"""Main FastAPI application."""

# Load environment variables FIRST, before any other imports
from dotenv import load_dotenv
load_dotenv()

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from src.api.routes import router
from src.api.dashboard import router as dashboard_router
from src.api.errors import register_error_handlers
from src.api.rate_limiter import limiter, rate_limit_exceeded_handler  # NEW
from src.db.database import engine, check_database_connection


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()],
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    logger.info("Starting AI Moderator API...")
    logger.info("Environment: development")
    logger.info("API Version: 0.1.0")

    # Check database connection
    logger.info("Verifying database connection...")
    try:
        if check_database_connection():
            logger.info("Database connection successful")
        else:
            logger.warning("Database connection failed - API will run with limited functionality")
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        logger.warning("API will run without database - some features may be unavailable")

    yield

    # Shutdown
    logger.info("Shutting down AI Moderator API...")
    logger.info("Disposing database connections...")
    try:
        engine.dispose()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error closing database connections: {e}")


# Create FastAPI app
app = FastAPI(
    title="AI Moderator API",
    description="AI-powered chat moderation API for Minecraft servers",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limiting middleware (NEW)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Register error handlers
register_error_handlers(app)

# Include routers
app.include_router(router)
app.include_router(dashboard_router)


@app.get("/", tags=["Root"])
async def root() -> dict:
    """Root endpoint."""
    return {
        "name": "AI Moderator API",
        "version": "0.1.0",
        "status": "operational",
        "docs": "/docs",
        "endpoints": {
            "health": "/health",
            "moderation": "/v1/moderate",
            "dashboard": "/api/dashboard",
        },
    }


if __name__ == "__main__":
    import uvicorn

    logger.info("Running in development mode...")
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
```

### Step 2.5: Update Routes with Rate Limiting

**File:** `ai-backend/src/api/routes.py`

Add rate limiting to the moderation endpoint:

```python
from src.api.rate_limiter import limiter, dynamic_rate_limit

# ... existing imports ...

@router.post("/v1/moderate", response_model=ModerationResponse, tags=["Moderation"])
@limiter.limit(dynamic_rate_limit)  # NEW: Dynamic rate limit based on tier
async def moderate_message(
    request: Request,  # NEW: Required for rate limiting
    moderation_request: ModerationRequest,  # Renamed to avoid conflict
    auth: Dict = Depends(require_api_key),
    db: Session = Depends(get_db),
) -> ModerationResponse:
    """
    Moderate a chat message using AI.

    Rate Limits (per minute):
    - Starter: 60 requests
    - Professional: 300 requests
    - Enterprise: 1000 requests

    Pipeline:
    1. Pre-filter: Check for obvious violations (spam, caps, URLs, profanity)
    2. Claude AI: If pre-filter passes, analyze with Claude for nuanced decisions
    3. Database: Log moderation event and update player history
    """
    # Store customer info in request state for rate limiter
    request.state.customer_info = auth

    start_time = time.time()
    request_id = f"req_{uuid.uuid4().hex[:12]}"

    logger.info(
        f"Moderation request from customer {auth['customer_id']}: {moderation_request.message[:50]}...",
        extra={"request_id": request_id, "customer_id": auth["customer_id"]},
    )

    # ... rest of existing code ...
```

### Step 2.6: Update Authentication Middleware

**File:** `ai-backend/src/api/auth.py`

Store customer info in request state:

```python
async def require_api_key(
    request: Request,  # NEW
    customer_info: dict = Depends(validate_api_key),
) -> dict:
    """
    FastAPI dependency to require API key authentication.

    Stores customer info in request.state for use by rate limiter.

    Usage:
        @app.get("/protected")
        async def protected_route(
            request: Request,
            auth: dict = Depends(require_api_key)
        ):
            customer_id = auth["customer_id"]
            ...

    Args:
        request: FastAPI request object
        customer_info: Customer info from validate_api_key

    Returns:
        Customer information dictionary
    """
    # Store in request state for rate limiter
    request.state.customer_info = customer_info
    return customer_info
```

### Step 2.7: Testing Rate Limiting

```python
# File: ai-backend/tests/test_rate_limiting.py

import pytest
import time
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)


def test_rate_limit_starter_tier():
    """Test that starter tier is limited to 60 requests per minute"""
    # Assume test API key for starter tier
    headers = {"Authorization": "Bearer sk_test_starter_key"}

    # Send 60 requests (should succeed)
    for i in range(60):
        response = client.post(
            "/v1/moderate",
            headers=headers,
            json={
                "message": f"test message {i}",
                "player": {"uuid": "test-uuid", "name": "testplayer"},
                "timestamp": "2025-10-25T00:00:00Z"
            }
        )
        assert response.status_code in [200, 401]  # 401 if invalid key

    # 61st request should be rate limited
    response = client.post(
        "/v1/moderate",
        headers=headers,
        json={
            "message": "test message 61",
            "player": {"uuid": "test-uuid", "name": "testplayer"},
            "timestamp": "2025-10-25T00:00:00Z"
        }
    )
    assert response.status_code == 429
    assert "rate_limit_exceeded" in response.json()["error"]["code"]


def test_rate_limit_headers():
    """Test that X-RateLimit headers are present"""
    headers = {"Authorization": "Bearer sk_test_key"}

    response = client.post(
        "/v1/moderate",
        headers=headers,
        json={
            "message": "test",
            "player": {"uuid": "test", "name": "test"},
            "timestamp": "2025-10-25T00:00:00Z"
        }
    )

    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    assert "X-RateLimit-Reset" in response.headers


def test_unauthenticated_rate_limit():
    """Test that unauthenticated requests are rate limited more strictly"""
    # Send 21 requests without auth (default limit: 20/minute)
    for i in range(21):
        response = client.get("/health")

    # Should be rate limited after 20 requests
    # Note: health endpoint would need @limiter.limit(DEFAULT_LIMIT) decorator
```

---

## 3. High Priority: Input Validation Improvements

**Addresses:** SEC-005
**Estimated Time:** 2 hours
**Risk Level:** MEDIUM

### Step 3.1: Update Pydantic Models

**File:** `ai-backend/src/api/models.py`

```python
"""Pydantic models for API request/response validation."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator, constr
import re


# Player models
class Player(BaseModel):
    """Player information with strict validation."""

    uuid: constr(
        min_length=36,
        max_length=36,
        pattern=r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    ) = Field(
        ...,
        description="Player's UUID in RFC 4122 format",
        example="550e8400-e29b-41d4-a716-446655440000"
    )

    name: constr(
        min_length=1,
        max_length=16,
        pattern=r'^[a-zA-Z0-9_]+$'
    ) = Field(
        ...,
        description="Player's Minecraft username (alphanumeric + underscore, 1-16 chars)",
        example="steve123"
    )

    time_on_server_minutes: Optional[int] = Field(
        None,
        ge=0,
        le=525600,  # Max 1 year (365 * 24 * 60)
        description="Minutes player has been on server (0-525600)",
        example=1440
    )

    @validator('uuid')
    def validate_uuid_format(cls, v):
        """Additional UUID validation"""
        if not v:
            raise ValueError("UUID cannot be empty")
        # UUID regex already checked by constr, but add extra validation if needed
        return v.lower()  # Normalize to lowercase

    @validator('name')
    def validate_name_content(cls, v):
        """Validate player name doesn't contain offensive/reserved words"""
        # Optional: Add profanity filter or reserved name check
        reserved_names = ['admin', 'moderator', 'console', 'server']
        if v.lower() in reserved_names:
            raise ValueError(f"Player name '{v}' is reserved")
        return v


class RecentMessage(BaseModel):
    """Recent message from player."""

    message: constr(max_length=500) = Field(
        ...,
        description="The chat message (max 500 chars)"
    )

    timestamp: str = Field(
        ...,
        description="When message was sent (ISO 8601 format)",
        example="2025-10-24T15:00:00Z"
    )

    @validator('timestamp')
    def validate_timestamp_format(cls, v):
        """Validate ISO 8601 timestamp format"""
        try:
            # Try parsing as ISO 8601
            datetime.fromisoformat(v.replace('Z', '+00:00'))
            return v
        except ValueError:
            raise ValueError(
                f"Invalid timestamp format: {v}. Must be ISO 8601 (e.g., 2025-10-24T15:00:00Z)"
            )


class ViolationHistory(BaseModel):
    """Past violation record."""

    type: constr(max_length=50) = Field(
        ...,
        description="Type of violation",
        example="profanity"
    )

    action: constr(max_length=20, pattern=r'^(none|warn|mute|kick|ban)$') = Field(
        ...,
        description="Action taken (none, warn, mute, kick, ban)",
        example="warn"
    )

    timestamp: str = Field(
        ...,
        description="When violation occurred (ISO 8601)",
        example="2025-10-24T14:30:00Z"
    )

    @validator('timestamp')
    def validate_timestamp_format(cls, v):
        """Validate ISO 8601 timestamp format"""
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
            return v
        except ValueError:
            raise ValueError(f"Invalid timestamp format: {v}")


class ModerationContext(BaseModel):
    """Context information for moderation decision."""

    recent_messages: Optional[List[RecentMessage]] = Field(
        None,
        max_items=20,  # Limit array size
        description="Last 5-10 messages from player (max 20)"
    )

    violation_history: Optional[List[ViolationHistory]] = Field(
        None,
        max_items=100,  # Limit array size
        description="Past violations in last 30 days (max 100)"
    )

    warnings_count: Optional[int] = Field(
        0,
        ge=0,
        le=10000,
        description="Total warnings received (0-10000)"
    )

    mutes_count: Optional[int] = Field(
        0,
        ge=0,
        le=10000,
        description="Total mutes received (0-10000)"
    )

    kicks_count: Optional[int] = Field(
        0,
        ge=0,
        le=10000,
        description="Total kicks received (0-10000)"
    )


# Request models
class ModerationRequest(BaseModel):
    """Request to moderate a chat message."""

    message: constr(min_length=1, max_length=500) = Field(
        ...,
        description="The chat message to analyze (1-500 chars)",
        example="you're such a noob kys"
    )

    player: Player = Field(
        ...,
        description="Player information"
    )

    context: Optional[ModerationContext] = Field(
        None,
        description="Context for moderation decision"
    )

    timestamp: str = Field(
        ...,
        description="When message was sent (ISO 8601 format)",
        example="2025-10-24T15:00:00Z"
    )

    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional metadata (max 50 keys, max 1000 chars per value)"
    )

    @validator('timestamp')
    def validate_timestamp_format(cls, v):
        """Validate ISO 8601 timestamp and check if reasonable"""
        try:
            ts = datetime.fromisoformat(v.replace('Z', '+00:00'))

            # Check timestamp is not in the future by more than 1 minute
            now = datetime.utcnow()
            if ts > now.replace(tzinfo=None):
                if (ts - now.replace(tzinfo=None)).total_seconds() > 60:
                    raise ValueError("Timestamp cannot be more than 1 minute in the future")

            # Check timestamp is not older than 7 days
            if (now - ts.replace(tzinfo=None)).total_seconds() > 7 * 24 * 3600:
                raise ValueError("Timestamp cannot be older than 7 days")

            return v
        except ValueError as e:
            raise ValueError(f"Invalid timestamp: {e}")

    @validator('metadata')
    def validate_metadata_size(cls, v):
        """Validate metadata dictionary size"""
        if v is None:
            return v

        # Limit number of keys
        if len(v) > 50:
            raise ValueError("Metadata cannot have more than 50 keys")

        # Limit value sizes
        for key, value in v.items():
            if isinstance(value, str) and len(value) > 1000:
                raise ValueError(f"Metadata value for key '{key}' exceeds 1000 characters")

        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "message": "you're such a noob kys",
                    "player": {
                        "uuid": "550e8400-e29b-41d4-a716-446655440000",
                        "name": "steve123",
                        "time_on_server_minutes": 1440
                    },
                    "context": {
                        "warnings_count": 1,
                        "mutes_count": 0,
                        "kicks_count": 0
                    },
                    "timestamp": "2025-10-24T15:00:00Z"
                }
            ]
        }
    }


# ... rest of existing models unchanged ...
```

### Step 3.2: Testing Input Validation

```python
# File: ai-backend/tests/test_input_validation.py

import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)


def test_invalid_uuid_format():
    """Test that invalid UUID formats are rejected"""
    response = client.post(
        "/v1/moderate",
        json={
            "message": "test",
            "player": {
                "uuid": "not-a-valid-uuid",
                "name": "test"
            },
            "timestamp": "2025-10-25T00:00:00Z"
        }
    )
    assert response.status_code == 422
    assert "uuid" in str(response.json())


def test_player_name_too_long():
    """Test that player names longer than 16 chars are rejected"""
    response = client.post(
        "/v1/moderate",
        json={
            "message": "test",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "A" * 17  # Too long
            },
            "timestamp": "2025-10-25T00:00:00Z"
        }
    )
    assert response.status_code == 422


def test_player_name_invalid_characters():
    """Test that player names with invalid chars are rejected"""
    invalid_names = [
        "test player",  # Space
        "test@player",  # @
        "test.player",  # .
        "test-player",  # -
    ]

    for name in invalid_names:
        response = client.post(
            "/v1/moderate",
            json={
                "message": "test",
                "player": {
                    "uuid": "550e8400-e29b-41d4-a716-446655440000",
                    "name": name
                },
                "timestamp": "2025-10-25T00:00:00Z"
            }
        )
        assert response.status_code == 422, f"Name '{name}' should be rejected"


def test_message_too_long():
    """Test that messages longer than 500 chars are rejected"""
    response = client.post(
        "/v1/moderate",
        json={
            "message": "A" * 501,
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "test"
            },
            "timestamp": "2025-10-25T00:00:00Z"
        }
    )
    assert response.status_code == 422


def test_invalid_timestamp_format():
    """Test that invalid timestamp formats are rejected"""
    invalid_timestamps = [
        "2025-10-25",  # Missing time
        "10/25/2025 00:00:00",  # Wrong format
        "invalid",  # Not a date
        "2025-13-01T00:00:00Z",  # Invalid month
    ]

    for ts in invalid_timestamps:
        response = client.post(
            "/v1/moderate",
            json={
                "message": "test",
                "player": {
                    "uuid": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "test"
                },
                "timestamp": ts
            }
        )
        assert response.status_code == 422, f"Timestamp '{ts}' should be rejected"


def test_time_on_server_negative():
    """Test that negative time_on_server is rejected"""
    response = client.post(
        "/v1/moderate",
        json={
            "message": "test",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "test",
                "time_on_server_minutes": -100
            },
            "timestamp": "2025-10-25T00:00:00Z"
        }
    )
    assert response.status_code == 422


def test_time_on_server_too_large():
    """Test that unrealistic time_on_server is rejected"""
    response = client.post(
        "/v1/moderate",
        json={
            "message": "test",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "test",
                "time_on_server_minutes": 999999999  # > 1 year
            },
            "timestamp": "2025-10-25T00:00:00Z"
        }
    )
    assert response.status_code == 422
```

---

## 4. High Priority: CORS Security Configuration

**Addresses:** SEC-003
**Estimated Time:** 1 hour
**Risk Level:** MEDIUM

### Step 4.1: Environment-Based CORS Configuration

**File:** `.env.example`

```bash
# CORS Configuration
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8080
ENVIRONMENT=development  # development, staging, production
```

**File:** `ai-backend/src/main.py`

```python
import os

# ... existing imports ...

# Configure CORS based on environment
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "").split(",")

# Default origins for development
if not ALLOWED_ORIGINS or ALLOWED_ORIGINS == [""]:
    ALLOWED_ORIGINS = [
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8080",
    ]

# Production should have explicit origins in .env
if ENVIRONMENT == "production" and ALLOWED_ORIGINS == []:
    logger.error("FATAL: No ALLOWED_ORIGINS configured for production environment!")
    raise ValueError("ALLOWED_ORIGINS must be explicitly set in production")

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],  # Explicit methods only
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-Request-ID",
        "Accept",
        "Accept-Language",
    ],
    max_age=3600,  # Cache preflight for 1 hour
)

logger.info(f"CORS configured for environment: {ENVIRONMENT}")
logger.info(f"Allowed origins: {ALLOWED_ORIGINS}")
```

**File:** `ai-backend/.env.production.example`

```bash
# Production CORS Configuration
ENVIRONMENT=production
ALLOWED_ORIGINS=https://dashboard.aimoderator.com,https://app.aimoderator.com

# Database
DATABASE_URL=postgresql://user:pass@prod-db:5432/aimoderator

# API Keys
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...

# Redis
REDIS_URL=redis://prod-redis:6379

# Security
SECRET_KEY=<generate-strong-secret-here>
```

---

## 5. Medium Priority: Security Headers

**Addresses:** SEC-006
**Estimated Time:** 2 hours
**Risk Level:** MEDIUM

### Step 5.1: Create Security Headers Middleware

**File:** `ai-backend/src/api/security_headers.py`

```python
"""
Security headers middleware.
Adds HTTP security headers to all responses.
"""

import os
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all responses.

    Headers added:
    - X-Frame-Options: Prevents clickjacking
    - X-Content-Type-Options: Prevents MIME sniffing
    - X-XSS-Protection: XSS filter (legacy but still useful)
    - Strict-Transport-Security (HSTS): Enforces HTTPS
    - Content-Security-Policy (CSP): Restricts resource loading
    - Referrer-Policy: Controls referrer information
    - Permissions-Policy: Controls browser features
    """

    def __init__(self, app, environment: str = "development"):
        super().__init__(app)
        self.environment = environment

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)

        # X-Frame-Options: Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # X-Content-Type-Options: Prevent MIME sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # X-XSS-Protection: Enable XSS filter (legacy but harmless)
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Strict-Transport-Security (HSTS): Enforce HTTPS
        # Only enable in production over HTTPS
        if self.environment == "production":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        # Content-Security-Policy: Restrict resource loading
        # Adjust as needed for your frontend
        csp_directives = [
            "default-src 'self'",
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'",  # Adjust for React
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data: https:",
            "font-src 'self' data:",
            "connect-src 'self' https://api.anthropic.com https://api.openai.com",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ]
        response.headers["Content-Security-Policy"] = "; ".join(csp_directives)

        # Referrer-Policy: Control referrer information leakage
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Permissions-Policy: Disable unnecessary browser features
        permissions_directives = [
            "geolocation=()",
            "microphone=()",
            "camera=()",
            "payment=()",
            "usb=()",
            "magnetometer=()",
            "gyroscope=()",
        ]
        response.headers["Permissions-Policy"] = ", ".join(permissions_directives)

        # X-Powered-By: Remove (if present) to not disclose technology
        response.headers.pop("X-Powered-By", None)
        response.headers.pop("Server", None)

        return response
```

### Step 5.2: Update Main Application

**File:** `ai-backend/src/main.py`

```python
from src.api.security_headers import SecurityHeadersMiddleware

# ... existing code ...

# Add security headers middleware
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
app.add_middleware(SecurityHeadersMiddleware, environment=ENVIRONMENT)

# Add trusted host middleware (prevent host header injection)
from fastapi.middleware.trustedhost import TrustedHostMiddleware

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
if ENVIRONMENT == "production":
    # In production, add your domain
    ALLOWED_HOSTS.extend(["api.aimoderator.com", "aimoderator.com"])

app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
```

### Step 5.3: Testing Security Headers

```bash
# Test headers are present
curl -I http://localhost:8000/health

# Expected output should include:
# X-Frame-Options: DENY
# X-Content-Type-Options: nosniff
# X-XSS-Protection: 1; mode=block
# Content-Security-Policy: ...
# Referrer-Policy: strict-origin-when-cross-origin
# Permissions-Policy: ...
```

---

## 6. Medium Priority: Timing-Safe Comparisons

**Addresses:** SEC-004
**Estimated Time:** 30 minutes (already covered in Step 1.1)
**Risk Level:** MEDIUM

This is already addressed in the API Key Migration (Step 1.1) by:
1. Using SHA-256 with O(1) database lookup
2. Using `secrets.compare_digest()` for constant-time comparison

No additional changes needed if Step 1 is completed.

---

## 7. GDPR Compliance: Data Retention

**Addresses:** SEC-008, INFO-002
**Estimated Time:** 6 hours
**Risk Level:** MEDIUM (critical for EU customers)

### Step 7.1: Update Database Models

**File:** `ai-backend/src/db/models.py`

Add retention fields to ModerationLog:

```python
class ModerationLog(Base):
    """Moderation log entries with retention support."""
    __tablename__ = "moderation_logs"

    # ... existing fields ...

    # GDPR retention fields
    retention_days = Column(Integer, default=90, nullable=False)
    archived_at = Column(DateTime, nullable=True, index=True)
    deleted_at = Column(DateTime, nullable=True, index=True)

    # Anonymization flag
    anonymized = Column(Boolean, default=False, nullable=False)

    # Indexes for cleanup queries
    __table_args__ = (
        Index('idx_moderation_logs_retention', 'timestamp', 'archived_at', 'deleted_at'),
    )
```

### Step 7.2: Create Retention Migration

**File:** `ai-backend/alembic/versions/YYYYMMDD_add_data_retention.py`

```python
"""Add GDPR data retention fields

Revision ID: 20251025_002
"""
from alembic import op
import sqlalchemy as sa

revision = '20251025_002'
down_revision = '20251025_001'


def upgrade():
    # Add retention columns
    op.add_column('moderation_logs', sa.Column('retention_days', sa.Integer(), nullable=False, server_default='90'))
    op.add_column('moderation_logs', sa.Column('archived_at', sa.DateTime(), nullable=True))
    op.add_column('moderation_logs', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('moderation_logs', sa.Column('anonymized', sa.Boolean(), nullable=False, server_default='false'))

    # Add indexes
    op.create_index('idx_moderation_logs_archived_at', 'moderation_logs', ['archived_at'])
    op.create_index('idx_moderation_logs_deleted_at', 'moderation_logs', ['deleted_at'])
    op.create_index('idx_moderation_logs_retention', 'moderation_logs', ['timestamp', 'archived_at', 'deleted_at'])


def downgrade():
    op.drop_index('idx_moderation_logs_retention', table_name='moderation_logs')
    op.drop_index('idx_moderation_logs_deleted_at', table_name='moderation_logs')
    op.drop_index('idx_moderation_logs_archived_at', table_name='moderation_logs')
    op.drop_column('moderation_logs', 'anonymized')
    op.drop_column('moderation_logs', 'deleted_at')
    op.drop_column('moderation_logs', 'archived_at')
    op.drop_column('moderation_logs', 'retention_days')
```

### Step 7.3: Create Data Retention Service

**File:** `ai-backend/src/services/data_retention.py`

```python
"""
GDPR data retention and cleanup service.
Implements automated archival and deletion of old data.
"""

from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
import logging
import json

from src.db.models import ModerationLog, PlayerHistory, Customer
from src.db.database import SessionLocal

logger = logging.getLogger(__name__)


class DataRetentionService:
    """Service for managing GDPR-compliant data retention."""

    def __init__(self, db: Session = None):
        self.db = db or SessionLocal()

    def archive_old_logs(self, dry_run: bool = False) -> int:
        """
        Archive moderation logs older than retention period.

        Args:
            dry_run: If True, only count logs without archiving

        Returns:
            int: Number of logs archived
        """
        now = datetime.utcnow()

        # Find logs that should be archived
        logs_to_archive = self.db.query(ModerationLog).filter(
            and_(
                ModerationLog.archived_at == None,
                ModerationLog.deleted_at == None,
                ModerationLog.timestamp < (now - timedelta(days=90))  # Default retention
            )
        ).all()

        count = len(logs_to_archive)

        if dry_run:
            logger.info(f"DRY RUN: Would archive {count} logs")
            return count

        for log in logs_to_archive:
            # Archive to cold storage (S3, etc.) - implement as needed
            self._archive_log_to_storage(log)

            # Mark as archived
            log.archived_at = now

        self.db.commit()
        logger.info(f"Archived {count} logs")

        return count

    def delete_old_archives(self, retention_years: int = 2, dry_run: bool = False) -> int:
        """
        Delete archived logs older than retention period.

        Args:
            retention_years: Years to keep archived data
            dry_run: If True, only count without deleting

        Returns:
            int: Number of logs deleted
        """
        cutoff_date = datetime.utcnow() - timedelta(days=retention_years * 365)

        logs_to_delete = self.db.query(ModerationLog).filter(
            and_(
                ModerationLog.archived_at < cutoff_date,
                ModerationLog.deleted_at == None
            )
        ).all()

        count = len(logs_to_delete)

        if dry_run:
            logger.info(f"DRY RUN: Would delete {count} archived logs")
            return count

        for log in logs_to_delete:
            log.deleted_at = datetime.utcnow()

        self.db.commit()
        logger.info(f"Soft-deleted {count} archived logs")

        return count

    def anonymize_player_data(self, player_uuid: str) -> int:
        """
        Anonymize all data for a specific player (GDPR Right to Erasure).

        Args:
            player_uuid: Player UUID to anonymize

        Returns:
            int: Number of records anonymized
        """
        import uuid as uuid_lib

        now = datetime.utcnow()
        anonymized_uuid = f"anonymized_{uuid_lib.uuid4()}"

        # Anonymize moderation logs
        logs = self.db.query(ModerationLog).filter(
            ModerationLog.player_uuid == player_uuid
        ).all()

        for log in logs:
            log.player_uuid = anonymized_uuid
            log.player_name = "ANONYMIZED"
            log.message = "[REDACTED]"
            log.anonymized = True
            log.deleted_at = now

        # Anonymize player history
        history = self.db.query(PlayerHistory).filter(
            PlayerHistory.player_uuid == player_uuid
        ).first()

        if history:
            history.player_uuid = anonymized_uuid
            history.player_name = "ANONYMIZED"

        self.db.commit()
        count = len(logs) + (1 if history else 0)

        logger.info(f"Anonymized {count} records for player {player_uuid}")

        return count

    def export_player_data(self, player_uuid: str) -> dict:
        """
        Export all data for a player (GDPR Right of Access).

        Args:
            player_uuid: Player UUID

        Returns:
            dict: All player data in structured format
        """
        # Get moderation logs
        logs = self.db.query(ModerationLog).filter(
            ModerationLog.player_uuid == player_uuid
        ).all()

        # Get player history
        history = self.db.query(PlayerHistory).filter(
            PlayerHistory.player_uuid == player_uuid
        ).first()

        export_data = {
            "export_date": datetime.utcnow().isoformat(),
            "player_uuid": player_uuid,
            "moderation_logs": [
                {
                    "id": log.id,
                    "timestamp": log.timestamp.isoformat(),
                    "message": log.message,
                    "action": log.final_action,
                    "category": log.ai_category,
                    "severity": log.ai_severity,
                    "confidence": float(log.ai_confidence) if log.ai_confidence else None,
                }
                for log in logs
            ],
            "player_history": {
                "total_messages": history.total_messages,
                "total_violations": history.total_violations,
                "warnings": history.warnings_count,
                "mutes": history.mutes_count,
                "kicks": history.kicks_count,
                "bans": history.bans_count,
                "first_seen": history.first_seen.isoformat() if history.first_seen else None,
                "last_seen": history.last_seen.isoformat() if history.last_seen else None,
            } if history else None
        }

        return export_data

    def _archive_log_to_storage(self, log: ModerationLog):
        """
        Archive a log entry to cold storage (S3, etc.).

        Args:
            log: ModerationLog to archive
        """
        # TODO: Implement S3/cloud storage archival
        # For now, just log
        logger.debug(f"Archiving log {log.id} to cold storage")
        pass


# Standalone cleanup function for cron jobs
def run_data_retention_cleanup(dry_run: bool = False):
    """
    Run data retention cleanup.
    Can be called from cron job or scheduled task.

    Args:
        dry_run: If True, only count without making changes
    """
    service = DataRetentionService()

    try:
        # Archive logs older than 90 days
        archived_count = service.archive_old_logs(dry_run=dry_run)
        logger.info(f"Archived {archived_count} logs")

        # Delete archives older than 2 years
        deleted_count = service.delete_old_archives(retention_years=2, dry_run=dry_run)
        logger.info(f"Deleted {deleted_count} old archives")

        return {
            "archived": archived_count,
            "deleted": deleted_count,
            "success": True
        }

    except Exception as e:
        logger.error(f"Data retention cleanup failed: {e}", exc_info=True)
        return {
            "archived": 0,
            "deleted": 0,
            "success": False,
            "error": str(e)
        }
    finally:
        service.db.close()


if __name__ == "__main__":
    # CLI interface for manual runs
    import sys

    dry_run = "--dry-run" in sys.argv

    print("Running data retention cleanup...")
    result = run_data_retention_cleanup(dry_run=dry_run)

    print(f"Archived: {result['archived']}")
    print(f"Deleted: {result['deleted']}")
    print(f"Success: {result['success']}")
```

### Step 7.4: Add GDPR API Endpoints

**File:** `ai-backend/src/api/gdpr.py`

```python
"""
GDPR compliance endpoints.
Provides user data export and deletion.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.db.database import get_db
from src.api.auth import require_api_key
from src.services.data_retention import DataRetentionService
import logging

router = APIRouter(prefix="/api/gdpr", tags=["GDPR"])
logger = logging.getLogger(__name__)


@router.get("/export/{player_uuid}")
async def export_player_data(
    player_uuid: str,
    auth: dict = Depends(require_api_key),
    db: Session = Depends(get_db)
):
    """
    Export all data for a player (GDPR Article 15 - Right of Access).

    Returns:
        JSON with all moderation logs and player history
    """
    service = DataRetentionService(db)

    try:
        data = service.export_player_data(player_uuid)

        logger.info(
            f"GDPR data export requested for player {player_uuid} "
            f"by customer {auth['customer_id']}"
        )

        return data

    except Exception as e:
        logger.error(f"Failed to export player data: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to export data: {str(e)}"
        )


@router.delete("/delete/{player_uuid}")
async def delete_player_data(
    player_uuid: str,
    auth: dict = Depends(require_api_key),
    db: Session = Depends(get_db)
):
    """
    Anonymize all data for a player (GDPR Article 17 - Right to Erasure).

    This performs soft deletion/anonymization, not hard deletion.

    Returns:
        Count of anonymized records
    """
    service = DataRetentionService(db)

    try:
        count = service.anonymize_player_data(player_uuid)

        logger.warning(
            f"GDPR data deletion requested for player {player_uuid} "
            f"by customer {auth['customer_id']} - {count} records anonymized"
        )

        return {
            "success": True,
            "player_uuid": player_uuid,
            "records_anonymized": count,
            "message": f"Successfully anonymized {count} records for player {player_uuid}"
        }

    except Exception as e:
        logger.error(f"Failed to delete player data: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete data: {str(e)}"
        )
```

### Step 7.5: Schedule Automated Cleanup

**File:** `ai-backend/scripts/cron_cleanup.sh`

```bash
#!/bin/bash
# Cron job to run data retention cleanup daily at 2 AM

cd /app/ai-backend
source venv/bin/activate

# Run cleanup
python -m src.services.data_retention

# Log result
echo "$(date): Data retention cleanup completed" >> /var/log/aimoderator/cleanup.log
```

**Crontab entry:**
```bash
# Run data retention cleanup daily at 2 AM
0 2 * * * /app/ai-backend/scripts/cron_cleanup.sh
```

---

## 8. Security Monitoring and Logging

**Addresses:** INFO-001
**Estimated Time:** 3 hours
**Risk Level:** INFORMATIONAL

### Step 8.1: Create Security Logger

**File:** `ai-backend/src/services/security_logger.py`

```python
"""
Security event logging service.
Centralized logging for security-relevant events.
"""

import logging
from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime
import json

# Create dedicated security logger
security_logger = logging.getLogger("security")
security_logger.setLevel(logging.INFO)

# Add file handler for security events
security_handler = logging.FileHandler("logs/security.log")
security_handler.setFormatter(
    logging.Formatter(
        '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "event": "%(message)s"}'
    )
)
security_logger.addHandler(security_handler)


class SecurityEvent(Enum):
    """Security event types."""
    AUTH_SUCCESS = "auth_success"
    AUTH_FAILURE = "auth_failure"
    INVALID_API_KEY = "invalid_api_key"
    ACCOUNT_DISABLED = "account_disabled"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    CONFIG_CHANGE = "config_change"
    DATA_EXPORT = "data_export"
    DATA_DELETION = "data_deletion"
    SQL_INJECTION_ATTEMPT = "sql_injection_attempt"
    XSS_ATTEMPT = "xss_attempt"


def log_security_event(
    event: SecurityEvent,
    customer_id: Optional[int] = None,
    details: Optional[Dict[str, Any]] = None,
    severity: str = "INFO"
):
    """
    Log a security event.

    Args:
        event: Type of security event
        customer_id: Customer ID (if applicable)
        details: Additional event details
        severity: Log severity (INFO, WARNING, ERROR, CRITICAL)
    """
    event_data = {
        "event_type": event.value,
        "timestamp": datetime.utcnow().isoformat(),
        "customer_id": customer_id,
        "details": details or {}
    }

    log_message = json.dumps(event_data)

    if severity == "CRITICAL":
        security_logger.critical(log_message)
    elif severity == "ERROR":
        security_logger.error(log_message)
    elif severity == "WARNING":
        security_logger.warning(log_message)
    else:
        security_logger.info(log_message)


# Convenience functions
def log_auth_success(customer_id: int, api_key_prefix: str):
    """Log successful authentication."""
    log_security_event(
        SecurityEvent.AUTH_SUCCESS,
        customer_id=customer_id,
        details={"api_key_prefix": api_key_prefix}
    )


def log_auth_failure(reason: str, api_key_prefix: Optional[str] = None):
    """Log failed authentication attempt."""
    log_security_event(
        SecurityEvent.AUTH_FAILURE,
        details={"reason": reason, "api_key_prefix": api_key_prefix},
        severity="WARNING"
    )


def log_rate_limit_exceeded(customer_id: Optional[int], endpoint: str):
    """Log rate limit violation."""
    log_security_event(
        SecurityEvent.RATE_LIMIT_EXCEEDED,
        customer_id=customer_id,
        details={"endpoint": endpoint},
        severity="WARNING"
    )
```

### Step 8.2: Integrate Security Logging

Update authentication module to log security events:

**File:** `ai-backend/src/api/auth.py`

```python
from src.services.security_logger import log_auth_success, log_auth_failure, SecurityEvent

def validate_api_key(
    api_key: str = Depends(extract_api_key),
    db: Session = Depends(get_db)
) -> dict:
    """Validate API key and return customer information."""
    try:
        customer = get_customer_by_api_key(db, api_key)
    except Exception as e:
        logger.error(f"Database error during API key validation: {e}")
        log_auth_failure("database_error")  # NEW
        raise AuthenticationError(...)

    if not customer:
        logger.warning(f"Invalid API key attempt: {api_key[:15]}...")
        log_auth_failure("invalid_key", api_key_prefix=api_key[:8])  # NEW
        raise AuthenticationError(...)

    if customer.status != CustomerStatus.active:
        logger.warning(f"Inactive customer attempted access: customer_id={customer.id}")
        log_auth_failure("inactive_account")  # NEW
        raise AuthenticationError(...)

    logger.info(f"API key validated successfully for customer {customer.id}")
    log_auth_success(customer.id, api_key[:8])  # NEW

    return {
        "api_key": api_key,
        "customer_id": customer.id,
        "tier": customer.tier.value,
    }
```

---

## 9. Testing Procedures

### Security Test Suite

```bash
# Run all security tests
pytest ai-backend/tests/security/ -v

# Specific test categories
pytest ai-backend/tests/security/test_auth.py -v
pytest ai-backend/tests/security/test_input_validation.py -v
pytest ai-backend/tests/security/test_rate_limiting.py -v
pytest ai-backend/tests/security/test_sql_injection.py -v
pytest ai-backend/tests/security/test_xss_prevention.py -v
```

---

## 10. Deployment Checklist

### Pre-Deployment

- [ ] All security tests passing
- [ ] API key migration completed (all customers notified)
- [ ] Rate limiting tested under load
- [ ] Security headers verified in staging
- [ ] CORS configuration reviewed for production
- [ ] GDPR endpoints tested
- [ ] Security logging enabled

### Production Deployment

- [ ] Set `ENVIRONMENT=production` in `.env`
- [ ] Configure `ALLOWED_ORIGINS` with production domains
- [ ] Configure `ALLOWED_HOSTS` with production domains
- [ ] Enable HSTS (Strict-Transport-Security)
- [ ] Start Redis for rate limiting
- [ ] Schedule data retention cron job
- [ ] Configure security log monitoring/alerts
- [ ] Review firewall rules
- [ ] Enable DDoS protection (Cloudflare, AWS Shield, etc.)
- [ ] SSL/TLS certificate installed and valid

### Post-Deployment

- [ ] Verify all security headers present
- [ ] Test rate limiting with production API keys
- [ ] Monitor security logs for anomalies
- [ ] Verify GDPR endpoints accessible
- [ ] Test authentication flow
- [ ] Run penetration testing
- [ ] Document incident response procedures

---

## Emergency Rollback Procedures

If issues are discovered after deployment:

### Rollback API Key Migration
```bash
# WARNING: Cannot rollback SHA-256 to bcrypt
# All API keys must be regenerated
# Keep backup of database before migration
```

### Rollback Rate Limiting
```python
# Comment out in main.py:
# app.state.limiter = limiter
# app.add_exception_handler(RateLimitExceeded, ...)
```

### Rollback Security Headers
```python
# Comment out in main.py:
# app.add_middleware(SecurityHeadersMiddleware)
```

---

## Support and Documentation

### Additional Resources
- OWASP Top 10: https://owasp.org/www-project-top-ten/
- FastAPI Security: https://fastapi.tiangolo.com/tutorial/security/
- GDPR Guidelines: https://gdpr.eu/

### Contact
For questions about security hardening:
- Security team: security@aimoderator.com
- Emergency hotline: +1-XXX-XXX-XXXX

---

**Document Version:** 1.0
**Last Updated:** October 25, 2025
**Next Review:** November 25, 2025
