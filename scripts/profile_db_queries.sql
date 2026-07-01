-- Database Query Profiling Script for AI Moderator
--
-- This script helps identify slow queries, missing indexes, and optimization opportunities.
--
-- Prerequisites:
--   1. Enable pg_stat_statements extension:
--      CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
--
--   2. Add to postgresql.conf:
--      shared_preload_libraries = 'pg_stat_statements'
--      pg_stat_statements.track = all
--
-- Usage:
--   psql -U postgres -d ai_moderator -f scripts/profile_db_queries.sql

\echo '========================================================================'
\echo 'DATABASE QUERY PROFILING REPORT'
\echo '========================================================================'
\echo ''

-- ============================================================================
-- 1. SLOW QUERIES (from pg_stat_statements)
-- ============================================================================
\echo '1. SLOWEST QUERIES (Top 10 by average execution time)'
\echo '------------------------------------------------------------------------'

SELECT
    calls,
    ROUND(mean_exec_time::numeric, 2) AS avg_time_ms,
    ROUND(total_exec_time::numeric, 2) AS total_time_ms,
    ROUND((100 * total_exec_time / SUM(total_exec_time) OVER ())::numeric, 2) AS pct_total,
    LEFT(query, 80) AS query_preview
FROM pg_stat_statements
WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
ORDER BY mean_exec_time DESC
LIMIT 10;

\echo ''
\echo '2. MOST FREQUENTLY CALLED QUERIES (Top 10)'
\echo '------------------------------------------------------------------------'

SELECT
    calls,
    ROUND(mean_exec_time::numeric, 2) AS avg_time_ms,
    ROUND(total_exec_time::numeric, 2) AS total_time_ms,
    LEFT(query, 80) AS query_preview
FROM pg_stat_statements
WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
ORDER BY calls DESC
LIMIT 10;

\echo ''

-- ============================================================================
-- 2. EXPLAIN ANALYZE FOR DASHBOARD QUERIES
-- ============================================================================
\echo '3. DASHBOARD QUERY ANALYSIS'
\echo '------------------------------------------------------------------------'

\echo 'a) Recent moderation logs query (typical dashboard load):'
\echo ''
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT
    id, created_at, customer_id, player_name, message,
    recommended_action, ai_category, ai_severity, ai_confidence,
    filtered_pre_llm, processing_time_ms
FROM moderation_logs
WHERE customer_id = 1
ORDER BY created_at DESC
LIMIT 50;

\echo ''
\echo 'b) Moderation stats by action (for pie chart):'
\echo ''
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT
    recommended_action,
    COUNT(*) as count
FROM moderation_logs
WHERE customer_id = 1
    AND created_at >= NOW() - INTERVAL '24 hours'
GROUP BY recommended_action;

\echo ''
\echo 'c) Severity distribution query:'
\echo ''
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT
    ai_severity,
    COUNT(*) as count
FROM moderation_logs
WHERE customer_id = 1
    AND created_at >= NOW() - INTERVAL '24 hours'
GROUP BY ai_severity
ORDER BY ai_severity;

\echo ''
\echo 'd) Player history lookup:'
\echo ''
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT
    player_uuid, player_name, total_messages,
    warnings_count, mutes_count, kicks_count, bans_count,
    last_violation_at
FROM player_history
WHERE customer_id = 1
    AND player_uuid = 'test-player-123';

\echo ''
\echo 'e) Usage tracking query:'
\echo ''
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT
    messages_analyzed, filtered_pre_llm, llm_api_calls, total_llm_cost
FROM usage_tracking
WHERE customer_id = 1
    AND date = CURRENT_DATE;

\echo ''

-- ============================================================================
-- 3. INDEX USAGE STATISTICS
-- ============================================================================
\echo '4. INDEX USAGE STATISTICS'
\echo '------------------------------------------------------------------------'

SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan AS scans,
    idx_tup_read AS tuples_read,
    idx_tup_fetch AS tuples_fetched,
    pg_size_pretty(pg_relation_size(indexrelid)) AS index_size
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC;

\echo ''

-- ============================================================================
-- 4. MISSING INDEXES (Sequential Scans on Large Tables)
-- ============================================================================
\echo '5. TABLES WITH HIGH SEQUENTIAL SCAN RATIOS (Potential Missing Indexes)'
\echo '------------------------------------------------------------------------'

SELECT
    schemaname,
    tablename,
    seq_scan AS sequential_scans,
    idx_scan AS index_scans,
    CASE
        WHEN (seq_scan + idx_scan) > 0
        THEN ROUND(100.0 * seq_scan / (seq_scan + idx_scan), 2)
        ELSE 0
    END AS seq_scan_pct,
    n_live_tup AS live_rows,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS total_size
FROM pg_stat_user_tables
WHERE schemaname = 'public'
    AND seq_scan > 0
ORDER BY seq_scan DESC
LIMIT 10;

\echo ''

-- ============================================================================
-- 5. UNUSED INDEXES
-- ============================================================================
\echo '6. UNUSED OR RARELY USED INDEXES (Consider dropping)'
\echo '------------------------------------------------------------------------'

SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan AS scans,
    pg_size_pretty(pg_relation_size(indexrelid)) AS index_size
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
    AND idx_scan < 10  -- Less than 10 scans
    AND indexrelname NOT LIKE '%_pkey'  -- Exclude primary keys
ORDER BY pg_relation_size(indexrelid) DESC;

\echo ''

-- ============================================================================
-- 6. BLOAT ANALYSIS (Dead Tuples)
-- ============================================================================
\echo '7. TABLE BLOAT ANALYSIS (Dead Tuples)'
\echo '------------------------------------------------------------------------'

SELECT
    schemaname,
    tablename,
    n_live_tup AS live_tuples,
    n_dead_tup AS dead_tuples,
    CASE
        WHEN n_live_tup > 0
        THEN ROUND(100.0 * n_dead_tup / n_live_tup, 2)
        ELSE 0
    END AS dead_tuple_pct,
    last_autovacuum,
    last_autoanalyze
FROM pg_stat_user_tables
WHERE schemaname = 'public'
ORDER BY n_dead_tup DESC;

\echo ''

-- ============================================================================
-- 7. OPTIMIZATION RECOMMENDATIONS
-- ============================================================================
\echo '8. OPTIMIZATION RECOMMENDATIONS'
\echo '------------------------------------------------------------------------'
\echo ''

-- Check for missing indexes on foreign keys
\echo 'a) Foreign Keys Without Indexes:'
\echo ''
SELECT
    tc.table_name,
    kcu.column_name,
    ccu.table_name AS foreign_table_name,
    ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
    ON tc.constraint_name = kcu.constraint_name
    AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage AS ccu
    ON ccu.constraint_name = tc.constraint_name
    AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
    AND tc.table_schema = 'public'
    AND NOT EXISTS (
        SELECT 1
        FROM pg_indexes
        WHERE schemaname = 'public'
            AND tablename = tc.table_name
            AND indexdef LIKE '%' || kcu.column_name || '%'
    );

\echo ''
\echo 'b) Suggested Composite Indexes (based on common query patterns):'
\echo ''
\echo 'For moderation_logs table:'
\echo '  - CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_created
\echo '    ON moderation_logs(customer_id, created_at DESC);'
\echo '  - CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_player
\echo '    ON moderation_logs(customer_id, player_uuid);'
\echo '  - CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_action_created
\echo '    ON moderation_logs(customer_id, recommended_action, created_at DESC);'
\echo ''
\echo 'For player_history table:'
\echo '  - CREATE INDEX CONCURRENTLY idx_player_history_customer_player
\echo '    ON player_history(customer_id, player_uuid);'
\echo '  - CREATE INDEX CONCURRENTLY idx_player_history_customer_violations
\echo '    ON player_history(customer_id, last_violation_at DESC);'
\echo ''
\echo 'For knowledge_base table:'
\echo '  - Index on embedding column is handled by pgvector'
\echo '  - CREATE INDEX CONCURRENTLY idx_knowledge_base_customer_category
\echo '    ON knowledge_base(customer_id, category);'
\echo ''
\echo 'For usage_tracking table:'
\echo '  - CREATE INDEX CONCURRENTLY idx_usage_tracking_customer_date
\echo '    ON usage_tracking(customer_id, date DESC);'
\echo ''

\echo '------------------------------------------------------------------------'
\echo 'c) Query Optimization Tips:'
\echo '------------------------------------------------------------------------'
\echo '1. Use connection pooling (PgBouncer) for better connection management'
\echo '2. Run VACUUM ANALYZE regularly to update statistics'
\echo '3. Monitor cache hit ratio (should be >99%)'
\echo '4. Use prepared statements to reduce planning overhead'
\echo '5. Consider partitioning large tables (e.g., moderation_logs by date)'
\echo '6. Use EXPLAIN (ANALYZE, BUFFERS) to profile slow queries'
\echo '7. Monitor pg_stat_statements for slow query patterns'
\echo ''

-- ============================================================================
-- 8. CURRENT INDEX DEFINITIONS
-- ============================================================================
\echo '9. CURRENT INDEX DEFINITIONS'
\echo '------------------------------------------------------------------------'

SELECT
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE schemaname = 'public'
ORDER BY tablename, indexname;

\echo ''
\echo '========================================================================'
\echo 'END OF REPORT'
\echo '========================================================================'
\echo ''
\echo 'To enable pg_stat_statements if not already enabled:'
\echo '  1. Add to postgresql.conf: shared_preload_libraries = ''pg_stat_statements'''
\echo '  2. Restart PostgreSQL'
\echo '  3. Run: CREATE EXTENSION IF NOT EXISTS pg_stat_statements;'
\echo '  4. Reset stats: SELECT pg_stat_statements_reset();'
\echo ''
