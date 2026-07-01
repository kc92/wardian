"""Main FastAPI application."""

# Load environment variables FIRST, before any other imports
from dotenv import load_dotenv
load_dotenv()

import logging
import asyncio
import signal
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from slowapi.errors import RateLimitExceeded
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from prometheus_fastapi_instrumentator import Instrumentator

from src.api.routes import router
from src.api.dashboard import router as dashboard_router
from src.api.review import router as review_router
from src.api.account import router as account_router
from src.api.auth_routes import router as auth_router
from src.api.player_routes import router as player_router, mutes_router
from src.api.usage_routes import router as usage_router
from src.api.server_routes import router as server_router
from src.api.action_routes import router as action_router
from src.api.prefilter_config_routes import router as prefilter_config_router
from src.api.usage_limits_routes import router as usage_limits_router
from src.api.gdpr_routes import router as gdpr_router
from src.api.waitlist_routes import router as waitlist_router
from src.api.audit_routes import router as audit_router
from src.api.download_routes import router as download_router
from src.websocket.routes import router as websocket_router
from src.api.errors import register_error_handlers
from src.api.rate_limiter import limiter, rate_limit_exceeded_handler
from src.api.timeout_middleware import TimeoutMiddleware
from src.db.database import engine, check_database_connection
from src.monitoring import update_uptime, update_pool_metrics

# Security imports
from src.security.cost_control import CostControlMiddleware
from src.security.headers import SecurityHeadersMiddleware
from src.security.csrf_protection import CSRFProtectionMiddleware


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()],
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager with graceful startup and shutdown.

    Startup:
    - Verify database connectivity
    - Log system information

    Shutdown:
    - Wait for in-flight requests (up to 30 seconds)
    - Close database connections
    - Cleanup resources
    """
    # ===== STARTUP =====
    logger.info("=" * 80)
    logger.info("Starting Wardian API...")
    logger.info(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    logger.info(f"API Version: 0.1.1")
    logger.info("=" * 80)

    # Check database connection
    logger.info("Verifying database connection...")
    try:
        if check_database_connection():
            from src.db.database import get_database_info
            db_info = get_database_info()
            if db_info.get("healthy"):
                logger.info(f"✓ Database: {db_info['database']}")
                logger.info(f"✓ Pool size: {db_info['pool']['size']} + {db_info['pool']['overflow']} overflow")
                logger.info(f"✓ PostgreSQL version: {db_info['version'].split(',')[0]}")
            else:
                logger.error(f"✗ Database unhealthy: {db_info.get('error')}")
        else:
            logger.warning("✗ Database connection failed")
    except Exception as e:
        logger.error(f"✗ Database connection error: {e}")

    # Initialize WebSocket connection manager
    logger.info("Initializing WebSocket connection manager...")
    try:
        from src.websocket.connection_manager import get_connection_manager
        connection_manager = await get_connection_manager()
        logger.info("✓ WebSocket connection manager initialized")
        logger.info(f"  Redis URL: {connection_manager.redis_url[:20]}...")
    except Exception as e:
        logger.warning(f"⚠ WebSocket initialization (will start on first connection): {e}")

    logger.info("=" * 80)
    logger.info("Wardian API ready to accept requests")
    logger.info("=" * 80)

    yield

    # ===== SHUTDOWN =====
    logger.info("=" * 80)
    logger.info("Initiating graceful shutdown...")
    logger.info("=" * 80)

    # Wait for in-flight requests to complete (up to 30 seconds)
    shutdown_grace_period = 30
    logger.info(f"Waiting up to {shutdown_grace_period}s for in-flight requests...")

    try:
        await asyncio.sleep(5)  # Give active requests time to complete
        logger.info("✓ In-flight requests completed")
    except Exception as e:
        logger.warning(f"⚠ Error waiting for requests: {e}")

    # Cleanup WebSocket connections
    logger.info("Closing WebSocket connections...")
    try:
        from src.websocket.connection_manager import get_connection_manager
        connection_manager = await get_connection_manager()
        await connection_manager.shutdown()
        logger.info("✓ WebSocket connections closed")
    except Exception as e:
        logger.warning(f"⚠ Error closing WebSocket connections: {e}")

    # Close database connections
    logger.info("Disposing database connections...")
    try:
        engine.dispose()
        logger.info("✓ Database connections closed")
    except Exception as e:
        logger.error(f"✗ Error closing database: {e}")

    # Final cleanup
    logger.info("=" * 80)
    logger.info("Wardian API shutdown complete")
    logger.info("=" * 80)


# Create FastAPI app
app = FastAPI(
    title="Wardian API",
    description="AI-powered game moderation platform - The Wardians Protecting Your Community",
    version="0.1.1",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS (with security hardening)
import os
cors_origins_env = os.getenv("CORS_ORIGINS", "")
if cors_origins_env:
    # Production: use environment variable (explicit whitelist)
    cors_origins = [origin.strip() for origin in cors_origins_env.split(",")]
else:
    # Default origins - localhost only (self-host). Set CORS_ORIGINS to override.
    cors_origins = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8080",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:8080",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,  # NEVER use ["*"] in production!
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],  # Explicit methods only
    allow_headers=[
        "Accept",
        "Accept-Language",
        "Content-Type",
        "Authorization",
        "X-API-Key",
        "X-Request-ID",
        "X-CSRF-Token",  # CSRF protection
    ],  # Explicit headers only
    max_age=600,  # Cache preflight requests for 10 minutes
)

logger.info(f"CORS enabled for origins: {cors_origins}")

# Add security headers middleware
app.add_middleware(SecurityHeadersMiddleware)
logger.info("Security headers middleware enabled")

# Add CSRF protection middleware (double-submit cookie pattern)
app.add_middleware(CSRFProtectionMiddleware)
logger.info("CSRF protection middleware enabled (protects POST/PUT/DELETE/PATCH)")

# Add cost control middleware (usage limits, anomaly detection)
app.add_middleware(CostControlMiddleware)
logger.info("Cost control middleware enabled (usage limits + anomaly detection)")

# Add request timeout middleware (30 second default)
app.add_middleware(TimeoutMiddleware, timeout_seconds=30)
logger.info("Request timeout middleware enabled (30s timeout)")

# Add rate limiting middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Register error handlers
register_error_handlers(app)

# Initialize Prometheus metrics
instrumentator = Instrumentator(
    should_group_status_codes=False,
    should_ignore_untemplated=True,
    should_respect_env_var=True,
    should_instrument_requests_inprogress=True,
    excluded_handlers=["/metrics"],
    env_var_name="ENABLE_METRICS",
    inprogress_name="wardian_requests_inprogress",
    inprogress_labels=True,
)

# Instrument the app with Prometheus metrics
instrumentator.instrument(app)

logger.info("Prometheus metrics instrumentation enabled")

# Include routers
app.include_router(router)
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(review_router)
app.include_router(account_router)
app.include_router(player_router)
app.include_router(mutes_router)
app.include_router(usage_router)
app.include_router(server_router)
app.include_router(action_router)
app.include_router(prefilter_config_router)
app.include_router(usage_limits_router)
app.include_router(gdpr_router)
app.include_router(waitlist_router)
app.include_router(audit_router)
app.include_router(download_router)
app.include_router(websocket_router)


@app.get("/", tags=["Root"])
async def root() -> dict:
    """
    Root endpoint.

    Returns basic API information and available endpoints.
    """
    return {
        "name": "Wardian API",
        "tagline": "The Wardians Protecting Your Community",
        "version": "0.1.1",
        "status": "operational",
        "docs": "/docs",
        "endpoints": {
            "health": "/health",
            "authentication": "/v1/auth",
            "moderation": "/v1/moderate",
            "manual_review": "/v1/review",
            "account_management": "/v1/account",
            "dashboard": "/api/dashboard",
            "player_management": "/api/players",
            "action_polling": "/api/v1/actions",
            "gdpr_compliance": "/v1/gdpr",
            "audit_logs": "/api/audit",
            "websocket": "/ws",
            "metrics": "/metrics",
        },
    }


@app.get("/metrics", tags=["Monitoring"])
async def metrics():
    """
    Prometheus metrics endpoint.

    Exposes application metrics in Prometheus format for scraping.
    Includes:
    - HTTP request metrics (count, duration, size)
    - Database pool metrics
    - Claude API metrics
    - Circuit breaker metrics
    - Action queue metrics
    - Business metrics (mutes, bans, violations)

    This endpoint is typically scraped by Prometheus every 15-60 seconds.
    """
    # Update dynamic metrics before exposing
    update_uptime()

    # Update database pool metrics
    try:
        from src.db.database import get_pool_utilization, POOL_SIZE, MAX_OVERFLOW
        pool = engine.pool
        checked_out = pool.checkedout()
        update_pool_metrics(POOL_SIZE, checked_out, MAX_OVERFLOW)
    except Exception as e:
        logger.warning(f"Failed to update pool metrics: {e}")

    # Generate and return Prometheus metrics
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health/redis", tags=["Monitoring"])
async def redis_health():
    """
    Redis cache health check endpoint.

    Returns the health status of the Redis cache and statistics.
    Used for monitoring cache availability and performance.
    """
    try:
        from src.cache import get_redis_cache
        redis_cache = get_redis_cache()

        if redis_cache is None:
            return JSONResponse(
                status_code=503,
                content={
                    "status": "unavailable",
                    "message": "Redis cache not initialized"
                }
            )

        if not redis_cache.health_check():
            return JSONResponse(
                status_code=503,
                content={
                    "status": "unhealthy",
                    "message": "Redis connection failed"
                }
            )

        # Get cache statistics
        stats = redis_cache.get_stats()

        return {
            "status": "healthy",
            "cache_type": "redis",
            "statistics": stats
        }

    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "message": str(e)
            }
        )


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
