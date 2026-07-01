-- ============================================================================
-- WEEK 3: DATABASE MONITORING & PERFORMANCE STATISTICS
-- Task D3.2: Database Statistics & Monitoring
-- ============================================================================
-- Purpose: Monitor database performance, query patterns, and health metrics
-- Target: Cache hit ratio >99%, identify slow queries, track table bloat
-- ============================================================================

-- ============================================================================
-- 1. SLOW QUERIES (pg_stat_statements)
-- ============================================================================
-- Identifies queries with high execution time
-- Note: Requires pg_stat_statements extension enabled

SELECT
    query,
    calls,
    ROUND(total_exec_time::numeric, 2) AS total_time_ms,
    ROUND(mean_exec_time::numeric, 2) AS mean_time_ms,
    ROUND(max_exec_time::numeric, 2) AS max_time_ms,
    ROUND((100.0 * total_exec_time / SUM(total_exec_time) OVER ())::numeric, 2) AS pct_total_time
FROM pg_stat_statements
WHERE mean_exec_time > 100  -- Queries averaging >100ms
ORDER BY mean_exec_time DESC
LIMIT 20;

-- ============================================================================
-- 2. TABLE SIZES AND BLOAT
-- ============================================================================
-- Shows table sizes including indexes and identifies potential bloat

SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS total_size,
    pg_size_pretty(pg_relation_size(schemaname||'.'||tablename)) AS table_size,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename) -
                   pg_relation_size(schemaname||'.'||tablename)) AS indexes_size,
    ROUND(100.0 * (pg_total_relation_size(schemaname||'.'||tablename) -
                    pg_relation_size(schemaname||'.'||tablename)) /
          NULLIF(pg_total_relation_size(schemaname||'.'||tablename), 0), 2) AS index_ratio_pct
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- ============================================================================
-- 3. INDEX USAGE STATISTICS
-- ============================================================================
-- Shows which indexes are being used and which might be redundant

SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan AS index_scans,
    idx_tup_read AS tuples_read,
    idx_tup_fetch AS tuples_fetched,
    pg_size_pretty(pg_relation_size(indexrelid)) AS index_size,
    CASE
        WHEN idx_scan = 0 THEN '⚠️ UNUSED'
        WHEN idx_scan < 100 THEN '⚠️ LOW USAGE'
        ELSE '✓ USED'
    END AS status
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan ASC, pg_relation_size(indexrelid) DESC;

-- ============================================================================
-- 4. CACHE HIT RATIO (Target: >99%)
-- ============================================================================
-- Measures how often data is served from cache vs. disk reads
-- A ratio below 99% indicates need for more memory or query optimization

SELECT
    'Table Cache Hit Ratio' AS metric,
    CASE
        WHEN sum(heap_blks_read) + sum(heap_blks_hit) = 0 THEN 0
        ELSE ROUND((sum(heap_blks_hit)::numeric / (sum(heap_blks_hit) + sum(heap_blks_read))) * 100, 2)
    END AS cache_hit_ratio_pct,
    sum(heap_blks_read) AS heap_blocks_read,
    sum(heap_blks_hit) AS heap_blocks_hit,
    CASE
        WHEN sum(heap_blks_read) + sum(heap_blks_hit) = 0 THEN 'N/A'
        WHEN (sum(heap_blks_hit)::numeric / (sum(heap_blks_hit) + sum(heap_blks_read))) * 100 >= 99 THEN '✓ EXCELLENT'
        WHEN (sum(heap_blks_hit)::numeric / (sum(heap_blks_hit) + sum(heap_blks_read))) * 100 >= 95 THEN '⚠️ GOOD'
        ELSE '❌ POOR'
    END AS status
FROM pg_statio_user_tables;

-- Index cache hit ratio
SELECT
    'Index Cache Hit Ratio' AS metric,
    CASE
        WHEN sum(idx_blks_read) + sum(idx_blks_hit) = 0 THEN 0
        ELSE ROUND((sum(idx_blks_hit)::numeric / (sum(idx_blks_hit) + sum(idx_blks_read))) * 100, 2)
    END AS cache_hit_ratio_pct,
    sum(idx_blks_read) AS idx_blocks_read,
    sum(idx_blks_hit) AS idx_blocks_hit,
    CASE
        WHEN sum(idx_blks_read) + sum(idx_blks_hit) = 0 THEN 'N/A'
        WHEN (sum(idx_blks_hit)::numeric / (sum(idx_blks_hit) + sum(idx_blks_read))) * 100 >= 99 THEN '✓ EXCELLENT'
        WHEN (sum(idx_blks_hit)::numeric / (sum(idx_blks_hit) + sum(idx_blks_read))) * 100 >= 95 THEN '⚠️ GOOD'
        ELSE '❌ POOR'
    END AS status
FROM pg_statio_user_indexes;

-- ============================================================================
-- 5. CONNECTION STATISTICS
-- ============================================================================
-- Shows current database connections and their states

SELECT
    state,
    count(*) AS connections,
    max(now() - query_start) AS max_duration
FROM pg_stat_activity
WHERE pid != pg_backend_pid()  -- Exclude this query
GROUP BY state
ORDER BY connections DESC;

-- Detailed connection info
SELECT
    pid,
    usename,
    application_name,
    client_addr,
    state,
    EXTRACT(EPOCH FROM (now() - query_start))::int AS query_age_seconds,
    left(query, 80) AS query_preview
FROM pg_stat_activity
WHERE pid != pg_backend_pid()
ORDER BY query_start DESC;

-- ============================================================================
-- 6. LONG-RUNNING QUERIES (>1 second)
-- ============================================================================
-- Identifies queries that are taking too long

SELECT
    pid,
    usename,
    application_name,
    now() - pg_stat_activity.query_start AS duration,
    state,
    left(query, 100) AS query_preview
FROM pg_stat_activity
WHERE (now() - pg_stat_activity.query_start) > interval '1 second'
    AND state != 'idle'
    AND pid != pg_backend_pid()
ORDER BY duration DESC;

-- ============================================================================
-- 7. TABLE VACUUM STATUS
-- ============================================================================
-- Shows when tables were last vacuumed and number of dead tuples
-- High dead_tup count indicates need for VACUUM

SELECT
    schemaname,
    relname AS table_name,
    n_live_tup AS live_tuples,
    n_dead_tup AS dead_tuples,
    CASE
        WHEN n_live_tup > 0 THEN ROUND((n_dead_tup::numeric / n_live_tup) * 100, 2)
        ELSE 0
    END AS dead_tuple_pct,
    last_vacuum,
    last_autovacuum,
    last_analyze,
    last_autoanalyze,
    CASE
        WHEN n_live_tup > 0 AND (n_dead_tup::numeric / n_live_tup) > 0.2 THEN '❌ NEEDS VACUUM'
        WHEN n_live_tup > 0 AND (n_dead_tup::numeric / n_live_tup) > 0.1 THEN '⚠️ CONSIDER VACUUM'
        ELSE '✓ OK'
    END AS vacuum_status
FROM pg_stat_user_tables
WHERE schemaname = 'public'
ORDER BY n_dead_tup DESC;

-- ============================================================================
-- 8. TABLE STATISTICS FRESHNESS
-- ============================================================================
-- Checks if table statistics are up to date (important for query planner)

SELECT
    schemaname,
    relname AS table_name,
    last_analyze,
    last_autoanalyze,
    COALESCE(last_analyze, last_autoanalyze) AS last_stats_update,
    now() - COALESCE(last_analyze, last_autoanalyze) AS time_since_analyze,
    CASE
        WHEN COALESCE(last_analyze, last_autoanalyze) IS NULL THEN '❌ NEVER ANALYZED'
        WHEN now() - COALESCE(last_analyze, last_autoanalyze) > interval '7 days' THEN '⚠️ STALE STATS'
        ELSE '✓ OK'
    END AS stats_status
FROM pg_stat_user_tables
WHERE schemaname = 'public'
ORDER BY time_since_analyze DESC NULLS FIRST;

-- ============================================================================
-- 9. QUERY PERFORMANCE BY TABLE
-- ============================================================================
-- Shows table access patterns and performance metrics

SELECT
    schemaname,
    relname AS table_name,
    seq_scan AS sequential_scans,
    seq_tup_read AS seq_tuples_read,
    idx_scan AS index_scans,
    idx_tup_fetch AS idx_tuples_fetched,
    n_tup_ins AS inserts,
    n_tup_upd AS updates,
    n_tup_del AS deletes,
    CASE
        WHEN seq_scan > 0 AND idx_scan > 0 THEN ROUND((idx_scan::numeric / (seq_scan + idx_scan)) * 100, 2)
        WHEN idx_scan > 0 THEN 100.00
        ELSE 0.00
    END AS index_scan_pct
FROM pg_stat_user_tables
WHERE schemaname = 'public'
ORDER BY seq_scan + idx_scan DESC;

-- ============================================================================
-- 10. DATABASE SIZE AND GROWTH
-- ============================================================================
-- Shows current database size and breakdown by component

SELECT
    pg_database.datname AS database_name,
    pg_size_pretty(pg_database_size(pg_database.datname)) AS size
FROM pg_database
WHERE pg_database.datname = current_database();

-- Breakdown by table
SELECT
    'Tables' AS component,
    pg_size_pretty(SUM(pg_relation_size(schemaname||'.'||tablename))) AS size
FROM pg_tables
WHERE schemaname = 'public'
UNION ALL
SELECT
    'Indexes' AS component,
    pg_size_pretty(SUM(pg_relation_size(indexrelid))) AS size
FROM pg_stat_user_indexes
WHERE schemaname = 'public';

-- ============================================================================
-- 11. LOCKS AND BLOCKING QUERIES
-- ============================================================================
-- Identifies blocked queries and what is blocking them

SELECT
    blocked_locks.pid AS blocked_pid,
    blocked_activity.usename AS blocked_user,
    blocking_locks.pid AS blocking_pid,
    blocking_activity.usename AS blocking_user,
    blocked_activity.query AS blocked_statement,
    blocking_activity.query AS blocking_statement,
    blocked_activity.application_name AS blocked_application
FROM pg_catalog.pg_locks blocked_locks
JOIN pg_catalog.pg_stat_activity blocked_activity ON blocked_activity.pid = blocked_locks.pid
JOIN pg_catalog.pg_locks blocking_locks
    ON blocking_locks.locktype = blocked_locks.locktype
    AND blocking_locks.database IS NOT DISTINCT FROM blocked_locks.database
    AND blocking_locks.relation IS NOT DISTINCT FROM blocked_locks.relation
    AND blocking_locks.page IS NOT DISTINCT FROM blocked_locks.page
    AND blocking_locks.tuple IS NOT DISTINCT FROM blocked_locks.tuple
    AND blocking_locks.virtualxid IS NOT DISTINCT FROM blocked_locks.virtualxid
    AND blocking_locks.transactionid IS NOT DISTINCT FROM blocked_locks.transactionid
    AND blocking_locks.classid IS NOT DISTINCT FROM blocked_locks.classid
    AND blocking_locks.objid IS NOT DISTINCT FROM blocked_locks.objid
    AND blocking_locks.objsubid IS NOT DISTINCT FROM blocked_locks.objsubid
    AND blocking_locks.pid != blocked_locks.pid
JOIN pg_catalog.pg_stat_activity blocking_activity ON blocking_activity.pid = blocking_locks.pid
WHERE NOT blocked_locks.granted;

-- ============================================================================
-- 12. REPLICATION STATUS (if applicable)
-- ============================================================================
-- Shows replication lag if streaming replication is configured

SELECT
    client_addr,
    state,
    sync_state,
    pg_wal_lsn_diff(pg_current_wal_lsn(), sent_lsn) AS send_lag_bytes,
    pg_wal_lsn_diff(pg_current_wal_lsn(), write_lsn) AS write_lag_bytes,
    pg_wal_lsn_diff(pg_current_wal_lsn(), flush_lsn) AS flush_lag_bytes,
    pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS replay_lag_bytes
FROM pg_stat_replication;

-- ============================================================================
-- MONITORING SUMMARY
-- ============================================================================
-- Quick overview of key metrics

SELECT
    'Database Health Summary' AS section,
    current_database() AS database,
    version() AS postgres_version,
    pg_size_pretty(pg_database_size(current_database())) AS total_size,
    (SELECT count(*) FROM pg_stat_activity WHERE state = 'active') AS active_connections,
    (SELECT count(*) FROM pg_stat_user_tables WHERE schemaname = 'public') AS table_count,
    (SELECT count(*) FROM pg_stat_user_indexes WHERE schemaname = 'public') AS index_count;

-- ============================================================================
-- NOTES & RECOMMENDATIONS
-- ============================================================================
--
-- Key Metrics to Monitor:
-- 1. Cache Hit Ratio: Should be >99%
--    - If lower, consider increasing shared_buffers
--    - Or optimize queries to reduce full table scans
--
-- 2. Dead Tuples: Should be <10% of live tuples
--    - If higher, run VACUUM ANALYZE
--    - Consider adjusting autovacuum settings
--
-- 3. Index Usage: All indexes should show usage
--    - Unused indexes waste space and slow down writes
--    - Remove indexes with idx_scan = 0 if not needed
--
-- 4. Long-Running Queries: Should be minimal
--    - Investigate queries running >1 second
--    - Add indexes or optimize query patterns
--
-- 5. Connection Counts: Monitor for connection leaks
--    - Idle connections should close after timeout
--    - Active connections shouldn't exceed pool size
--
-- Recommended Monitoring Frequency:
-- - Real-time: Cache hit ratio, active connections
-- - Hourly: Slow queries, long-running queries
-- - Daily: Table sizes, index usage, dead tuples
-- - Weekly: Vacuum status, statistics freshness
--
-- ============================================================================
-- END OF MONITORING QUERIES
-- ============================================================================
