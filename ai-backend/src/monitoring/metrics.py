"""
Prometheus Metrics Module
Version: 1.0.0
Created: 2025-11-07

Comprehensive metrics collection for production monitoring.
Tracks API performance, database health, Claude API usage, and system health.
"""

from prometheus_client import Counter, Histogram, Gauge, Info
import time
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# APPLICATION INFO
# ============================================================================

app_info = Info('wardian_app', 'Wardian API application information')
app_info.info({
    'version': '0.1.1',
    'name': 'Wardian API',
    'environment': 'production'
})

# ============================================================================
# HTTP REQUEST METRICS
# ============================================================================

# Request counter by endpoint, method, and status
http_requests_total = Counter(
    'wardian_http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status_code']
)

# Request duration histogram
http_request_duration_seconds = Histogram(
    'wardian_http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint'],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0)
)

# Request size
http_request_size_bytes = Histogram(
    'wardian_http_request_size_bytes',
    'HTTP request size in bytes',
    ['method', 'endpoint'],
    buckets=(100, 1000, 10000, 100000, 1000000, 10000000)
)

# Response size
http_response_size_bytes = Histogram(
    'wardian_http_response_size_bytes',
    'HTTP response size in bytes',
    ['method', 'endpoint'],
    buckets=(100, 1000, 10000, 100000, 1000000, 10000000)
)

# Active requests
http_requests_in_progress = Gauge(
    'wardian_http_requests_in_progress',
    'Number of HTTP requests currently being processed',
    ['method', 'endpoint']
)

# ============================================================================
# DATABASE METRICS
# ============================================================================

# Database connection pool utilization
db_pool_connections_total = Gauge(
    'wardian_db_pool_connections_total',
    'Total number of database connections in the pool'
)

db_pool_connections_in_use = Gauge(
    'wardian_db_pool_connections_in_use',
    'Number of database connections currently in use'
)

db_pool_connections_available = Gauge(
    'wardian_db_pool_connections_available',
    'Number of available database connections'
)

db_pool_utilization_percent = Gauge(
    'wardian_db_pool_utilization_percent',
    'Database connection pool utilization percentage'
)

# Database query metrics
db_query_duration_seconds = Histogram(
    'wardian_db_query_duration_seconds',
    'Database query duration in seconds',
    ['query_type'],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)
)

db_queries_total = Counter(
    'wardian_db_queries_total',
    'Total number of database queries',
    ['query_type', 'status']
)

db_query_errors_total = Counter(
    'wardian_db_query_errors_total',
    'Total number of database query errors',
    ['error_type']
)

# ============================================================================
# CLAUDE API METRICS
# ============================================================================

# Claude API calls
claude_api_calls_total = Counter(
    'wardian_claude_api_calls_total',
    'Total number of Claude API calls',
    ['status']  # success, failure, circuit_open
)

claude_api_duration_seconds = Histogram(
    'wardian_claude_api_duration_seconds',
    'Claude API call duration in seconds',
    buckets=(0.1, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 15.0, 30.0)
)

claude_api_tokens_used = Counter(
    'wardian_claude_api_tokens_used_total',
    'Total number of Claude API tokens used',
    ['token_type']  # input, output
)

# Circuit breaker metrics
circuit_breaker_state = Gauge(
    'wardian_circuit_breaker_state',
    'Circuit breaker state (0=closed, 1=open)',
    ['service']
)

circuit_breaker_trips_total = Counter(
    'wardian_circuit_breaker_trips_total',
    'Total number of circuit breaker trips',
    ['service']
)

fallback_activations_total = Counter(
    'wardian_fallback_activations_total',
    'Total number of fallback activations',
    ['service']
)

# ============================================================================
# MODERATION METRICS
# ============================================================================

# Moderation requests
moderation_requests_total = Counter(
    'wardian_moderation_requests_total',
    'Total number of moderation requests',
    ['action']  # none, warn, kick, mute, ban
)

moderation_violations_total = Counter(
    'wardian_moderation_violations_total',
    'Total number of detected violations',
    ['category', 'severity']
)

moderation_false_positives_total = Counter(
    'wardian_moderation_false_positives_total',
    'Total number of false positive detections (from manual review)'
)

# Pre-filter metrics
prefilter_blocks_total = Counter(
    'wardian_prefilter_blocks_total',
    'Total number of messages blocked by pre-filter',
    ['filter_type']  # profanity, spam, url, caps
)

# ============================================================================
# ACTION QUEUE METRICS
# ============================================================================

# Pending actions
pending_actions_total = Gauge(
    'wardian_pending_actions_total',
    'Total number of pending actions',
    ['action_type']  # ban, kick, mute, warn, unban, unmute
)

pending_actions_age_seconds = Histogram(
    'wardian_pending_actions_age_seconds',
    'Age of pending actions in seconds',
    ['action_type'],
    buckets=(1, 5, 10, 30, 60, 300, 600, 1800, 3600)
)

actions_executed_total = Counter(
    'wardian_actions_executed_total',
    'Total number of actions executed',
    ['action_type', 'status']  # completed, failed
)

action_retry_count = Histogram(
    'wardian_action_retry_count',
    'Number of retries per action',
    ['action_type'],
    buckets=(0, 1, 2, 3, 4, 5)
)

# ============================================================================
# PLAYER METRICS
# ============================================================================

# Active bans
active_bans_total = Gauge(
    'wardian_active_bans_total',
    'Total number of active bans'
)

# Active mutes
active_mutes_total = Gauge(
    'wardian_active_mutes_total',
    'Total number of active mutes'
)

# Player violations by UUID
player_violations_total = Counter(
    'wardian_player_violations_total',
    'Total number of violations per player',
    ['player_uuid']
)

# ============================================================================
# SYSTEM HEALTH METRICS
# ============================================================================

# Application uptime
app_uptime_seconds = Gauge(
    'wardian_app_uptime_seconds',
    'Application uptime in seconds'
)

# Error rates
errors_total = Counter(
    'wardian_errors_total',
    'Total number of errors',
    ['error_type', 'endpoint']
)

timeouts_total = Counter(
    'wardian_timeouts_total',
    'Total number of request timeouts',
    ['endpoint']
)

# Server health
server_health_status = Gauge(
    'wardian_server_health_status',
    'Server health status (0=unhealthy, 1=healthy)',
    ['server_id']
)

server_last_ping_seconds = Gauge(
    'wardian_server_last_ping_seconds',
    'Seconds since last server ping',
    ['server_id', 'server_name']
)

# ============================================================================
# CUSTOM BUSINESS METRICS
# ============================================================================

# Customer subscriptions
active_subscriptions_total = Gauge(
    'wardian_active_subscriptions_total',
    'Total number of active subscriptions',
    ['tier']
)

# API usage
api_usage_messages_total = Counter(
    'wardian_api_usage_messages_total',
    'Total number of messages processed',
    ['customer_id']
)

api_usage_quota_remaining = Gauge(
    'wardian_api_usage_quota_remaining',
    'Remaining API quota for the current period',
    ['customer_id']
)

# Manual reviews
manual_reviews_pending = Gauge(
    'wardian_manual_reviews_pending',
    'Number of manual reviews pending'
)

manual_reviews_completed_total = Counter(
    'wardian_manual_reviews_completed_total',
    'Total number of manual reviews completed',
    ['decision']  # approve, reject, customize
)

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def track_request(method: str, endpoint: str, status_code: int, duration: float):
    """Track HTTP request metrics."""
    http_requests_total.labels(
        method=method,
        endpoint=endpoint,
        status_code=status_code
    ).inc()

    http_request_duration_seconds.labels(
        method=method,
        endpoint=endpoint
    ).observe(duration)


def track_db_query(query_type: str, duration: float, success: bool = True):
    """Track database query metrics."""
    status = 'success' if success else 'error'
    db_queries_total.labels(query_type=query_type, status=status).inc()
    db_query_duration_seconds.labels(query_type=query_type).observe(duration)


def track_claude_call(duration: float, success: bool = True, tokens: dict = None):
    """Track Claude API call metrics."""
    status = 'success' if success else 'failure'
    claude_api_calls_total.labels(status=status).inc()
    claude_api_duration_seconds.observe(duration)

    if tokens:
        if 'input' in tokens:
            claude_api_tokens_used.labels(token_type='input').inc(tokens['input'])
        if 'output' in tokens:
            claude_api_tokens_used.labels(token_type='output').inc(tokens['output'])


def track_moderation(action: str, categories: list = None, severity: int = None):
    """Track moderation metrics."""
    moderation_requests_total.labels(action=action).inc()

    if categories and severity:
        for category in categories:
            moderation_violations_total.labels(
                category=category,
                severity=str(severity)
            ).inc()


def update_pool_metrics(pool_size: int, checked_out: int, overflow: int):
    """Update database pool metrics."""
    db_pool_connections_total.set(pool_size + overflow)
    db_pool_connections_in_use.set(checked_out)
    db_pool_connections_available.set((pool_size + overflow) - checked_out)

    utilization = (checked_out / (pool_size + overflow)) * 100 if (pool_size + overflow) > 0 else 0
    db_pool_utilization_percent.set(utilization)


# Initialize uptime tracking
_app_start_time = time.time()

def update_uptime():
    """Update application uptime metric."""
    uptime = time.time() - _app_start_time
    app_uptime_seconds.set(uptime)


def track_usage_limit_rejection(customer_id: int = None, tier: str = "unknown", limit_type: str = "monthly"):
    """Track when a customer hits their usage limit."""
    logger.info(f"Usage limit rejection: customer_id={customer_id}, tier={tier}, limit_type={limit_type}")


logger.info("Prometheus metrics initialized successfully")
