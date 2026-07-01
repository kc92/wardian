"""API route handlers."""

from datetime import datetime
from typing import Dict, Optional
from decimal import Decimal
import random
import uuid
import time
from fastapi import APIRouter, Depends, Response, Request, HTTPException, status as http_status
from sqlalchemy.orm import Session
from sqlalchemy import func
import logging

from src.api.models import (
    HealthResponse,
    ModerationRequest,
    ModerationResponse,
    ModerationMetadata,
)
from src.api.auth import require_api_key
from src.api.metrics import metrics
from src.api.rate_limiter import limiter, dynamic_rate_limit
from src.db.database import get_db, check_database_connection, get_database_info
from sqlalchemy import text
from src.db.crud import create_moderation_log, increment_usage, update_player_history, get_customer_config, create_manual_review, get_player_history
from src.db.models import Customer, ModerationLog, ApiKey, Subscription, SubscriptionStatus, SubscriptionTier, UserUsageTracking
from src.ai.claude_client import ClaudeClient
from src.ai.prefilter import PreFilter
from src.ai.rag_embeddings import RAGEmbeddings

# Security imports
from src.security.validators import (
    validate_player_uuid,
    validate_player_name,
    validate_message,
    ValidationError
)
from src.security.audit import AuditLogger, AuditAction, get_client_ip

# WebSocket imports for real-time streaming
import asyncio
from src.websocket.events import EventType, EventBuilder, publish_event


logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize AI components
try:
    claude_client = ClaudeClient()
    logger.info("ClaudeClient initialized successfully")
except Exception as e:
    logger.warning(f"Failed to initialize ClaudeClient: {e}. Will use fallback mode.")
    claude_client = None

try:
    pre_filter = PreFilter()
    logger.info("PreFilter initialized successfully")
except Exception as e:
    logger.warning(f"Failed to initialize PreFilter: {e}. Will proceed without pre-filtering.")
    pre_filter = None

try:
    rag_embeddings = RAGEmbeddings()
    logger.info("RAGEmbeddings initialized successfully")
except Exception as e:
    logger.warning(f"Failed to initialize RAGEmbeddings: {e}. Will proceed without RAG.")
    rag_embeddings = None


# ============================================================================
# USAGE LIMIT HELPERS
# ============================================================================

# Tier limits mapping (messages per month)
TIER_MESSAGE_LIMITS = {
    "starter": 5000,
    "growth": 30000,
    "pro": 100000,
    "enterprise": 1000000,
}


def check_customer_usage_limit(db: Session, customer_id: int) -> tuple[bool, int, int]:
    """
    Check if customer has exceeded monthly message limit.

    Returns:
        tuple: (is_over_limit, messages_used, message_limit)
    """
    try:
        # Get customer
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            logger.warning(f"Customer {customer_id} not found for usage check")
            return False, 0, 10000  # Default: allow if customer not found

        # Determine limit from tier or customer's custom limit
        tier_name = customer.tier.value if hasattr(customer.tier, 'value') else str(customer.tier)
        limit = TIER_MESSAGE_LIMITS.get(tier_name, customer.monthly_request_limit)

        # Count messages this month
        now = datetime.utcnow()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        messages_this_month = db.query(func.count(ModerationLog.id)).filter(
            ModerationLog.customer_id == customer_id,
            ModerationLog.created_at >= month_start
        ).scalar() or 0

        is_over_limit = messages_this_month >= limit

        if is_over_limit:
            logger.warning(
                f"Customer {customer_id} over limit: {messages_this_month}/{limit} "
                f"(tier: {tier_name})"
            )

        return is_over_limit, messages_this_month, limit

    except Exception as e:
        logger.error(f"Error checking usage limit for customer {customer_id}: {e}")
        # Fail open: allow request if check fails
        return False, 0, 10000


@router.get("/health", tags=["Health"])
async def health_check() -> dict:
    """
    Basic health check endpoint (Kubernetes liveness probe).

    Returns HTTP 200 if the application is running.
    This is a lightweight check - does NOT check dependencies.

    For comprehensive health including dependencies, use /health/ready

    Returns:
        dict with status and timestamp
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "0.1.1",
        "service": "wardian-api"
    }


@router.get("/health/ready", tags=["Health"])
async def readiness_check() -> dict:
    """
    Readiness check endpoint (Kubernetes readiness probe).

    Checks if the service is ready to accept traffic by verifying:
    - Database connectivity
    - Connection pool health
    - Critical dependencies

    Returns HTTP 200 if ready, HTTP 503 if not ready.

    Returns:
        dict with status and component health
    """
    checks = {}
    all_healthy = True

    # Check 1: Database Connection
    try:
        db_connected = check_database_connection()
        checks["database"] = "healthy" if db_connected else "unhealthy"
        if not db_connected:
            all_healthy = False
    except Exception as e:
        checks["database"] = f"unhealthy: {str(e)}"
        all_healthy = False

    # Check 2: Connection Pool Utilization
    try:
        from src.db.database import get_pool_utilization
        pool_utilization = get_pool_utilization()
        checks["connection_pool"] = {
            "status": "healthy" if pool_utilization < 90 else "degraded",
            "utilization_percent": round(pool_utilization, 2)
        }
        if pool_utilization >= 95:
            all_healthy = False
    except Exception as e:
        checks["connection_pool"] = f"unhealthy: {str(e)}"
        all_healthy = False

    # Check 3: Claude API Circuit Breaker Status
    try:
        # This would check if Claude API circuit breaker is open
        # For now, assume healthy
        checks["claude_api"] = "healthy"
    except Exception as e:
        checks["claude_api"] = f"unknown: {str(e)}"

    overall_status = "ready" if all_healthy else "not_ready"

    response = {
        "status": overall_status,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "0.1.1",
        "checks": checks
    }

    # Return 503 if not ready (Kubernetes will not route traffic)
    if not all_healthy:
        from fastapi import Response
        return Response(
            content=json.dumps(response),
            status_code=503,
            media_type="application/json"
        )

    return response


@router.get("/health/database", tags=["Health"])
async def database_health() -> dict:
    """
    Database health check with connection pool status.

    Returns detailed database information including:
    - PostgreSQL version
    - Database name
    - Connection pool statistics (size, checked in/out, overflow)
    - Overall health status

    Returns:
        dict with database info, pool stats, and health status
    """
    try:
        db_info = get_database_info()

        if db_info.get("healthy"):
            pool_stats = db_info.get("pool", {})
            return {
                "status": "healthy",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "database": {
                    "version": db_info.get("version", "").split(" ")[1] if db_info.get("version") else "unknown",
                    "name": db_info.get("database"),
                    "url_masked": db_info.get("url"),
                },
                "connection_pool": {
                    "size": pool_stats.get("size", 0),
                    "checked_in": pool_stats.get("checked_in", 0),
                    "checked_out": pool_stats.get("checked_out", 0),
                    "overflow": pool_stats.get("overflow", 0),
                    "total_connections": pool_stats.get("total", 0),
                },
            }
        else:
            return {
                "status": "unhealthy",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "error": db_info.get("error", "Unknown error"),
            }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "error": str(e),
        }


@router.get("/health/database/stats", tags=["Health"])
async def database_stats(db: Session = Depends(get_db)) -> dict:
    """
    Get detailed database performance statistics and monitoring data.

    Returns comprehensive database metrics including:
    - Table sizes and growth
    - Cache hit ratios (should be >99%)
    - Index usage statistics
    - Connection counts
    - Vacuum status
    - Dead tuple counts

    Returns:
        dict with detailed database statistics and performance metrics
    """
    try:
        stats = {}

        # 1. Table sizes
        table_sizes_query = text("""
            SELECT
                tablename,
                pg_size_pretty(pg_total_relation_size('public.'||tablename)) AS total_size,
                pg_size_pretty(pg_relation_size('public.'||tablename)) AS table_size,
                pg_size_pretty(pg_total_relation_size('public.'||tablename) -
                               pg_relation_size('public.'||tablename)) AS indexes_size
            FROM pg_tables
            WHERE schemaname = 'public'
            ORDER BY pg_total_relation_size('public.'||tablename) DESC
            LIMIT 10
        """)
        table_sizes_result = db.execute(table_sizes_query).fetchall()
        stats["table_sizes"] = [
            {
                "table": row[0],
                "total_size": row[1],
                "table_size": row[2],
                "indexes_size": row[3]
            }
            for row in table_sizes_result
        ]

        # 2. Cache hit ratio (target: >99%)
        cache_hit_query = text("""
            SELECT
                CASE
                    WHEN sum(heap_blks_read) + sum(heap_blks_hit) = 0 THEN 0
                    ELSE ROUND((sum(heap_blks_hit)::numeric / (sum(heap_blks_hit) + sum(heap_blks_read))) * 100, 2)
                END AS cache_hit_ratio,
                sum(heap_blks_read) AS heap_read,
                sum(heap_blks_hit) AS heap_hit
            FROM pg_statio_user_tables
        """)
        cache_hit_result = db.execute(cache_hit_query).fetchone()
        cache_ratio = float(cache_hit_result[0]) if cache_hit_result[0] is not None else 0.0
        stats["cache_hit_ratio"] = {
            "ratio_pct": cache_ratio,
            "heap_blocks_read": int(cache_hit_result[1]) if cache_hit_result[1] else 0,
            "heap_blocks_hit": int(cache_hit_result[2]) if cache_hit_result[2] else 0,
            "status": "excellent" if cache_ratio >= 99 else ("good" if cache_ratio >= 95 else "poor")
        }

        # 3. Index cache hit ratio
        idx_cache_query = text("""
            SELECT
                CASE
                    WHEN sum(idx_blks_read) + sum(idx_blks_hit) = 0 THEN 0
                    ELSE ROUND((sum(idx_blks_hit)::numeric / (sum(idx_blks_hit) + sum(idx_blks_read))) * 100, 2)
                END AS idx_cache_ratio,
                sum(idx_blks_read) AS idx_read,
                sum(idx_blks_hit) AS idx_hit
            FROM pg_statio_user_indexes
        """)
        idx_cache_result = db.execute(idx_cache_query).fetchone()
        idx_ratio = float(idx_cache_result[0]) if idx_cache_result[0] is not None else 0.0
        stats["index_cache_hit_ratio"] = {
            "ratio_pct": idx_ratio,
            "index_blocks_read": int(idx_cache_result[1]) if idx_cache_result[1] else 0,
            "index_blocks_hit": int(idx_cache_result[2]) if idx_cache_result[2] else 0,
            "status": "excellent" if idx_ratio >= 99 else ("good" if idx_ratio >= 95 else "poor")
        }

        # 4. Connection statistics
        connections_query = text("""
            SELECT
                state,
                count(*) AS count
            FROM pg_stat_activity
            WHERE pid != pg_backend_pid()
            GROUP BY state
        """)
        connections_result = db.execute(connections_query).fetchall()
        stats["connections"] = {
            row[0] or "unknown": int(row[1])
            for row in connections_result
        }

        # 5. Index usage statistics
        index_usage_query = text("""
            SELECT
                relname AS tablename,
                indexrelname AS indexname,
                idx_scan AS scans,
                pg_size_pretty(pg_relation_size(indexrelid)) AS size
            FROM pg_stat_user_indexes
            WHERE schemaname = 'public'
            ORDER BY idx_scan DESC
            LIMIT 10
        """)
        index_usage_result = db.execute(index_usage_query).fetchall()
        stats["index_usage"] = [
            {
                "table": row[0],
                "index": row[1],
                "scans": int(row[2]) if row[2] else 0,
                "size": row[3]
            }
            for row in index_usage_result
        ]

        # 6. Vacuum status
        vacuum_query = text("""
            SELECT
                relname AS table_name,
                n_live_tup AS live_tuples,
                n_dead_tup AS dead_tuples,
                CASE
                    WHEN n_live_tup > 0 THEN ROUND((n_dead_tup::numeric / n_live_tup) * 100, 2)
                    ELSE 0
                END AS dead_tuple_pct,
                last_vacuum,
                last_autovacuum
            FROM pg_stat_user_tables
            WHERE schemaname = 'public'
            ORDER BY n_dead_tup DESC
        """)
        vacuum_result = db.execute(vacuum_query).fetchall()
        stats["vacuum_status"] = [
            {
                "table": row[0],
                "live_tuples": int(row[1]) if row[1] else 0,
                "dead_tuples": int(row[2]) if row[2] else 0,
                "dead_tuple_pct": float(row[3]) if row[3] is not None else 0.0,
                "last_vacuum": row[4].isoformat() if row[4] else None,
                "last_autovacuum": row[5].isoformat() if row[5] else None,
                "status": "needs_vacuum" if (row[3] and float(row[3]) > 20) else ("monitor" if (row[3] and float(row[3]) > 10) else "ok")
            }
            for row in vacuum_result
        ]

        # 7. Database size
        db_size_query = text("""
            SELECT pg_size_pretty(pg_database_size(current_database())) AS size
        """)
        db_size_result = db.execute(db_size_query).fetchone()
        stats["database_size"] = db_size_result[0] if db_size_result else "unknown"

        # 8. Long-running queries
        long_queries_query = text("""
            SELECT
                pid,
                EXTRACT(EPOCH FROM (now() - query_start))::int AS duration_seconds,
                state,
                left(query, 100) AS query_preview
            FROM pg_stat_activity
            WHERE (now() - query_start) > interval '1 second'
                AND state != 'idle'
                AND pid != pg_backend_pid()
            ORDER BY duration_seconds DESC
            LIMIT 5
        """)
        long_queries_result = db.execute(long_queries_query).fetchall()
        stats["long_running_queries"] = [
            {
                "pid": int(row[0]),
                "duration_seconds": int(row[1]),
                "state": row[2],
                "query_preview": row[3]
            }
            for row in long_queries_result
        ]

        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "statistics": stats
        }

    except Exception as e:
        logger.error(f"Database stats query failed: {e}", exc_info=True)
        return {
            "status": "error",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "error": str(e)
        }


@router.post("/v1/moderate", response_model=ModerationResponse, tags=["Moderation"])
@limiter.limit(dynamic_rate_limit)  # Tier-based rate limiting: 60/min (starter), 300/min (growth), 1000/min (pro)
async def moderate_message(
    request: Request,
    req_body: ModerationRequest,
    auth: Dict = Depends(require_api_key),
    db: Session = Depends(get_db),
) -> ModerationResponse:
    """
    Moderate a chat message using AI.

    Pipeline:
    1. Pre-filter: Check for obvious violations (spam, caps, URLs, profanity)
    2. Claude AI: If pre-filter passes, analyze with Claude for nuanced decisions
    3. Database: Log moderation event and update player history

    Args:
        request: HTTP request object
        req_body: The moderation request containing message and context
        auth: Authentication info from API key
        db: Database session

    Returns:
        ModerationResponse with action, severity, and reasoning
    """
    start_time = time.time()
    request_id = f"req_{uuid.uuid4().hex[:12]}"

    # Performance timing tracking
    timing = {
        "pre_filter_ms": 0.0,
        "rag_retrieval_ms": 0.0,
        "claude_api_ms": 0.0,
        "db_logging_ms": 0.0,
        "total_ms": 0.0,
    }

    try:
        logger.info(
            f"Moderation request from customer {auth['customer_id']}: {req_body.message[:50]}...",
            extra={"request_id": request_id, "customer_id": auth["customer_id"]},
        )

        # SECURITY: Input validation (prevent injection attacks)
        try:
            validated_player_uuid = validate_player_uuid(req_body.player_uuid)
            validated_player_name = validate_player_name(req_body.player_name) if req_body.player_name else None
            validated_message = validate_message(req_body.message)
        except ValidationError as e:
            logger.warning(
                f"Input validation failed for customer {auth['customer_id']}: {str(e)}",
                extra={"request_id": request_id, "customer_id": auth["customer_id"], "field": e.field}
            )

            # Log security event
            AuditLogger.log_security_event(
                action=AuditAction.SUSPICIOUS_ACTIVITY,
                customer_id=auth["customer_id"],
                details={
                    "validation_error": str(e),
                    "field": e.field,
                    "message_preview": req_body.message[:50] if hasattr(req_body, 'message') else None
                },
                ip_address=get_client_ip(request),
                severity="low"
            )

            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "validation_error",
                    "message": f"Invalid input: {str(e)}",
                    "field": e.field
                }
            )

        # Self-hosted builds have no usage limits — moderation runs unmetered.

        # Lookup server by identifier to get server_id and game_type
        server_id = None
        game_type = "minecraft"  # Default to Minecraft for backwards compatibility
        if req_body.server_identifier:
            from ..db.crud import get_server_by_identifier
            server = get_server_by_identifier(db, auth["customer_id"], req_body.server_identifier)
            if server:
                server_id = server.id
                game_type = server.game_type if server.game_type else "minecraft"
                logger.info(f"Resolved server {req_body.server_identifier} -> ID={server_id}, game={game_type}")
            else:
                logger.warning(f"Server identifier '{req_body.server_identifier}' not found for customer {auth['customer_id']}")

        # Get effective pre-filter configuration (with server/customer/game inheritance)
        from ..db.crud import get_effective_prefilter_config, get_customer_config
        pre_filter_config = get_effective_prefilter_config(
            db=db,
            customer_id=auth["customer_id"],
            server_id=server_id,
            game_type=game_type
        )
        tolerance_level = pre_filter_config.get("tolerance_level", "moderate")

        # Get customer config for server rules
        config = None
        try:
            config = get_customer_config(db, auth["customer_id"])
        except Exception as e:
            logger.warning(f"Could not fetch customer config (table may not exist): {e}")

        server_rules = config.server_rules if config else "Be respectful and follow server rules."

        # Phase 1: Try pre-filter first (now with game_type and tolerance_level support)
        decision = None
        if pre_filter:
            pre_filter_start = time.time()
            decision = pre_filter.check_message(
                message=req_body.message,
                config=pre_filter_config,
                game_type=game_type,
                tolerance_level=tolerance_level,
                db=db  # For URL whitelist lookup
            )
            timing["pre_filter_ms"] = (time.time() - pre_filter_start) * 1000
            if decision:
                logger.info(
                    f"Pre-filter caught message (game={game_type}, tolerance={tolerance_level})",
                    extra={"request_id": request_id}
                )
        else:
            logger.warning("PreFilter not available, skipping pre-filter check")
            timing["pre_filter_ms"] = 0.0

        if decision:
            # Pre-filter handled it - no LLM call needed
            logger.info("Message handled by pre-filter", extra={"request_id": request_id})
            cost_usd = 0.0
            filtered_pre_llm = True
            llm_model = None
        else:
            # Phase 2: Send to Claude for AI analysis
            logger.info("Sending to Claude (passed pre-filter)", extra={"request_id": request_id})

            # Build RAG context from knowledge base
            rag_context = None
            if rag_embeddings:
                try:
                    rag_start = time.time()
                    rag_context = rag_embeddings.build_rag_context(
                        db=db,
                        query=req_body.message,
                        limit=3
                    )
                    timing["rag_retrieval_ms"] = (time.time() - rag_start) * 1000
                    metrics.record("rag_retrieval_ms", timing["rag_retrieval_ms"])
                    if rag_context:
                        logger.debug(f"RAG context retrieved: {len(rag_context)} chars in {timing['rag_retrieval_ms']:.1f}ms")
                except Exception as e:
                    logger.warning(f"Failed to retrieve RAG context: {e}")
                    # Rollback the transaction to prevent "transaction aborted" errors
                    db.rollback()
                    rag_context = None

            # Get player context for Claude
            player_context = None
            if req_body.player and req_body.context:
                # Calculate total messages from violation history if available
                total_messages = 0
                if req_body.context.violation_history:
                    total_messages = len(req_body.context.violation_history)

                player_context = {
                    "total_messages": total_messages,
                    "warnings_count": req_body.context.warnings_count or 0,
                    "mutes_count": req_body.context.mutes_count or 0,
                    "kicks_count": req_body.context.kicks_count or 0,
                }

            # Call Claude (with fallback)
            if claude_client:
                try:
                    claude_start = time.time()
                    decision = claude_client.moderate_message(
                        message=req_body.message,
                        server_rules=server_rules,
                        player_context=player_context,
                        rag_context=rag_context,
                    )
                    timing["claude_api_ms"] = (time.time() - claude_start) * 1000
                    cost_usd = decision.get("cost_usd", 0.0)
                    llm_model = claude_client.model
                    filtered_pre_llm = False
                except Exception as e:
                    logger.error(f"Claude API error: {e}. Using fallback.", extra={"request_id": request_id})
                    # Fallback to safe default
                    decision = {
                        "action": "none",
                        "category": "clean",
                        "severity": 1,
                        "confidence": 0.5,
                        "reasoning": "AI unavailable - fallback to allow",
                    }
                    cost_usd = 0.0
                    llm_model = "fallback"
                    filtered_pre_llm = False
            else:
                # Claude not initialized - use fallback
                logger.warning("Claude not initialized. Using fallback.", extra={"request_id": request_id})
                decision = {
                    "action": "none",
                    "category": "clean",
                    "severity": 1,
                    "confidence": 0.5,
                    "reasoning": "AI not configured - fallback to allow",
                }
                cost_usd = 0.0
                llm_model = "fallback"
                filtered_pre_llm = False

        # Calculate processing time
        processing_time_ms = int((time.time() - start_time) * 1000)

        # Record metrics (B3.4)
        metrics.record("response_time_ms", processing_time_ms)

        if filtered_pre_llm:
            metrics.record("pre_filter_rate", 1.0)
        else:
            metrics.record("pre_filter_rate", 0.0)

        if not filtered_pre_llm and cost_usd > 0:
            metrics.record("claude_cost_usd", cost_usd)

        # Apply escalation logic based on player history
        if decision["action"] not in ["none", "ban"] and req_body.player:
            try:
                # Get player history for escalation (may be None for new players)
                player_history = get_player_history(
                    db=db,
                    customer_id=auth["customer_id"],
                    player_uuid=req_body.player.uuid,
                )

                # If player has history, apply escalation
                if player_history:
                    violations = player_history.total_violations
                    original_action = decision["action"]

                    if violations >= 10:
                        # 10+ violations: Always ban
                        decision["action"] = "ban"
                        decision["reasoning"] += f" (Escalated: {violations} previous violations)"
                        logger.info(f"Action escalated from {original_action} to ban due to {violations} violations")
                    elif violations >= 5:
                        # 5-9 violations: Escalate to kick
                        if decision["action"] in ["warn", "mute"]:
                            decision["action"] = "kick"
                            decision["reasoning"] += f" (Escalated: {violations} previous violations)"
                            logger.info(f"Action escalated from {original_action} to kick due to {violations} violations")
                    elif violations >= 3:
                        # 3-4 violations: Escalate to mute
                        if decision["action"] == "warn":
                            decision["action"] = "mute"
                            decision["reasoning"] += f" (Escalated: {violations} previous violations)"
                            logger.info(f"Action escalated from {original_action} to mute due to {violations} violations")

                    # Special handling for hate speech - immediate escalation
                    if decision.get("category") == "hate_speech" and violations >= 1:
                        # Second hate speech offense = ban
                        decision["action"] = "ban"
                        decision["reasoning"] = "Repeat hate speech violation - permanent ban"
                        logger.info(f"Hate speech repeat offense - escalated to ban")

            except Exception as e:
                logger.warning(f"Failed to apply escalation logic: {e}")
                # Continue without escalation if it fails

        # Build response
        message_to_player = None
        should_cancel = False

        if decision["action"] != "none":
            should_cancel = True
            action_messages = {
                "warn": "Warning: Your message may violate server rules. Please keep chat respectful.",
                "mute": "You have been muted for violating server rules.",
                "kick": "You have been kicked for violating server rules.",
                "ban": "You have been banned for severe rule violations.",
            }
            message_to_player = action_messages.get(decision["action"])

        response = ModerationResponse(
            action=decision["action"],
            category=decision.get("category"),
            severity=decision["severity"],
            confidence=round(decision["confidence"], 2),
            reasoning=decision["reasoning"],
            message_to_player=message_to_player,
            should_cancel_message=should_cancel,
            metadata=ModerationMetadata(
                filtered_pre_llm=filtered_pre_llm,
                llm_model=llm_model,
                processing_time_ms=processing_time_ms,
                request_id=request_id,
            ),
        )

        logger.info(
            f"Moderation response: action={decision['action']}, "
            f"severity={decision['severity']}, confidence={decision['confidence']:.2f}, "
            f"filtered_pre_llm={filtered_pre_llm}, cost=${cost_usd:.6f}",
            extra={
                "request_id": request_id,
                "customer_id": auth["customer_id"],
                "action": decision["action"],
            },
        )

        # Log moderation event to database (non-blocking)
        db_logging_start = time.time()
        db_operations_successful = False
        try:
            # Start a fresh transaction for database operations
            db.rollback()  # Clear any failed transaction state from earlier errors

            # Parse timestamp from request
            try:
                message_timestamp = datetime.fromisoformat(
                    req_body.timestamp.replace("Z", "+00:00")
                )
            except Exception:
                message_timestamp = datetime.utcnow()

            # Get or create server for multi-server support
            server = None
            server_fk_id = None
            if auth.get("user_id"):  # SaaS users with multi-server support
                from src.db.crud import get_or_create_server_for_user
                from src.db.models import ServerStatus

                server = get_or_create_server_for_user(
                    db=db,
                    user_id=auth["user_id"],
                    server_identifier=req_body.server_identifier,
                    game_type="minecraft"  # TODO: Detect from API key or request metadata
                )
                server_fk_id = server.id

                # Update server last_ping and status
                server.last_ping = datetime.utcnow()
                server.status = ServerStatus.online
                db.commit()

            # Create moderation log
            mod_log = create_moderation_log(
                db=db,
                customer_id=auth["customer_id"],
                server_fk_id=server_fk_id,
                player_uuid=req_body.player.uuid,
                player_name=req_body.player.name,
                message=req_body.message,
                recommended_action=decision["action"],
                final_action=decision["action"],
                ai_category=decision.get("category"),
                ai_severity=decision["severity"],
                ai_confidence=decision["confidence"],
                ai_reasoning=decision["reasoning"],
                filtered_pre_llm=filtered_pre_llm,
                llm_cost_usd=cost_usd,
                processing_time_ms=processing_time_ms,
            )

            # Check if manual review is needed based on customer config
            if config and config.escalation_enabled and not filtered_pre_llm:
                # Determine if manual review is required
                needs_review = False
                review_reason = None

                # Severe actions always need review
                if decision["action"] in ["kick", "ban"]:
                    needs_review = True
                    review_reason = f"Severe action recommended: {decision['action']}"
                    logger.info(f"Manual review triggered: Severe action ({decision['action']})", extra={"request_id": request_id})

                # Low confidence decisions need review
                elif decision["confidence"] < float(config.confidence_threshold):
                    needs_review = True
                    review_reason = f"Low confidence: {decision['confidence']:.2f} < {config.confidence_threshold}"
                    logger.info(f"Manual review triggered: Low confidence ({decision['confidence']:.2f})", extra={"request_id": request_id})

                # Create manual review if needed
                if needs_review:
                    try:
                        # Update moderation log to mark it for review
                        mod_log.manual_review_required = True
                        mod_log.manual_review_status = 'pending'
                        db.commit()

                        # Create manual review entry
                        create_manual_review(
                            db=db,
                            customer_id=auth["customer_id"],
                            log_id=mod_log.id,
                            assigned_to=None  # No assignment yet
                        )
                        logger.info(f"Manual review created for log {mod_log.id}: {review_reason}", extra={"request_id": request_id})
                    except Exception as e:
                        logger.error(f"Failed to create manual review: {e}", exc_info=True)

            # Update player history
            update_player_history(
                db=db,
                customer_id=auth["customer_id"],
                server_fk_id=server_fk_id,
                player_uuid=req_body.player.uuid,
                player_name=req_body.player.name,
                action=decision["action"],
            )

            # Mark operations as successful
            db_operations_successful = True
            timing["db_logging_ms"] = (time.time() - db_logging_start) * 1000
            logger.debug(f"Moderation event logged to database: {request_id}")

            # ========================================
            # WEBSOCKET: Real-time streaming to dashboard
            # ========================================
            if server_fk_id:
                try:
                    # Build chat message event
                    chat_event = EventBuilder.chat_message(
                        player_uuid=req_body.player.uuid,
                        player_name=req_body.player.name,
                        message=req_body.message,
                        server_id=server_fk_id
                    )

                    # Build moderation result event
                    moderation_event = EventBuilder.moderation_result(
                        log_id=mod_log.id,
                        player_uuid=req_body.player.uuid,
                        player_name=req_body.player.name,
                        message=req_body.message,
                        action=decision["action"],
                        category=decision.get("category"),
                        severity=decision["severity"],
                        confidence=decision["confidence"],
                        reasoning=decision["reasoning"],
                        filtered_pre_llm=filtered_pre_llm,
                        needs_review=mod_log.manual_review_required if hasattr(mod_log, 'manual_review_required') else False
                    )

                    # Publish both events to server subscribers (non-blocking)
                    asyncio.create_task(
                        publish_event(server_fk_id, EventType.CHAT_MESSAGE, chat_event)
                    )
                    asyncio.create_task(
                        publish_event(server_fk_id, EventType.MODERATION_RESULT, moderation_event)
                    )

                    logger.debug(f"WebSocket events published for server {server_fk_id}")
                except Exception as ws_error:
                    # Don't fail the request if WebSocket publishing fails
                    logger.warning(f"Failed to publish WebSocket events: {ws_error}")
        except Exception as e:
            # Don't fail the API request if logging fails
            timing["db_logging_ms"] = (time.time() - db_logging_start) * 1000
            logger.error(f"Failed to log moderation event to database: {e}", exc_info=True)
        finally:
            # Ensure proper transaction cleanup
            if not db_operations_successful:
                try:
                    db.rollback()
                    logger.debug(f"Transaction rolled back for request {request_id}")
                except Exception as rollback_error:
                    logger.critical(
                        f"Database rollback failed: {rollback_error}",
                        exc_info=True,
                        extra={"request_id": request_id, "customer_id": auth.get('customer_id')}
                    )

        # Track usage (non-blocking)
        try:
            increment_usage(
                db=db,
                customer_id=auth["customer_id"],
                messages_analyzed=1,
                filtered_pre_llm=filtered_pre_llm,
                llm_cost=Decimal(str(cost_usd)),
            )
            logger.debug(f"Usage incremented for customer {auth['customer_id']}")
        except Exception as e:
            # Don't fail the API request if usage tracking fails
            logger.error(f"Failed to track usage: {e}", exc_info=True)
            # Clear failed transaction state
            try:
                db.rollback()
            except Exception as rollback_error:
                logger.critical(
                    f"Database rollback failed after usage tracking error: {rollback_error}",
                    exc_info=True,
                    extra={"request_id": request_id, "customer_id": auth.get('customer_id')}
                )

        # Track usage for subscription-based users (self-host: no overage billing)
        if auth.get("user_id") and auth.get("subscription_id"):
            try:
                # Update usage tracking for subscription users
                # Find or create usage tracking for current billing period
                subscription = db.query(Subscription).filter(
                    Subscription.id == auth["subscription_id"]
                ).first()

                if subscription and subscription.current_period_start and subscription.current_period_end:
                    usage = db.query(UserUsageTracking).filter(
                        UserUsageTracking.subscription_id == subscription.id,
                        UserUsageTracking.period_start == subscription.current_period_start,
                        UserUsageTracking.period_end == subscription.current_period_end
                    ).first()

                    if not usage:
                        # Create usage tracking for this period
                        usage = UserUsageTracking(
                            user_id=auth["user_id"],
                            subscription_id=subscription.id,
                            period_start=subscription.current_period_start,
                            period_end=subscription.current_period_end,
                            messages_processed=1
                        )
                        db.add(usage)
                        db.commit()
                        logger.debug(f"Created usage tracking for subscription {subscription.id}")
                    else:
                        # Increment usage count
                        usage.messages_processed += 1
                        db.commit()
                        logger.debug(f"Incremented usage for subscription {subscription.id}: {usage.messages_processed} messages")

                # Self-host: unlimited usage, no overage billing performed.

            except Exception as e:
                # Don't fail the API request if usage tracking fails
                logger.error(f"Failed to track subscription usage: {e}", exc_info=True)
                # Clear failed transaction state
                try:
                    db.rollback()
                except Exception as rollback_error:
                    logger.critical(
                        f"Database rollback failed after overage billing error: {rollback_error}",
                        exc_info=True,
                        extra={"request_id": request_id, "user_id": auth.get('user_id')}
                    )

        # Calculate total time and log performance breakdown
        timing["total_ms"] = (time.time() - start_time) * 1000

        # Log detailed timing breakdown at INFO level
        logger.info(
            f"Performance timing breakdown - Total: {timing['total_ms']:.1f}ms | "
            f"Pre-filter: {timing['pre_filter_ms']:.1f}ms | "
            f"RAG: {timing['rag_retrieval_ms']:.1f}ms | "
            f"Claude: {timing['claude_api_ms']:.1f}ms | "
            f"DB: {timing['db_logging_ms']:.1f}ms",
            extra={
                "request_id": request_id,
                "customer_id": auth["customer_id"],
                "timing": timing,
            },
        )

        # Add performance timing headers to HTTP response
        # TEMPORARILY DISABLED - http_response parameter removed due to slowapi conflict
        # http_response.headers["X-Response-Time"] = f"{timing['total_ms']:.1f}ms"
        # http_response.headers["X-Timing-Pre-Filter"] = f"{timing['pre_filter_ms']:.1f}ms"
        # http_response.headers["X-Timing-RAG"] = f"{timing['rag_retrieval_ms']:.1f}ms"
        # http_response.headers["X-Timing-Claude"] = f"{timing['claude_api_ms']:.1f}ms"
        # http_response.headers["X-Timing-DB"] = f"{timing['db_logging_ms']:.1f}ms"
        # http_response.headers["X-Request-ID"] = request_id

    except Exception as e:
        # Log the error with full context
        logger.error(
            f"Unexpected error in moderate_message: {str(e)}",
            exc_info=True,
            extra={"request_id": request_id, "customer_id": auth.get('customer_id')}
        )
        # Return a safe fallback response
        return ModerationResponse(
            action="none",
            category="error",
            severity=1,
            confidence=0.0,
            reasoning="An internal error occurred. Message allowed as fallback.",
            message_to_player=None,
            should_cancel_message=False,
            metadata=ModerationMetadata(
                filtered_pre_llm=False,
                llm_model="error-fallback",
                processing_time_ms=int((time.time() - start_time) * 1000),
                request_id=request_id,
            ),
        )

    return response


@router.get("/v1/metrics", tags=["Metrics"])
async def get_metrics() -> dict:
    """
    Get system performance metrics.

    Returns statistics for the last 5 minutes including:
    - Response time (p50, p95, p99)
    - Pre-filter effectiveness rate
    - Claude API costs
    - RAG retrieval performance

    Returns:
        dict with metric statistics
    """
    return {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "window_seconds": 300,
        "metrics": {
            "response_time_ms": metrics.get_stats("response_time_ms"),
            "pre_filter_rate": metrics.get_stats("pre_filter_rate"),
            "claude_cost_usd": metrics.get_stats("claude_cost_usd"),
            "rag_retrieval_ms": metrics.get_stats("rag_retrieval_ms"),
        },
    }


@router.post("/v1/metrics", tags=["Metrics"], status_code=202)
async def post_metrics(
    request: Request,
    auth: Dict = Depends(require_api_key)
) -> dict:
    """
    Accept plugin metrics from Minecraft servers.

    Plugins periodically send performance and usage metrics.
    This endpoint accepts and logs them for future analytics.

    Returns:
        Acknowledgment response
    """
    try:
        # Parse metrics payload
        payload = await request.json()
        customer_id = auth.get("customer_id")

        # Log metrics for debugging (will implement proper storage later)
        logger.info(
            f"Plugin metrics received from customer {customer_id}: "
            f"uptime={payload.get('uptime_seconds')}s, "
            f"total_messages={payload.get('total_messages')}, "
            f"filtered_pre_llm={payload.get('filtered_pre_llm')}",
            extra={"customer_id": customer_id, "metrics": payload}
        )

        return {
            "status": "accepted",
            "message": "Metrics received successfully"
        }
    except Exception as e:
        logger.error(f"Failed to process plugin metrics: {e}", exc_info=True)
        # Return success anyway - don't break plugin functionality
        return {
            "status": "accepted",
            "message": "Metrics received (processing failed)"
        }
