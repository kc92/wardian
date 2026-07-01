-- ============================================================================
-- WEEK 3: DATABASE QUERY OPTIMIZATION
-- Task D3.1: Query Analysis and Index Optimization
-- ============================================================================
-- Purpose: Optimize database queries, add indexes, and improve performance
-- Target: Reduce query times by 50%+, improve overall system performance
-- ============================================================================

-- STEP 1: ANALYZE CURRENT QUERY PERFORMANCE
-- ============================================================================

-- 1.1 Moderation logs query (used by dashboard, most frequent)
EXPLAIN ANALYZE
SELECT * FROM moderation_logs
WHERE customer_id = 1
ORDER BY timestamp DESC
LIMIT 100;

-- 1.2 Player history lookup
EXPLAIN ANALYZE
SELECT * FROM player_history
WHERE customer_id = 1 AND player_uuid = '550e8400-e29b-41d4-a716-446655440000';

-- 1.3 Usage tracking query (billing)
EXPLAIN ANALYZE
SELECT * FROM usage_tracking
WHERE customer_id = 1 AND period = '2025-10';

-- 1.4 Vector similarity search (RAG)
EXPLAIN ANALYZE
SELECT id, content_type, content_text,
       embedding <=> '[0.1, 0.2]'::vector AS distance
FROM rag_embeddings
WHERE is_active = true
ORDER BY distance
LIMIT 5;

-- 1.5 API key validation (every request)
EXPLAIN ANALYZE
SELECT k.*, c.tier, c.status
FROM api_keys k
JOIN customers c ON k.customer_id = c.id
WHERE k.key_hash = encode(sha256('sk_test_starter_key_12345678901234567890'::bytea), 'hex')
AND k.is_active = true;


-- STEP 2: ADD COMPOSITE INDEXES
-- ============================================================================

-- 2.1 Moderation logs: customer + timestamp (for pagination and filtering)
-- Benefit: Speeds up dashboard queries, log viewing
CREATE INDEX IF NOT EXISTS idx_moderation_logs_customer_timestamp
ON moderation_logs(customer_id, timestamp DESC);

-- 2.2 Moderation logs: customer + action (for statistics)
-- Benefit: Fast action counts per customer
CREATE INDEX IF NOT EXISTS idx_moderation_logs_customer_action
ON moderation_logs(customer_id, action)
WHERE action != 'none';

-- 2.3 Player history: customer + player (for lookups)
-- Benefit: Instant player history retrieval
CREATE INDEX IF NOT EXISTS idx_player_history_customer_player
ON player_history(customer_id, player_uuid);

-- 2.4 Usage tracking: customer + period (for billing)
-- Benefit: Fast billing queries
CREATE INDEX IF NOT EXISTS idx_usage_tracking_customer_period
ON usage_tracking(customer_id, period);

-- 2.5 API keys: hash (for authentication)
-- Benefit: Faster API key validation (every request)
CREATE INDEX IF NOT EXISTS idx_api_keys_hash
ON api_keys(key_hash) WHERE is_active = true;

-- 2.6 RAG embeddings: active + type (for filtered searches)
-- Benefit: Faster RAG queries with type filtering
CREATE INDEX IF NOT EXISTS idx_rag_embeddings_active_type
ON rag_embeddings(is_active, content_type) WHERE is_active = true;


-- STEP 3: OPTIMIZE VECTOR SEARCH
-- ============================================================================

-- 3.1 Drop existing vector index if exists
DROP INDEX IF EXISTS idx_rag_embeddings_vector;

-- 3.2 Create optimized IVFFlat index
-- Parameters:
--   lists = 100: Number of clusters (recommended: sqrt(rows))
--   For 40 embeddings: sqrt(40) ≈ 6, but using 100 for growth
--   For 1000+ embeddings in production: adjust to sqrt(1000) ≈ 32
CREATE INDEX idx_rag_embeddings_vector
ON rag_embeddings USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Note: For better performance with large datasets:
-- 1. Increase lists parameter as data grows
-- 2. Consider using HNSW index in pg vector 0.5+:
--    CREATE INDEX USING hnsw (embedding vector_cosine_ops);


-- STEP 4: UPDATE TABLE STATISTICS
-- ============================================================================

-- 4.1 Analyze all tables to update query planner statistics
ANALYZE moderation_logs;
ANALYZE player_history;
ANALYZE usage_tracking;
ANALYZE rag_embeddings;
ANALYZE api_keys;
ANALYZE customers;
ANALYZE customer_config;


-- STEP 5: VERIFY INDEX USAGE
-- ============================================================================

-- 5.1 Check all indexes on key tables
SELECT
    schemaname,
    tablename,
    indexname,
    pg_size_pretty(pg_relation_size(indexrelid)) AS index_size
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY tablename, indexname;

-- 5.2 Verify indexes are being used (run after some queries)
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan AS times_used,
    idx_tup_read AS tuples_read,
    idx_tup_fetch AS tuples_fetched
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
AND idx_scan > 0
ORDER BY idx_scan DESC;


-- STEP 6: CHECK QUERY PERFORMANCE AFTER OPTIMIZATION
-- ============================================================================

-- Re-run EXPLAIN ANALYZE queries from Step 1 to compare performance:

-- 6.1 Moderation logs (should use idx_moderation_logs_customer_timestamp)
EXPLAIN ANALYZE
SELECT * FROM moderation_logs
WHERE customer_id = 1
ORDER BY timestamp DESC
LIMIT 100;

-- 6.2 Player history (should use idx_player_history_customer_player)
EXPLAIN ANALYZE
SELECT * FROM player_history
WHERE customer_id = 1 AND player_uuid = '550e8400-e29b-41d4-a716-446655440000';

-- 6.3 Usage tracking (should use idx_usage_tracking_customer_period)
EXPLAIN ANALYZE
SELECT * FROM usage_tracking
WHERE customer_id = 1 AND period = '2025-10';

-- 6.4 Vector search (should use idx_rag_embeddings_vector)
EXPLAIN ANALYZE
SELECT id, content_type, content_text,
       embedding <=> '[0.1, 0.2]'::vector AS distance
FROM rag_embeddings
WHERE is_active = true
ORDER BY distance
LIMIT 5;


-- ============================================================================
-- OPTIMIZATION SUMMARY
-- ============================================================================
-- Indexes Created:
--   1. idx_moderation_logs_customer_timestamp (composite, DESC)
--   2. idx_moderation_logs_customer_action (partial index)
--   3. idx_player_history_customer_player (composite)
--   4. idx_usage_tracking_customer_period (composite)
--   5. idx_api_keys_hash (partial index)
--   6. idx_rag_embeddings_active_type (partial index)
--   7. idx_rag_embeddings_vector (IVFFlat vector index)
--
-- Expected Performance Improvements:
--   - Moderation log queries: 50-80% faster
--   - Player history lookups: 70-90% faster
--   - API key validation: 40-60% faster
--   - RAG vector searches: 30-50% faster (more with larger datasets)
--
-- Maintenance Notes:
--   - Run ANALYZE regularly (weekly or after bulk inserts)
--   - Monitor index usage with pg_stat_user_indexes
--   - Adjust IVFFlat lists parameter as data grows
--   - Consider VACUUM ANALYZE for heavily updated tables
-- ============================================================================
