-- ============================================================================
-- AI MODERATOR DASHBOARD - ANALYTICS QUERIES
-- ============================================================================
-- Purpose: SQL queries for dashboard analytics and reporting
-- Created: 2025-10-25
-- Version: 1.0.0
--
-- This file contains optimized SQL queries for the dashboard API endpoints.
-- All queries are designed to work with the composite indexes created in
-- optimize_queries.sql for maximum performance.
-- ============================================================================

-- ============================================================================
-- 1. OVERVIEW STATISTICS
-- ============================================================================
-- Purpose: Get summary statistics for dashboard cards
-- Used by: GET /api/dashboard/overview
-- Performance: <10ms with proper indexes

-- Current period stats (24h, 7d, 30d, 90d)
-- Example usage: Replace $1 with customer_id, $2 with interval (e.g., '24 hours')
WITH period_stats AS (
    SELECT
        COUNT(*) as total_messages,
        COUNT(*) FILTER (WHERE pre_filtered = true) as filtered_messages,
        COUNT(*) FILTER (WHERE final_action != 'none') as actions_taken,
        COUNT(DISTINCT player_uuid) as unique_players,
        AVG(response_time_ms) as avg_response_time_ms,
        AVG(CASE WHEN pre_filtered = true THEN 1.0 ELSE 0.0 END) as pre_filter_rate
    FROM moderation_logs
    WHERE customer_id = $1
      AND timestamp >= NOW() - $2::INTERVAL
),
action_breakdown AS (
    SELECT
        final_action,
        COUNT(*) as count
    FROM moderation_logs
    WHERE customer_id = $1
      AND timestamp >= NOW() - $2::INTERVAL
      AND final_action != 'none'
    GROUP BY final_action
),
previous_period AS (
    SELECT
        COUNT(*) as prev_total_messages,
        COUNT(*) FILTER (WHERE final_action != 'none') as prev_actions_taken
    FROM moderation_logs
    WHERE customer_id = $1
      AND timestamp >= NOW() - ($2::INTERVAL * 2)
      AND timestamp < NOW() - $2::INTERVAL
)
SELECT
    ps.total_messages,
    ps.filtered_messages,
    ps.actions_taken,
    ps.unique_players,
    ROUND(ps.avg_response_time_ms::NUMERIC, 0) as avg_response_time_ms,
    ROUND(ps.pre_filter_rate::NUMERIC, 3) as pre_filter_rate,
    json_object_agg(ab.final_action, ab.count) as action_breakdown,
    CASE
        WHEN pp.prev_total_messages > 0
        THEN ROUND(((ps.total_messages - pp.prev_total_messages)::NUMERIC / pp.prev_total_messages * 100), 0)
        ELSE 0
    END as messages_trend_pct,
    CASE
        WHEN pp.prev_actions_taken > 0
        THEN ROUND(((ps.actions_taken - pp.prev_actions_taken)::NUMERIC / pp.prev_actions_taken * 100), 0)
        ELSE 0
    END as actions_trend_pct
FROM period_stats ps
CROSS JOIN previous_period pp
LEFT JOIN action_breakdown ab ON true
GROUP BY ps.total_messages, ps.filtered_messages, ps.actions_taken,
         ps.unique_players, ps.avg_response_time_ms, ps.pre_filter_rate,
         pp.prev_total_messages, pp.prev_actions_taken;


-- ============================================================================
-- 2. RECENT MODERATION LOGS
-- ============================================================================
-- Purpose: Get paginated list of recent moderation actions with filtering
-- Used by: GET /api/dashboard/recent-logs
-- Performance: <20ms with pagination

-- Basic query structure (will be built dynamically in Python)
SELECT
    id,
    timestamp,
    player_uuid,
    player_name,
    message,
    final_action,
    confidence,
    reasoning,
    pre_filtered,
    response_time_ms
FROM moderation_logs
WHERE customer_id = $1
  -- Optional filters (added dynamically):
  -- AND final_action = $filter (if filter != 'all')
  -- AND player_uuid = $player_uuid (if provided)
  -- AND timestamp >= $start_date (if provided)
  -- AND timestamp <= $end_date (if provided)
ORDER BY timestamp DESC
LIMIT $limit OFFSET $offset;

-- Count query for pagination (same filters)
SELECT COUNT(*) as total
FROM moderation_logs
WHERE customer_id = $1;
  -- Same optional filters as above


-- ============================================================================
-- 3. TIME-SERIES ANALYTICS
-- ============================================================================
-- Purpose: Get time-series data for charts (messages, actions, players over time)
-- Used by: GET /api/dashboard/analytics
-- Performance: <50ms for 90 days of data

-- Hourly aggregation (for 24h period)
SELECT
    date_trunc('hour', timestamp) as time_bucket,
    COUNT(*) as messages,
    COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') as violations,
    COUNT(*) FILTER (WHERE final_action != 'none') as actions,
    COUNT(DISTINCT player_uuid) as unique_players,
    ROUND(AVG(response_time_ms)::NUMERIC, 0) as avg_response_time_ms,
    ROUND(AVG(confidence)::NUMERIC, 3) as avg_confidence
FROM moderation_logs
WHERE customer_id = $1
  AND timestamp >= NOW() - '24 hours'::INTERVAL
GROUP BY date_trunc('hour', timestamp)
ORDER BY time_bucket;

-- Daily aggregation (for 7d, 30d, 90d periods)
SELECT
    date_trunc('day', timestamp) as time_bucket,
    COUNT(*) as messages,
    COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') as violations,
    COUNT(*) FILTER (WHERE final_action != 'none') as actions,
    COUNT(DISTINCT player_uuid) as unique_players,
    ROUND(AVG(response_time_ms)::NUMERIC, 0) as avg_response_time_ms,
    ROUND(AVG(confidence)::NUMERIC, 3) as avg_confidence
FROM moderation_logs
WHERE customer_id = $1
  AND timestamp >= NOW() - $2::INTERVAL  -- '7 days', '30 days', '90 days'
GROUP BY date_trunc('day', timestamp)
ORDER BY time_bucket;

-- Weekly aggregation (for longer periods)
SELECT
    date_trunc('week', timestamp) as time_bucket,
    COUNT(*) as messages,
    COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') as violations,
    COUNT(*) FILTER (WHERE final_action != 'none') as actions,
    COUNT(DISTINCT player_uuid) as unique_players,
    ROUND(AVG(response_time_ms)::NUMERIC, 0) as avg_response_time_ms,
    ROUND(AVG(confidence)::NUMERIC, 3) as avg_confidence
FROM moderation_logs
WHERE customer_id = $1
  AND timestamp >= NOW() - $2::INTERVAL
GROUP BY date_trunc('week', timestamp)
ORDER BY time_bucket;


-- ============================================================================
-- 4. ACTION DISTRIBUTION
-- ============================================================================
-- Purpose: Get breakdown of moderation actions taken
-- Used by: Dashboard charts and analytics page
-- Performance: <5ms

SELECT
    final_action,
    COUNT(*) as count,
    ROUND((COUNT(*)::NUMERIC / SUM(COUNT(*)) OVER ()) * 100, 2) as percentage
FROM moderation_logs
WHERE customer_id = $1
  AND timestamp >= NOW() - $2::INTERVAL
  AND final_action != 'none'
GROUP BY final_action
ORDER BY count DESC;


-- ============================================================================
-- 5. TOP VIOLATORS
-- ============================================================================
-- Purpose: Get players with most violations
-- Used by: Analytics page - top violators chart
-- Performance: <10ms

SELECT
    player_uuid,
    player_name,
    COUNT(*) as total_messages,
    COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') as violations,
    COUNT(*) FILTER (WHERE final_action != 'none') as actions_received,
    ROUND((COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none'))::NUMERIC / NULLIF(COUNT(*), 0) * 100, 2) as violation_rate_pct,
    MAX(timestamp) as last_violation
FROM moderation_logs
WHERE customer_id = $1
  AND timestamp >= NOW() - $2::INTERVAL
GROUP BY player_uuid, player_name
HAVING COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') > 0
ORDER BY violations DESC
LIMIT $3;  -- Default 10


-- ============================================================================
-- 6. PLAYER PROFILE
-- ============================================================================
-- Purpose: Get detailed statistics for individual player
-- Used by: GET /api/dashboard/player/{uuid}
-- Performance: <15ms

-- Player statistics
SELECT
    player_uuid,
    player_name,
    COUNT(*) as total_messages,
    COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') as violations,
    COUNT(*) FILTER (WHERE final_action != 'none') as actions_received,
    MIN(timestamp) as first_seen,
    MAX(timestamp) as last_seen,
    ROUND((COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none'))::NUMERIC / NULLIF(COUNT(*), 0), 4) as violation_rate,
    ROUND(AVG(confidence)::NUMERIC, 3) as avg_confidence
FROM moderation_logs
WHERE customer_id = $1
  AND player_uuid = $2
GROUP BY player_uuid, player_name;

-- Player action breakdown
SELECT
    final_action,
    COUNT(*) as count
FROM moderation_logs
WHERE customer_id = $1
  AND player_uuid = $2
  AND final_action != 'none'
GROUP BY final_action
ORDER BY count DESC;

-- Recent violations (last 10)
SELECT
    timestamp,
    message,
    final_action,
    confidence,
    reasoning
FROM moderation_logs
WHERE customer_id = $1
  AND player_uuid = $2
  AND final_action != 'none'
ORDER BY timestamp DESC
LIMIT 10;

-- Player activity over time (last 30 days)
SELECT
    date_trunc('day', timestamp) as date,
    COUNT(*) as messages,
    COUNT(*) FILTER (WHERE final_action != 'none') as violations
FROM moderation_logs
WHERE customer_id = $1
  AND player_uuid = $2
  AND timestamp >= NOW() - '30 days'::INTERVAL
GROUP BY date_trunc('day', timestamp)
ORDER BY date;


-- ============================================================================
-- 7. USAGE STATISTICS
-- ============================================================================
-- Purpose: Get API usage and billing information
-- Used by: GET /api/dashboard/usage
-- Performance: <5ms

-- Current month usage
SELECT
    period,
    total_requests,
    total_cost_usd,
    claude_api_calls,
    openai_api_calls,
    avg_response_time_ms
FROM usage_tracking
WHERE customer_id = $1
  AND period = $2  -- Format: 'YYYY-MM'
ORDER BY period DESC;

-- Usage history (last 6 months)
SELECT
    period,
    total_requests,
    total_cost_usd,
    claude_api_calls,
    openai_api_calls,
    avg_response_time_ms
FROM usage_tracking
WHERE customer_id = $1
ORDER BY period DESC
LIMIT 6;

-- Rate limit current usage (requires separate tracking)
-- This would typically come from Redis or in-memory rate limiter


-- ============================================================================
-- 8. PRE-FILTER EFFECTIVENESS
-- ============================================================================
-- Purpose: Analyze pre-filter performance and effectiveness
-- Used by: Analytics page
-- Performance: <10ms

WITH filter_stats AS (
    SELECT
        date_trunc('day', timestamp) as date,
        COUNT(*) as total_messages,
        COUNT(*) FILTER (WHERE pre_filtered = true) as pre_filtered_count,
        COUNT(*) FILTER (WHERE pre_filtered = false) as llm_sent_count
    FROM moderation_logs
    WHERE customer_id = $1
      AND timestamp >= NOW() - $2::INTERVAL
    GROUP BY date_trunc('day', timestamp)
)
SELECT
    date,
    total_messages,
    pre_filtered_count,
    llm_sent_count,
    ROUND((pre_filtered_count::NUMERIC / NULLIF(total_messages, 0)) * 100, 2) as pre_filter_rate_pct
FROM filter_stats
ORDER BY date;


-- ============================================================================
-- 9. RESPONSE TIME TRENDS
-- ============================================================================
-- Purpose: Track API response time performance over time
-- Used by: Analytics page - performance monitoring
-- Performance: <15ms

SELECT
    date_trunc($3, timestamp) as time_bucket,  -- 'hour', 'day', 'week'
    ROUND(AVG(response_time_ms)::NUMERIC, 0) as avg_response_time,
    ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY response_time_ms)::NUMERIC, 0) as p50_response_time,
    ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY response_time_ms)::NUMERIC, 0) as p95_response_time,
    ROUND(PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY response_time_ms)::NUMERIC, 0) as p99_response_time,
    MIN(response_time_ms) as min_response_time,
    MAX(response_time_ms) as max_response_time,
    COUNT(*) as request_count
FROM moderation_logs
WHERE customer_id = $1
  AND timestamp >= NOW() - $2::INTERVAL
GROUP BY date_trunc($3, timestamp)
ORDER BY time_bucket;


-- ============================================================================
-- 10. CUSTOMER CONFIGURATION
-- ============================================================================
-- Purpose: Get current customer configuration
-- Used by: GET /api/dashboard/config
-- Performance: <2ms

SELECT
    cc.customer_id,
    c.tier,
    c.status,
    cc.server_rules,
    cc.action_thresholds,
    cc.pre_filter_enabled,
    cc.rag_enabled,
    cc.custom_instructions,
    cc.updated_at
FROM customer_config cc
JOIN customers c ON c.id = cc.customer_id
WHERE cc.customer_id = $1;


-- ============================================================================
-- 11. INDEX VERIFICATION
-- ============================================================================
-- Purpose: Verify that required indexes exist for optimal performance
-- Run this query to check index health

SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan as index_scans,
    idx_tup_read as tuples_read,
    idx_tup_fetch as tuples_fetched
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
  AND tablename IN ('moderation_logs', 'player_history', 'usage_tracking', 'customer_config')
ORDER BY idx_scan DESC;


-- ============================================================================
-- 12. QUERY PERFORMANCE MONITORING
-- ============================================================================
-- Purpose: Monitor query performance for dashboard endpoints
-- Run periodically to identify slow queries

SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as total_size,
    n_tup_ins as inserts,
    n_tup_upd as updates,
    n_tup_del as deletes,
    n_live_tup as live_tuples,
    n_dead_tup as dead_tuples,
    last_vacuum,
    last_autovacuum,
    last_analyze,
    last_autoanalyze
FROM pg_stat_user_tables
WHERE schemaname = 'public'
  AND tablename IN ('moderation_logs', 'player_history', 'usage_tracking')
ORDER BY n_live_tup DESC;


-- ============================================================================
-- NOTES & BEST PRACTICES
-- ============================================================================
--
-- 1. All queries use customer_id as first filter for proper index usage
-- 2. Timestamp filters use >= and < for index range scans
-- 3. FILTER clauses are more efficient than CASE WHEN for conditional counts
-- 4. date_trunc is used for time bucketing (works with indexes)
-- 5. LIMIT is applied to prevent unbounded result sets
-- 6. Percentile calculations use PERCENTILE_CONT for accuracy
-- 7. All floating point results are rounded for consistency
-- 8. NULL checks use NULLIF to prevent division by zero
--
-- PERFORMANCE TARGETS:
-- - Overview stats: <10ms
-- - Recent logs (paginated): <20ms
-- - Time-series (30 days): <50ms
-- - Player profile: <15ms
-- - Action distribution: <5ms
--
-- MAINTENANCE:
-- - Run ANALYZE on moderation_logs daily (handled by autovacuum)
-- - Monitor index usage with query #11
-- - Check for bloat with query #12
-- - Consider materialized views for expensive aggregations if needed
--
-- ============================================================================
