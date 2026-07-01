-- ============================================================================
-- WEEK 3: DATABASE VACUUM AND MAINTENANCE
-- Task D3.3: Vacuum and Maintenance Configuration
-- ============================================================================
-- Purpose: Configure autovacuum, perform manual maintenance, update statistics
-- Target: No excessive bloat, optimal query performance, fresh statistics
-- ============================================================================

-- ============================================================================
-- 1. CONFIGURE AUTOVACUUM SETTINGS
-- ============================================================================
-- Adjust per-table autovacuum settings for optimal performance
-- More frequent vacuuming for high-traffic tables

-- moderation_logs: High insert rate, read-heavy
-- More aggressive autovacuum for this table
ALTER TABLE moderation_logs SET (
    autovacuum_vacuum_scale_factor = 0.1,     -- Vacuum when 10% dead tuples
    autovacuum_analyze_scale_factor = 0.05,   -- Analyze when 5% changes
    autovacuum_vacuum_cost_delay = 10,        -- Faster vacuum (less delay)
    autovacuum_vacuum_cost_limit = 1000       -- Higher cost limit
);

-- player_history: Medium update rate
ALTER TABLE player_history SET (
    autovacuum_vacuum_scale_factor = 0.2,     -- Vacuum when 20% dead tuples
    autovacuum_analyze_scale_factor = 0.1,    -- Analyze when 10% changes
    autovacuum_vacuum_cost_delay = 20,
    autovacuum_vacuum_cost_limit = 500
);

-- usage_tracking: Low update rate, monthly aggregates
ALTER TABLE usage_tracking SET (
    autovacuum_vacuum_scale_factor = 0.2,
    autovacuum_analyze_scale_factor = 0.1,
    autovacuum_vacuum_cost_delay = 20,
    autovacuum_vacuum_cost_limit = 500
);

-- rag_embeddings: Low update rate after initial population
ALTER TABLE rag_embeddings SET (
    autovacuum_vacuum_scale_factor = 0.3,     -- Less aggressive
    autovacuum_analyze_scale_factor = 0.15,
    autovacuum_vacuum_cost_delay = 20,
    autovacuum_vacuum_cost_limit = 500
);

-- customers: Very low update rate
ALTER TABLE customers SET (
    autovacuum_vacuum_scale_factor = 0.3,
    autovacuum_analyze_scale_factor = 0.15
);

-- customer_config: Low update rate
ALTER TABLE customer_config SET (
    autovacuum_vacuum_scale_factor = 0.3,
    autovacuum_analyze_scale_factor = 0.15
);

-- api_keys: Very low update rate
ALTER TABLE api_keys SET (
    autovacuum_vacuum_scale_factor = 0.3,
    autovacuum_analyze_scale_factor = 0.15
);

-- ============================================================================
-- 2. MANUAL VACUUM ANALYZE (Run Weekly or After Bulk Operations)
-- ============================================================================
-- This section performs manual VACUUM ANALYZE on all tables
-- Use VACUUM (no FULL) to avoid table locks during production

-- High-traffic tables first
VACUUM (VERBOSE, ANALYZE) moderation_logs;
VACUUM (VERBOSE, ANALYZE) player_history;

-- Medium-traffic tables
VACUUM (VERBOSE, ANALYZE) usage_tracking;
VACUUM (VERBOSE, ANALYZE) customer_config;

-- Low-traffic tables
VACUUM (VERBOSE, ANALYZE) rag_embeddings;
VACUUM (VERBOSE, ANALYZE) customers;
VACUUM (VERBOSE, ANALYZE) api_keys;

-- ============================================================================
-- 3. VACUUM FULL (Emergency Use Only - Requires Table Lock)
-- ============================================================================
-- VACUUM FULL rewrites the entire table and requires an exclusive lock
-- Only run during maintenance windows when the application is offline
-- Uncomment only if you have excessive bloat and can afford downtime

-- VACUUM (FULL, VERBOSE, ANALYZE) moderation_logs;
-- VACUUM (FULL, VERBOSE, ANALYZE) player_history;
-- VACUUM (FULL, VERBOSE, ANALYZE) usage_tracking;
-- VACUUM (FULL, VERBOSE, ANALYZE) rag_embeddings;

-- ============================================================================
-- 4. UPDATE TABLE STATISTICS (ANALYZE Only)
-- ============================================================================
-- Run ANALYZE to update query planner statistics without vacuuming
-- This is fast and safe to run anytime

ANALYZE moderation_logs;
ANALYZE player_history;
ANALYZE usage_tracking;
ANALYZE rag_embeddings;
ANALYZE customers;
ANALYZE customer_config;
ANALYZE api_keys;

-- ============================================================================
-- 5. REINDEX (If Index Bloat Detected)
-- ============================================================================
-- Rebuilds indexes to remove bloat and optimize performance
-- Use REINDEX CONCURRENTLY to avoid blocking queries (PostgreSQL 12+)
-- Regular REINDEX requires ACCESS EXCLUSIVE lock

-- Check index sizes before reindexing
SELECT
    schemaname,
    tablename,
    indexname,
    pg_size_pretty(pg_relation_size(indexrelid)) AS index_size
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY pg_relation_size(indexrelid) DESC;

-- Reindex individual indexes (concurrent mode - no locks)
-- REINDEX INDEX CONCURRENTLY idx_moderation_logs_customer_timestamp;
-- REINDEX INDEX CONCURRENTLY idx_player_history_customer_player;
-- REINDEX INDEX CONCURRENTLY idx_rag_embeddings_vector;

-- Or reindex entire tables (non-concurrent - requires locks)
-- REINDEX TABLE moderation_logs;
-- REINDEX TABLE rag_embeddings;

-- ============================================================================
-- 6. VERIFY VACUUM EFFECTIVENESS
-- ============================================================================
-- After running VACUUM, check dead tuple counts to verify success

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
    CASE
        WHEN n_live_tup > 0 AND (n_dead_tup::numeric / n_live_tup) > 0.2 THEN '❌ STILL NEEDS VACUUM'
        WHEN n_live_tup > 0 AND (n_dead_tup::numeric / n_live_tup) > 0.1 THEN '⚠️ MONITOR'
        ELSE '✓ GOOD'
    END AS status
FROM pg_stat_user_tables
WHERE schemaname = 'public'
ORDER BY n_dead_tup DESC;

-- ============================================================================
-- 7. CHECK TABLE BLOAT (Advanced)
-- ============================================================================
-- Estimates table bloat percentage
-- High bloat (>30%) indicates need for VACUUM FULL or pg_repack

SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_relation_size(schemaname||'.'||tablename)) AS table_size,
    n_live_tup,
    n_dead_tup,
    ROUND(100.0 * n_dead_tup / NULLIF(n_live_tup + n_dead_tup, 0), 2) AS bloat_pct,
    CASE
        WHEN n_dead_tup = 0 THEN '✓ NO BLOAT'
        WHEN 100.0 * n_dead_tup / NULLIF(n_live_tup + n_dead_tup, 0) < 10 THEN '✓ MINIMAL'
        WHEN 100.0 * n_dead_tup / NULLIF(n_live_tup + n_dead_tup, 0) < 30 THEN '⚠️ MODERATE'
        ELSE '❌ HIGH BLOAT'
    END AS bloat_status
FROM pg_stat_user_tables
WHERE schemaname = 'public'
    AND n_live_tup + n_dead_tup > 0
ORDER BY n_dead_tup DESC;

-- ============================================================================
-- 8. OPTIMIZE SPECIFIC TABLES (Custom Maintenance)
-- ============================================================================

-- For moderation_logs: Consider partitioning if growing too large
-- Example: Partition by month or customer_id

-- For rag_embeddings: Rebuild vector index periodically
-- REINDEX INDEX CONCURRENTLY idx_rag_embeddings_vector;

-- For player_history: Archive old inactive players
-- DELETE FROM player_history WHERE last_seen < NOW() - INTERVAL '6 months' AND is_active = false;

-- ============================================================================
-- 9. MAINTENANCE SCHEDULE RECOMMENDATIONS
-- ============================================================================

-- Daily (Off-peak Hours):
--   ANALYZE moderation_logs;  -- Update statistics after daily activity
--   ANALYZE player_history;

-- Weekly (Maintenance Window):
--   VACUUM (VERBOSE, ANALYZE) moderation_logs;
--   VACUUM (VERBOSE, ANALYZE) player_history;
--   VACUUM (VERBOSE, ANALYZE) usage_tracking;

-- Monthly (Extended Maintenance):
--   VACUUM (VERBOSE, ANALYZE) on all tables
--   REINDEX if index bloat detected (>50% bloat)
--   Review and update autovacuum settings
--   Check for unused indexes

-- Quarterly:
--   Consider VACUUM FULL for heavily bloated tables (with downtime)
--   Archive old moderation logs (>6 months)
--   Review table partitioning strategy

-- ============================================================================
-- 10. EMERGENCY MAINTENANCE PROCEDURES
-- ============================================================================

-- If database is severely bloated and slow:
-- 1. Identify bloated tables (see section 7)
-- 2. Schedule maintenance window
-- 3. Run VACUUM FULL on bloated tables
-- 4. Rebuild indexes with REINDEX
-- 5. Update all statistics with ANALYZE
-- 6. Test query performance

-- Example emergency procedure (requires downtime):
-- VACUUM (FULL, VERBOSE, ANALYZE) moderation_logs;
-- REINDEX TABLE moderation_logs;
-- ANALYZE moderation_logs;

-- ============================================================================
-- 11. MONITORING AUTOVACUUM PROGRESS
-- ============================================================================
-- Check if autovacuum is currently running

SELECT
    pid,
    now() - pg_stat_activity.query_start AS duration,
    query,
    state
FROM pg_stat_activity
WHERE query LIKE '%autovacuum%'
    AND query NOT LIKE '%pg_stat_activity%'
ORDER BY duration DESC;

-- Check autovacuum settings
SHOW autovacuum;
SHOW autovacuum_max_workers;
SHOW autovacuum_naptime;
SHOW autovacuum_vacuum_threshold;
SHOW autovacuum_analyze_threshold;

-- ============================================================================
-- 12. VERIFY MAINTENANCE COMPLETION
-- ============================================================================
-- Run this after maintenance to verify everything is healthy

-- Check all tables are analyzed recently
SELECT
    schemaname,
    relname,
    last_vacuum,
    last_autovacuum,
    last_analyze,
    last_autoanalyze,
    COALESCE(last_analyze, last_autoanalyze) AS most_recent_analyze
FROM pg_stat_user_tables
WHERE schemaname = 'public'
ORDER BY most_recent_analyze DESC NULLS LAST;

-- Verify low dead tuple counts
SELECT
    relname,
    n_dead_tup,
    CASE
        WHEN n_live_tup > 0 THEN ROUND((n_dead_tup::numeric / n_live_tup) * 100, 2)
        ELSE 0
    END AS dead_pct
FROM pg_stat_user_tables
WHERE schemaname = 'public'
    AND n_dead_tup > 0
ORDER BY n_dead_tup DESC;

-- Check database size after maintenance
SELECT
    pg_size_pretty(pg_database_size(current_database())) AS database_size;

-- ============================================================================
-- MAINTENANCE SUMMARY
-- ============================================================================
-- Autovacuum configured for all tables:
--   - moderation_logs: Aggressive (high traffic)
--   - player_history: Moderate (medium traffic)
--   - usage_tracking: Moderate (low traffic)
--   - rag_embeddings: Conservative (low traffic)
--
-- Manual maintenance scripts provided:
--   - VACUUM ANALYZE for regular cleanup
--   - VACUUM FULL for emergency bloat removal (requires downtime)
--   - ANALYZE for statistics updates
--   - REINDEX for index optimization
--
-- Recommended schedule:
--   - Daily: ANALYZE high-traffic tables
--   - Weekly: VACUUM ANALYZE all tables
--   - Monthly: Full maintenance with bloat checks
--   - Quarterly: Consider VACUUM FULL if needed
--
-- Monitoring:
--   - Check dead tuple counts weekly
--   - Monitor autovacuum progress
--   - Review table sizes monthly
--   - Track query performance continuously
--
-- ============================================================================
-- END OF MAINTENANCE SCRIPT
-- ============================================================================
