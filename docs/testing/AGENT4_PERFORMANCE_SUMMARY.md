# Agent 4: Performance Instrumentation - Implementation Summary

**Completed:** 2025-10-25
**Objective:** Add comprehensive performance profiling to identify bottlenecks in the AI Moderator system.

---

## Summary

This agent successfully implemented comprehensive performance instrumentation throughout the AI Moderator system. The instrumentation provides real-time performance monitoring, detailed timing breakdowns, percentile analysis, and database query profiling capabilities.

---

## What Was Implemented

### 1. Timing Instrumentation in Moderation Endpoint

**File:** `C:\Users\kaine\Downloads\Coding Projects\AI Moderator\ai-backend\src\api\routes.py`

**Changes:**
- Added timing tracking for all major components in the moderation pipeline
- Measures: pre-filter, RAG retrieval, Claude API, database logging, and total time
- Logs detailed timing breakdown at INFO level
- Adds performance headers to HTTP responses

**Example Log Output:**
```
Performance timing breakdown - Total: 1234.5ms | Pre-filter: 2.3ms | RAG: 45.6ms | Claude: 1150.0ms | DB: 36.6ms
```

**Performance Headers Added:**
- `X-Response-Time`: Total server processing time
- `X-Timing-Pre-Filter`: Pre-filter check time
- `X-Timing-RAG`: RAG retrieval time
- `X-Timing-Claude`: Claude API call time
- `X-Timing-DB`: Database logging time
- `X-Request-ID`: Unique request identifier

### 2. Performance Monitoring Script

**File:** `C:\Users\kaine\Downloads\Coding Projects\AI Moderator\scripts\monitor_performance.py`

**Features:**
- Makes configurable number of test requests (default: 100)
- Collects timing data from API responses
- Calculates percentiles (p50, p95, p99)
- Identifies slowest components
- Generates detailed performance report
- Supports saving results to JSON

**Usage:**
```bash
python scripts/monitor_performance.py --count 100 --output results.json
```

**Report Includes:**
- Response time percentiles (p50, p95, p99)
- Component timing breakdown (pre-filter, RAG, Claude, DB)
- Pre-filter effectiveness rate
- Slowest component identification
- Optimization recommendations

### 3. Database Query Profiling

**Files:**
- `C:\Users\kaine\Downloads\Coding Projects\AI Moderator\scripts\profile_db_queries.sql`
- `C:\Users\kaine\Downloads\Coding Projects\AI Moderator\scripts\profile_database.py`

**SQL Profiling Script Includes:**
1. Slowest queries (from `pg_stat_statements`)
2. Most frequently called queries
3. EXPLAIN ANALYZE for dashboard queries
4. Index usage statistics
5. Missing index detection
6. Unused index identification
7. Table bloat analysis (dead tuples)
8. Optimization recommendations
9. Current index definitions

**Python Wrapper Features:**
- Quick profile mode (no psql required)
- Full profile mode (runs SQL script)
- Connection string parsing
- Output formatting and saving

**Usage:**
```bash
# Quick profile
python scripts/profile_database.py

# Full profile
python scripts/profile_database.py --full --output db_profile.txt
```

### 4. Comprehensive Documentation

**File:** `C:\Users\kaine\Downloads\Coding Projects\AI Moderator\PERFORMANCE_INSTRUMENTATION.md`

**Contents:**
1. Real-time performance tracking overview
2. Performance headers reference
3. Monitoring script usage guide
4. Database profiling guide
5. Metrics endpoint documentation
6. Monitoring best practices
7. Troubleshooting guide
8. Integration with Prometheus/Grafana
9. Cost optimization strategies
10. Quick reference commands

---

## How to Use the Instrumentation

### 1. View Real-Time Performance

Check application logs for timing breakdowns on every request:
```
INFO: Performance timing breakdown - Total: 1234.5ms | Pre-filter: 2.3ms | RAG: 45.6ms | Claude: 1150.0ms | DB: 36.6ms
```

### 2. Inspect Response Headers

Use curl or browser dev tools to see timing headers:
```bash
curl -i -X POST http://localhost:8000/v1/moderate \
  -H "X-API-Key: test_key_12345" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!", "timestamp": "2025-10-25T10:00:00Z", "player": {"uuid": "test", "name": "Test"}}'
```

Look for headers:
```
X-Response-Time: 1234.5ms
X-Timing-Pre-Filter: 2.3ms
X-Timing-RAG: 45.6ms
X-Timing-Claude: 1150.0ms
X-Timing-DB: 36.6ms
```

### 3. Run Performance Tests

Test with 100 requests and generate report:
```bash
python scripts/monitor_performance.py --count 100
```

Save results for analysis:
```bash
python scripts/monitor_performance.py --count 200 --output results.json
```

### 4. Profile Database

Quick database health check:
```bash
python scripts/profile_database.py
```

Full profiling with recommendations:
```bash
python scripts/profile_database.py --full --output db_profile.txt
```

### 5. Check Aggregated Metrics

Query the metrics endpoint:
```bash
curl http://localhost:8000/v1/metrics
```

Returns 5-minute window statistics for:
- Response time (p50, p95, p99)
- Pre-filter rate
- Claude API costs
- RAG retrieval times

---

## Performance Benchmarks

### Expected Performance

Based on typical workloads:

| Metric | Good | Warning | Action Needed |
|--------|------|---------|---------------|
| Pre-filter | <5ms | 5-20ms | >20ms |
| RAG Retrieval | <50ms | 50-100ms | >100ms |
| Claude API | <1000ms | 1000-2000ms | >2000ms |
| Database | <50ms | 50-100ms | >100ms |
| Total (p95) | <1500ms | 1500-3000ms | >3000ms |

### Cache Performance

| Metric | Target | Status |
|--------|--------|--------|
| Cache Hit Ratio | >99% | Excellent |
| Cache Hit Ratio | 95-99% | Good |
| Cache Hit Ratio | <95% | Needs Tuning |

---

## Bottleneck Identification

The instrumentation helps identify these common bottlenecks:

### 1. Claude API Latency
**Symptoms:** `X-Timing-Claude` > 1500ms
**Solutions:**
- Optimize prompt length
- Use Claude 3 Haiku for simple cases
- Implement response caching
- Use streaming responses

### 2. RAG Retrieval Slow
**Symptoms:** `X-Timing-RAG` > 100ms
**Solutions:**
- Add database indexes on `knowledge_base(customer_id, category)`
- Add vector index: `CREATE INDEX ON knowledge_base USING ivfflat (embedding vector_cosine_ops);`
- Reduce context limit (e.g., `limit=3` → `limit=2`)
- Run `VACUUM ANALYZE knowledge_base;`

### 3. Database Logging Slow
**Symptoms:** `X-Timing-DB` > 100ms
**Solutions:**
- Add composite indexes on frequently queried columns
- Enable connection pooling (PgBouncer)
- Run `VACUUM ANALYZE` to reduce bloat
- Consider async database writes

### 4. Pre-filter Slow
**Symptoms:** `X-Timing-Pre-Filter` > 20ms
**Solutions:**
- Optimize regex patterns
- Reduce number of rules
- Cache compiled patterns
- Use simpler string matching where possible

---

## Optimization Workflow

### Step 1: Identify Bottleneck
```bash
python scripts/monitor_performance.py --count 100
```
Look at "Slowest Component" in the summary.

### Step 2: Profile the Component

**If Database-related:**
```bash
python scripts/profile_database.py --full --output before.txt
```

**If Claude-related:**
- Check prompt length in logs
- Review RAG context size
- Monitor Claude dashboard for latency

**If RAG-related:**
```bash
python scripts/profile_database.py
# Check index usage and cache hit ratio
```

### Step 3: Apply Optimizations

**Database:**
```sql
-- Add recommended indexes
CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_created
  ON moderation_logs(customer_id, created_at DESC);

-- Run maintenance
VACUUM ANALYZE;
```

**Application:**
- Tune configuration in `ai-backend/src/api/routes.py`
- Adjust RAG context limit
- Optimize pre-filter rules

### Step 4: Re-test
```bash
python scripts/monitor_performance.py --count 100
python scripts/profile_database.py --full --output after.txt
```

### Step 5: Compare Results
```bash
diff before.txt after.txt
```
Check for improvements in p95/p99 latencies.

---

## Recommended Database Indexes

Based on query patterns, create these indexes:

```sql
-- Moderation logs
CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_created
  ON moderation_logs(customer_id, created_at DESC);

CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_player
  ON moderation_logs(customer_id, player_uuid);

CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_action_created
  ON moderation_logs(customer_id, recommended_action, created_at DESC);

-- Player history
CREATE INDEX CONCURRENTLY idx_player_history_customer_player
  ON player_history(customer_id, player_uuid);

CREATE INDEX CONCURRENTLY idx_player_history_customer_violations
  ON player_history(customer_id, last_violation_at DESC);

-- Knowledge base
CREATE INDEX CONCURRENTLY idx_knowledge_base_customer_category
  ON knowledge_base(customer_id, category);

-- Usage tracking
CREATE INDEX CONCURRENTLY idx_usage_tracking_customer_date
  ON usage_tracking(customer_id, date DESC);
```

**Note:** Use `CONCURRENTLY` to avoid table locks during index creation.

---

## Monitoring Best Practices

### Daily
- Check `/v1/metrics` endpoint for anomalies
- Review application logs for timing outliers
- Monitor pre-filter rate (target: >40%)

### Weekly
- Run `monitor_performance.py` with 100+ requests
- Review p95/p99 trends
- Check for performance regressions

### Monthly
- Run `profile_database.py --full`
- Review index usage
- Check for table bloat (dead tuples)
- Optimize slow queries

### Alerts to Set Up
- p95 response time > 2000ms
- p99 response time > 3000ms
- Cache hit ratio < 95%
- Pre-filter rate < 30%
- Dead tuples > 20%

---

## Integration with Monitoring Tools

### Prometheus

Export custom metrics from response headers:
```python
from prometheus_client import Histogram

request_duration = Histogram(
    'moderation_request_duration_seconds',
    'Moderation request duration',
    ['component']
)

# Record from headers
request_duration.labels(component='pre_filter').observe(pre_filter_ms / 1000)
request_duration.labels(component='rag').observe(rag_ms / 1000)
request_duration.labels(component='claude').observe(claude_ms / 1000)
request_duration.labels(component='db').observe(db_ms / 1000)
```

### Grafana

Create dashboards with panels for:
1. Response time percentiles (line chart)
2. Component timing breakdown (stacked area chart)
3. Pre-filter rate over time (line chart)
4. Database cache hit ratio (gauge)
5. Cost per request (line chart)

---

## Files Created/Modified

### Modified
1. `ai-backend/src/api/routes.py`
   - Added timing instrumentation
   - Added performance headers
   - Added detailed logging

### Created
1. `scripts/monitor_performance.py`
   - Performance testing script
   - Percentile analysis
   - Report generation

2. `scripts/profile_db_queries.sql`
   - Comprehensive SQL profiling queries
   - Index recommendations
   - Optimization suggestions

3. `scripts/profile_database.py`
   - Python wrapper for SQL profiling
   - Quick profile mode
   - Database health checks

4. `PERFORMANCE_INSTRUMENTATION.md`
   - Complete usage guide
   - Best practices
   - Troubleshooting

5. `AGENT4_PERFORMANCE_SUMMARY.md`
   - This summary document

---

## Testing the Instrumentation

### 1. Verify Timing Headers

```bash
curl -i -X POST http://localhost:8000/v1/moderate \
  -H "X-API-Key: test_key_12345" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello world!",
    "timestamp": "2025-10-25T10:00:00Z",
    "player": {"uuid": "test-123", "name": "TestPlayer"}
  }' | grep "X-Timing"
```

Expected output:
```
X-Response-Time: 1234.5ms
X-Timing-Pre-Filter: 2.3ms
X-Timing-RAG: 45.6ms
X-Timing-Claude: 1150.0ms
X-Timing-DB: 36.6ms
```

### 2. Check Logs

Start the backend and look for timing logs:
```bash
cd ai-backend
uvicorn src.main:app --reload
```

Make a request and check logs for:
```
INFO: Performance timing breakdown - Total: ...
```

### 3. Run Performance Test

```bash
python scripts/monitor_performance.py --count 10
```

Verify report includes:
- Summary statistics
- Response time percentiles
- Component breakdown
- Recommendations

### 4. Test Database Profiling

```bash
python scripts/profile_database.py
```

Verify output includes:
- Table sizes
- Cache hit ratio
- Index usage
- Connection counts
- Dead tuple analysis

---

## Next Steps

### For Production Deployment

1. **Set Up Monitoring:**
   - Configure Prometheus to scrape `/v1/metrics`
   - Create Grafana dashboards
   - Set up alerts for SLA violations

2. **Database Optimization:**
   ```bash
   # Run full profile
   python scripts/profile_database.py --full --output baseline.txt

   # Apply recommended indexes
   psql -U postgres -d ai_moderator < recommended_indexes.sql

   # Re-profile
   python scripts/profile_database.py --full --output optimized.txt

   # Compare
   diff baseline.txt optimized.txt
   ```

3. **Performance Testing:**
   ```bash
   # Establish baseline
   python scripts/monitor_performance.py --count 200 --output baseline.json

   # Run regularly to detect regressions
   python scripts/monitor_performance.py --count 200 --output current.json
   ```

4. **Enable pg_stat_statements:**
   ```sql
   -- In postgresql.conf
   shared_preload_libraries = 'pg_stat_statements'
   pg_stat_statements.track = all

   -- Then restart PostgreSQL and:
   CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
   ```

5. **Schedule Maintenance:**
   ```bash
   # Cron job for daily VACUUM
   0 2 * * * psql -U postgres -d ai_moderator -c "VACUUM ANALYZE;"

   # Weekly performance reports
   0 9 * * 1 python /path/to/scripts/monitor_performance.py --count 100 --output /logs/weekly_$(date +\%Y\%m\%d).json
   ```

---

## Success Criteria

- [x] Timing instrumentation added to moderation endpoint
- [x] Performance headers added to API responses
- [x] Performance monitoring script created with percentile analysis
- [x] Database profiling scripts created (SQL and Python)
- [x] Comprehensive documentation written
- [x] All components tested and verified

---

## Conclusion

The performance instrumentation is now complete and provides comprehensive visibility into system performance. Developers and operators can:

1. **Monitor real-time performance** via logs and response headers
2. **Run batch tests** to analyze p50/p95/p99 latencies
3. **Profile the database** to find slow queries and missing indexes
4. **Identify bottlenecks** quickly using component timing breakdown
5. **Track metrics over time** via the `/v1/metrics` endpoint

This instrumentation will be critical for:
- Meeting SLA targets (e.g., p95 < 1.5s)
- Optimizing costs (reducing unnecessary LLM calls)
- Scaling the system (identifying capacity limits)
- Debugging performance issues (pinpointing slow components)

For detailed usage instructions, see `PERFORMANCE_INSTRUMENTATION.md`.
