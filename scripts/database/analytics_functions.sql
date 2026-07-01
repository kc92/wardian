-- ============================================================================
-- AI MODERATOR DASHBOARD - ANALYTICS FUNCTIONS
-- ============================================================================
-- Purpose: PostgreSQL stored functions for dashboard analytics
-- Created: 2025-10-25
-- Version: 1.0.0
--
-- This file contains reusable PostgreSQL functions that return JSON data
-- for the dashboard API. Functions encapsulate complex business logic and
-- improve code reusability.
-- ============================================================================

-- ============================================================================
-- 1. GET_DASHBOARD_OVERVIEW
-- ============================================================================
-- Purpose: Get comprehensive overview statistics for dashboard
-- Returns: JSON object with all overview metrics
-- Performance: <15ms

CREATE OR REPLACE FUNCTION get_dashboard_overview(
    p_customer_id INTEGER,
    p_interval INTERVAL DEFAULT '24 hours'::INTERVAL
)
RETURNS JSON
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_result JSON;
BEGIN
    WITH current_stats AS (
        SELECT
            COUNT(*) as total_messages,
            COUNT(*) FILTER (WHERE pre_filtered = true) as filtered_messages,
            COUNT(*) FILTER (WHERE final_action != 'none') as actions_taken,
            COUNT(DISTINCT player_uuid) as unique_players,
            ROUND(AVG(response_time_ms)::NUMERIC, 0) as avg_response_time_ms,
            ROUND(AVG(CASE WHEN pre_filtered = true THEN 1.0 ELSE 0.0 END)::NUMERIC, 3) as pre_filter_rate
        FROM moderation_logs
        WHERE customer_id = p_customer_id
          AND timestamp >= NOW() - p_interval
    ),
    action_counts AS (
        SELECT
            final_action,
            COUNT(*) as count
        FROM moderation_logs
        WHERE customer_id = p_customer_id
          AND timestamp >= NOW() - p_interval
          AND final_action != 'none'
        GROUP BY final_action
    ),
    previous_stats AS (
        SELECT
            COUNT(*) as prev_total,
            COUNT(*) FILTER (WHERE final_action != 'none') as prev_actions
        FROM moderation_logs
        WHERE customer_id = p_customer_id
          AND timestamp >= NOW() - (p_interval * 2)
          AND timestamp < NOW() - p_interval
    )
    SELECT json_build_object(
        'total_messages', cs.total_messages,
        'filtered_messages', cs.filtered_messages,
        'actions_taken', cs.actions_taken,
        'unique_players', cs.unique_players,
        'avg_response_time_ms', cs.avg_response_time_ms,
        'pre_filter_rate', cs.pre_filter_rate,
        'action_breakdown', (
            SELECT json_object_agg(final_action, count)
            FROM action_counts
        ),
        'trend_messages_pct', CASE
            WHEN ps.prev_total > 0
            THEN ROUND(((cs.total_messages - ps.prev_total)::NUMERIC / ps.prev_total * 100), 1)
            ELSE 0
        END,
        'trend_actions_pct', CASE
            WHEN ps.prev_actions > 0
            THEN ROUND(((cs.actions_taken - ps.prev_actions)::NUMERIC / ps.prev_actions * 100), 1)
            ELSE 0
        END
    ) INTO v_result
    FROM current_stats cs
    CROSS JOIN previous_stats ps;

    RETURN v_result;
END;
$$;

COMMENT ON FUNCTION get_dashboard_overview IS 'Returns comprehensive dashboard overview statistics as JSON';


-- ============================================================================
-- 2. GET_PLAYER_STATISTICS
-- ============================================================================
-- Purpose: Get detailed statistics for a specific player
-- Returns: JSON object with player profile data
-- Performance: <10ms

CREATE OR REPLACE FUNCTION get_player_statistics(
    p_customer_id INTEGER,
    p_player_uuid UUID
)
RETURNS JSON
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_result JSON;
BEGIN
    WITH player_stats AS (
        SELECT
            player_uuid,
            MAX(player_name) as player_name,  -- Use most recent name
            COUNT(*) as total_messages,
            COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') as violations,
            COUNT(*) FILTER (WHERE final_action != 'none') as actions_received,
            MIN(timestamp) as first_seen,
            MAX(timestamp) as last_seen,
            ROUND((COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none'))::NUMERIC / NULLIF(COUNT(*), 0), 4) as violation_rate,
            ROUND(AVG(confidence)::NUMERIC, 3) as avg_confidence
        FROM moderation_logs
        WHERE customer_id = p_customer_id
          AND player_uuid = p_player_uuid
        GROUP BY player_uuid
    ),
    action_breakdown AS (
        SELECT
            final_action,
            COUNT(*) as count
        FROM moderation_logs
        WHERE customer_id = p_customer_id
          AND player_uuid = p_player_uuid
          AND final_action != 'none'
        GROUP BY final_action
    ),
    recent_violations AS (
        SELECT json_agg(
            json_build_object(
                'timestamp', timestamp,
                'message', message,
                'action', final_action,
                'confidence', confidence,
                'reasoning', reasoning
            )
            ORDER BY timestamp DESC
        ) as violations
        FROM (
            SELECT timestamp, message, final_action, confidence, reasoning
            FROM moderation_logs
            WHERE customer_id = p_customer_id
              AND player_uuid = p_player_uuid
              AND final_action != 'none'
            ORDER BY timestamp DESC
            LIMIT 10
        ) recent
    )
    SELECT json_build_object(
        'uuid', ps.player_uuid,
        'username', ps.player_name,
        'total_messages', ps.total_messages,
        'violations', ps.violations,
        'actions_received', ps.actions_received,
        'first_seen', ps.first_seen,
        'last_seen', ps.last_seen,
        'violation_rate', ps.violation_rate,
        'avg_confidence', ps.avg_confidence,
        'action_breakdown', (
            SELECT json_object_agg(final_action, count)
            FROM action_breakdown
        ),
        'recent_violations', rv.violations
    ) INTO v_result
    FROM player_stats ps
    CROSS JOIN recent_violations rv;

    RETURN v_result;
END;
$$;

COMMENT ON FUNCTION get_player_statistics IS 'Returns comprehensive player statistics as JSON';


-- ============================================================================
-- 3. GET_TIME_SERIES_DATA
-- ============================================================================
-- Purpose: Get time-bucketed analytics data for charts
-- Returns: JSON array of time-series data points
-- Performance: <30ms for 30 days

CREATE OR REPLACE FUNCTION get_time_series_data(
    p_customer_id INTEGER,
    p_interval INTERVAL DEFAULT '7 days'::INTERVAL,
    p_bucket TEXT DEFAULT 'day'  -- 'hour', 'day', 'week'
)
RETURNS JSON
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_result JSON;
BEGIN
    WITH time_buckets AS (
        SELECT
            date_trunc(p_bucket, timestamp) as time_bucket,
            COUNT(*) as messages,
            COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') as violations,
            COUNT(*) FILTER (WHERE final_action != 'none') as actions,
            COUNT(DISTINCT player_uuid) as unique_players,
            ROUND(AVG(response_time_ms)::NUMERIC, 0) as avg_response_time_ms,
            ROUND(AVG(confidence)::NUMERIC, 3) as avg_confidence,
            ROUND(AVG(CASE WHEN pre_filtered = true THEN 1.0 ELSE 0.0 END)::NUMERIC, 3) as pre_filter_rate
        FROM moderation_logs
        WHERE customer_id = p_customer_id
          AND timestamp >= NOW() - p_interval
        GROUP BY date_trunc(p_bucket, timestamp)
        ORDER BY time_bucket
    )
    SELECT json_agg(
        json_build_object(
            'date', time_bucket,
            'messages', messages,
            'violations', violations,
            'actions', actions,
            'unique_players', unique_players,
            'avg_response_time_ms', avg_response_time_ms,
            'avg_confidence', avg_confidence,
            'pre_filter_rate', pre_filter_rate
        )
    ) INTO v_result
    FROM time_buckets;

    RETURN COALESCE(v_result, '[]'::JSON);
END;
$$;

COMMENT ON FUNCTION get_time_series_data IS 'Returns time-series analytics data as JSON array';


-- ============================================================================
-- 4. GET_TOP_VIOLATORS
-- ============================================================================
-- Purpose: Get players with highest violation rates
-- Returns: JSON array of top violators
-- Performance: <10ms

CREATE OR REPLACE FUNCTION get_top_violators(
    p_customer_id INTEGER,
    p_interval INTERVAL DEFAULT '7 days'::INTERVAL,
    p_limit INTEGER DEFAULT 10
)
RETURNS JSON
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_result JSON;
BEGIN
    WITH violator_stats AS (
        SELECT
            player_uuid,
            MAX(player_name) as player_name,
            COUNT(*) as total_messages,
            COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') as violations,
            COUNT(*) FILTER (WHERE final_action != 'none') as actions_received,
            ROUND((COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none'))::NUMERIC / NULLIF(COUNT(*), 0) * 100, 2) as violation_rate_pct,
            MAX(timestamp) as last_violation
        FROM moderation_logs
        WHERE customer_id = p_customer_id
          AND timestamp >= NOW() - p_interval
        GROUP BY player_uuid
        HAVING COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') > 0
        ORDER BY violations DESC, violation_rate_pct DESC
        LIMIT p_limit
    )
    SELECT json_agg(
        json_build_object(
            'uuid', player_uuid,
            'username', player_name,
            'total_messages', total_messages,
            'violations', violations,
            'actions_received', actions_received,
            'violation_rate_pct', violation_rate_pct,
            'last_violation', last_violation
        )
    ) INTO v_result
    FROM violator_stats;

    RETURN COALESCE(v_result, '[]'::JSON);
END;
$$;

COMMENT ON FUNCTION get_top_violators IS 'Returns top violators ranked by violations as JSON array';


-- ============================================================================
-- 5. GET_ACTION_DISTRIBUTION
-- ============================================================================
-- Purpose: Get distribution of moderation actions
-- Returns: JSON array with action counts and percentages
-- Performance: <5ms

CREATE OR REPLACE FUNCTION get_action_distribution(
    p_customer_id INTEGER,
    p_interval INTERVAL DEFAULT '7 days'::INTERVAL
)
RETURNS JSON
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_result JSON;
    v_total INTEGER;
BEGIN
    -- Get total count first
    SELECT COUNT(*) INTO v_total
    FROM moderation_logs
    WHERE customer_id = p_customer_id
      AND timestamp >= NOW() - p_interval
      AND final_action != 'none';

    -- Build result
    WITH action_stats AS (
        SELECT
            final_action,
            COUNT(*) as count,
            ROUND((COUNT(*)::NUMERIC / NULLIF(v_total, 0)) * 100, 2) as percentage
        FROM moderation_logs
        WHERE customer_id = p_customer_id
          AND timestamp >= NOW() - p_interval
          AND final_action != 'none'
        GROUP BY final_action
        ORDER BY count DESC
    )
    SELECT json_agg(
        json_build_object(
            'action', final_action,
            'count', count,
            'percentage', percentage
        )
    ) INTO v_result
    FROM action_stats;

    RETURN COALESCE(v_result, '[]'::JSON);
END;
$$;

COMMENT ON FUNCTION get_action_distribution IS 'Returns distribution of moderation actions as JSON array';


-- ============================================================================
-- 6. GET_PERFORMANCE_METRICS
-- ============================================================================
-- Purpose: Get response time and performance metrics
-- Returns: JSON object with performance statistics
-- Performance: <15ms

CREATE OR REPLACE FUNCTION get_performance_metrics(
    p_customer_id INTEGER,
    p_interval INTERVAL DEFAULT '24 hours'::INTERVAL
)
RETURNS JSON
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_result JSON;
BEGIN
    WITH perf_stats AS (
        SELECT
            COUNT(*) as total_requests,
            ROUND(AVG(response_time_ms)::NUMERIC, 0) as avg_response_time,
            ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY response_time_ms)::NUMERIC, 0) as p50_response_time,
            ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY response_time_ms)::NUMERIC, 0) as p95_response_time,
            ROUND(PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY response_time_ms)::NUMERIC, 0) as p99_response_time,
            MIN(response_time_ms) as min_response_time,
            MAX(response_time_ms) as max_response_time,
            COUNT(*) FILTER (WHERE pre_filtered = true) as pre_filtered_count,
            COUNT(*) FILTER (WHERE pre_filtered = false) as llm_sent_count
        FROM moderation_logs
        WHERE customer_id = p_customer_id
          AND timestamp >= NOW() - p_interval
    )
    SELECT json_build_object(
        'total_requests', total_requests,
        'avg_response_time', avg_response_time,
        'p50_response_time', p50_response_time,
        'p95_response_time', p95_response_time,
        'p99_response_time', p99_response_time,
        'min_response_time', min_response_time,
        'max_response_time', max_response_time,
        'pre_filtered_count', pre_filtered_count,
        'llm_sent_count', llm_sent_count,
        'pre_filter_rate', ROUND((pre_filtered_count::NUMERIC / NULLIF(total_requests, 0)) * 100, 2)
    ) INTO v_result
    FROM perf_stats;

    RETURN v_result;
END;
$$;

COMMENT ON FUNCTION get_performance_metrics IS 'Returns API performance metrics as JSON';


-- ============================================================================
-- 7. CALCULATE_USAGE_STATISTICS
-- ============================================================================
-- Purpose: Calculate usage statistics for billing
-- Returns: JSON object with usage and cost data
-- Performance: <5ms

CREATE OR REPLACE FUNCTION calculate_usage_statistics(
    p_customer_id INTEGER,
    p_period TEXT DEFAULT TO_CHAR(NOW(), 'YYYY-MM')
)
RETURNS JSON
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_result JSON;
    v_tier TEXT;
    v_tier_limit INTEGER;
BEGIN
    -- Get customer tier
    SELECT tier INTO v_tier
    FROM customers
    WHERE id = p_customer_id;

    -- Set tier limits
    v_tier_limit := CASE v_tier
        WHEN 'starter' THEN 100000
        WHEN 'growth' THEN 500000
        WHEN 'enterprise' THEN 2147483647  -- INT_MAX (unlimited)
        ELSE 100000
    END;

    -- Calculate usage
    WITH usage_data AS (
        SELECT
            total_requests,
            claude_api_calls,
            openai_api_calls,
            total_cost_usd,
            avg_response_time_ms
        FROM usage_tracking
        WHERE customer_id = p_customer_id
          AND period = p_period
    )
    SELECT json_build_object(
        'period', p_period,
        'tier', v_tier,
        'total_requests', COALESCE(total_requests, 0),
        'limit', v_tier_limit,
        'percentage_used', ROUND((COALESCE(total_requests, 0)::NUMERIC / v_tier_limit) * 100, 2),
        'claude_api_calls', COALESCE(claude_api_calls, 0),
        'openai_api_calls', COALESCE(openai_api_calls, 0),
        'total_cost_usd', COALESCE(total_cost_usd, 0),
        'avg_response_time_ms', COALESCE(avg_response_time_ms, 0)
    ) INTO v_result
    FROM usage_data;

    -- If no data exists, return defaults
    IF v_result IS NULL THEN
        v_result := json_build_object(
            'period', p_period,
            'tier', v_tier,
            'total_requests', 0,
            'limit', v_tier_limit,
            'percentage_used', 0,
            'claude_api_calls', 0,
            'openai_api_calls', 0,
            'total_cost_usd', 0,
            'avg_response_time_ms', 0
        );
    END IF;

    RETURN v_result;
END;
$$;

COMMENT ON FUNCTION calculate_usage_statistics IS 'Returns usage statistics for billing period as JSON';


-- ============================================================================
-- 8. HELPER FUNCTION: PARSE_INTERVAL_STRING
-- ============================================================================
-- Purpose: Convert period string ('24h', '7d', etc.) to INTERVAL
-- Returns: PostgreSQL INTERVAL
-- Performance: <1ms

CREATE OR REPLACE FUNCTION parse_interval_string(
    p_period TEXT
)
RETURNS INTERVAL
LANGUAGE plpgsql
IMMUTABLE
AS $$
BEGIN
    RETURN CASE p_period
        WHEN '24h' THEN '24 hours'::INTERVAL
        WHEN '7d' THEN '7 days'::INTERVAL
        WHEN '30d' THEN '30 days'::INTERVAL
        WHEN '90d' THEN '90 days'::INTERVAL
        ELSE '24 hours'::INTERVAL  -- Default
    END;
END;
$$;

COMMENT ON FUNCTION parse_interval_string IS 'Converts period string to PostgreSQL INTERVAL';


-- ============================================================================
-- USAGE EXAMPLES
-- ============================================================================
/*

-- Example 1: Get dashboard overview for customer 1, last 24 hours
SELECT get_dashboard_overview(1, '24 hours'::INTERVAL);

-- Example 2: Get player statistics
SELECT get_player_statistics(1, '550e8400-e29b-41d4-a716-446655440000'::UUID);

-- Example 3: Get time-series data for last 7 days, daily buckets
SELECT get_time_series_data(1, '7 days'::INTERVAL, 'day');

-- Example 4: Get top 10 violators in last 7 days
SELECT get_top_violators(1, '7 days'::INTERVAL, 10);

-- Example 5: Get action distribution for last 30 days
SELECT get_action_distribution(1, '30 days'::INTERVAL);

-- Example 6: Get performance metrics for last 24 hours
SELECT get_performance_metrics(1, '24 hours'::INTERVAL);

-- Example 7: Get usage statistics for current month
SELECT calculate_usage_statistics(1, TO_CHAR(NOW(), 'YYYY-MM'));

-- Example 8: Using the helper function
SELECT get_dashboard_overview(1, parse_interval_string('7d'));

*/


-- ============================================================================
-- PERMISSIONS
-- ============================================================================
-- Grant execute permissions to the application user
-- Replace 'aimod_user' with your actual database user

GRANT EXECUTE ON FUNCTION get_dashboard_overview(INTEGER, INTERVAL) TO aimod_user;
GRANT EXECUTE ON FUNCTION get_player_statistics(INTEGER, UUID) TO aimod_user;
GRANT EXECUTE ON FUNCTION get_time_series_data(INTEGER, INTERVAL, TEXT) TO aimod_user;
GRANT EXECUTE ON FUNCTION get_top_violators(INTEGER, INTERVAL, INTEGER) TO aimod_user;
GRANT EXECUTE ON FUNCTION get_action_distribution(INTEGER, INTERVAL) TO aimod_user;
GRANT EXECUTE ON FUNCTION get_performance_metrics(INTEGER, INTERVAL) TO aimod_user;
GRANT EXECUTE ON FUNCTION calculate_usage_statistics(INTEGER, TEXT) TO aimod_user;
GRANT EXECUTE ON FUNCTION parse_interval_string(TEXT) TO aimod_user;


-- ============================================================================
-- MAINTENANCE NOTES
-- ============================================================================
--
-- 1. These functions are marked STABLE (not VOLATILE) because they don't
--    modify data and can be optimized by the query planner
--
-- 2. All functions return JSON for easy API integration
--
-- 3. Functions use defensive programming with COALESCE and NULLIF to handle
--    edge cases (empty result sets, division by zero)
--
-- 4. Performance targets are optimistic and assume proper indexing from
--    optimize_queries.sql has been applied
--
-- 5. To update a function, simply run CREATE OR REPLACE FUNCTION again
--
-- 6. To drop a function:
--    DROP FUNCTION IF EXISTS function_name(arg_types);
--
-- 7. To see all functions:
--    SELECT * FROM pg_proc WHERE proname LIKE 'get_%' OR proname LIKE 'calculate_%';
--
-- ============================================================================
