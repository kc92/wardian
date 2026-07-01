# Performance Instrumentation Guide

This guide explains how to use the performance monitoring tools added to the AI Moderator system.

## Overview

The performance instrumentation provides:

1. **Real-time timing tracking** for all API requests
2. **Performance headers** in API responses
3. **Automated monitoring script** for load testing
4. **Database query profiling** for optimization
5. **Detailed logging** of timing breakdowns

---

## 1. Real-Time Performance Tracking

### Timing Breakdown

Every moderation request is now instrumented with timing measurements for:

- **Pre-filter check**: Time to run rule-based filters
- **RAG context retrieval**: Time to fetch relevant knowledge base entries
- **Claude API call**: Time for LLM inference
- **Database logging**: Time to write moderation logs
- **Total request time**: End-to-end latency

### Performance Logs

All timing data is logged at INFO level in this format:

```
Performance timing breakdown - Total: 1234.5ms | Pre-filter: 2.3ms | RAG: 45.6ms | Claude: 1150.0ms | DB: 36.6ms
```

**Log location:** Check your application logs (stdout or log files)

### Example Log Entry

```json
{
  "timestamp": "2025-10-25T10:30:45.123Z",
  "level": "INFO",
  "message": "Performance timing breakdown - Total: 1234.5ms | Pre-filter: 2.3ms | RAG: 45.6ms | Claude: 1150.0ms | DB: 36.6ms",
  "request_id": "req_a1b2c3d4e5f6",
  "customer_id": 1,
  "timing": {
    "pre_filter_ms": 2.3,
    "rag_retrieval_ms": 45.6,
    "claude_api_ms": 1150.0,
    "db_logging_ms": 36.6,
    "total_ms": 1234.5
  }
}
```

---

## 2. Performance Headers in API Responses

Every `/v1/moderate` response includes these headers:

| Header | Description | Example |
|--------|-------------|---------|
| `X-Response-Time` | Total server processing time | `1234.5ms` |
| `X-Timing-Pre-Filter` | Pre-filter check time | `2.3ms` |
| `X-Timing-RAG` | RAG retrieval time | `45.6ms` |
| `X-Timing-Claude` | Claude API call time | `1150.0ms` |
| `X-Timing-DB` | Database logging time | `36.6ms` |
| `X-Request-ID` | Unique request identifier | `req_a1b2c3d4e5f6` |

### Example: Check Headers with curl

```bash
curl -i -X POST http://localhost:8000/v1/moderate \
  -H "X-API-Key: test_key_12345" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello world!",
    "timestamp": "2025-10-25T10:30:00Z",
    "player": {
      "uuid": "test-123",
      "name": "TestPlayer"
    }
  }'
```

**Look for headers in the response:**

```
HTTP/1.1 200 OK
X-Response-Time: 1234.5ms
X-Timing-Pre-Filter: 2.3ms
X-Timing-RAG: 45.6ms
X-Timing-Claude: 1150.0ms
X-Timing-DB: 36.6ms
X-Request-ID: req_a1b2c3d4e5f6
```

---

## 3. Performance Monitoring Script

The `monitor_performance.py` script makes batch requests and generates performance reports.

### Basic Usage

```bash
# Run 100 test requests against local API
python scripts/monitor_performance.py

# Specify custom URL and request count
python scripts/monitor_performance.py --url http://localhost:8000 --count 200

# Use custom API key
python scripts/monitor_performance.py --api-key my_api_key_here

# Save results to JSON file
python scripts/monitor_performance.py --count 100 --output results.json
```

### Sample Output

```
======================================================================
PERFORMANCE MONITORING REPORT
======================================================================
Generated: 2025-10-25T10:45:30.123456Z

SUMMARY
----------------------------------------------------------------------
Total Requests:        100
Pre-Filter Rate:       35.00%
Slowest Component:     claude (1150.25ms avg)

RESPONSE TIME (Total Round-Trip)
----------------------------------------------------------------------
p50 (median):          1245.50ms
p95:                   2150.75ms
p99:                   2890.25ms
Mean:                  1320.45ms
Min:                   85.30ms
Max:                   3120.80ms

SERVER-SIDE PROCESSING TIME
----------------------------------------------------------------------
p50 (median):          1234.20ms
p95:                   2140.50ms
p99:                   2880.10ms
Mean:                  1310.30ms

COMPONENT TIMING BREAKDOWN
----------------------------------------------------------------------
Pre-Filter:            2.35ms avg, 8.50ms max
RAG Retrieval:         45.60ms avg, 120.30ms max
Claude API:            1150.25ms avg, 2500.75ms max
Database Logging:      36.60ms avg, 95.20ms max

RECOMMENDATIONS
----------------------------------------------------------------------
- Claude API is slow (>1s avg). Consider caching or optimizing prompts.
- RAG retrieval is slow (>100ms avg). Check database indexes and query optimization.
======================================================================
```

### Understanding the Metrics

- **p50 (median)**: Half of requests complete faster than this
- **p95**: 95% of requests complete faster than this (good SLA target)
- **p99**: 99% of requests complete faster than this (catches outliers)
- **Mean**: Average response time
- **Min/Max**: Fastest and slowest requests

### Interpreting Results

| Component | Good | Warning | Action Needed |
|-----------|------|---------|---------------|
| Pre-filter | <5ms | 5-20ms | >20ms |
| RAG Retrieval | <50ms | 50-100ms | >100ms |
| Claude API | <1000ms | 1000-2000ms | >2000ms |
| Database | <50ms | 50-100ms | >100ms |
| Total (p95) | <1500ms | 1500-3000ms | >3000ms |

---

## 4. Database Query Profiling

### Prerequisites

Enable `pg_stat_statements` extension:

```sql
-- Connect to database
psql -U postgres -d ai_moderator

-- Enable extension
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
```

**Add to `postgresql.conf`:**

```ini
shared_preload_libraries = 'pg_stat_statements'
pg_stat_statements.track = all
```

**Restart PostgreSQL** after configuration change.

### Quick Profile (Python)

```bash
# Run quick database profile (doesn't require psql)
python scripts/profile_database.py
```

**Output includes:**
- Table sizes
- Cache hit ratio (should be >99%)
- Index usage statistics
- Connection counts
- Dead tuple analysis

### Full Profile (SQL)

```bash
# Run full profiling with psql
python scripts/profile_database.py --full

# Save to file
python scripts/profile_database.py --full --output db_profile.txt
```

**Or run SQL directly:**

```bash
psql -U postgres -d ai_moderator -f scripts/profile_db_queries.sql > profile_report.txt
```

### What the Full Profile Includes

1. **Slowest Queries** - Queries with highest average execution time
2. **Most Frequent Queries** - Queries called most often
3. **Dashboard Query Analysis** - EXPLAIN ANALYZE for common queries
4. **Index Usage** - Which indexes are used and how often
5. **Missing Indexes** - Tables with high sequential scan ratios
6. **Unused Indexes** - Indexes that could be dropped
7. **Bloat Analysis** - Dead tuples needing VACUUM
8. **Optimization Recommendations** - Suggested indexes and improvements

### Recommended Indexes

Based on common query patterns, create these indexes:

```sql
-- For moderation_logs table
CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_created
  ON moderation_logs(customer_id, created_at DESC);

CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_player
  ON moderation_logs(customer_id, player_uuid);

CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_action_created
  ON moderation_logs(customer_id, recommended_action, created_at DESC);

-- For player_history table
CREATE INDEX CONCURRENTLY idx_player_history_customer_player
  ON player_history(customer_id, player_uuid);

CREATE INDEX CONCURRENTLY idx_player_history_customer_violations
  ON player_history(customer_id, last_violation_at DESC);

-- For knowledge_base table
CREATE INDEX CONCURRENTLY idx_knowledge_base_customer_category
  ON knowledge_base(customer_id, category);

-- For usage_tracking table
CREATE INDEX CONCURRENTLY idx_usage_tracking_customer_date
  ON usage_tracking(customer_id, date DESC);
```

**Note:** Use `CONCURRENTLY` to avoid locking tables during index creation.

---

## 5. API Metrics Endpoint

The `/v1/metrics` endpoint provides aggregated performance statistics.

### Usage

```bash
curl http://localhost:8000/v1/metrics
```

### Sample Response

```json
{
  "timestamp": "2025-10-25T10:45:30.123456Z",
  "window_seconds": 300,
  "metrics": {
    "response_time_ms": {
      "count": 1234,
      "mean": 1320.45,
      "p50": 1245.50,
      "p95": 2150.75,
      "p99": 2890.25,
      "min": 85.30,
      "max": 3120.80
    },
    "pre_filter_rate": {
      "count": 1234,
      "mean": 0.35,
      "p50": 0.0,
      "p95": 1.0,
      "p99": 1.0
    },
    "claude_cost_usd": {
      "count": 802,
      "mean": 0.000234,
      "sum": 0.187668
    },
    "rag_retrieval_ms": {
      "count": 802,
      "mean": 45.60,
      "p95": 95.30,
      "p99": 120.50
    }
  }
}
```

**Metrics are calculated over the last 5 minutes (300 seconds).**

---

## 6. Monitoring Best Practices

### Regular Monitoring Schedule

1. **Daily**: Check `/v1/metrics` endpoint for anomalies
2. **Weekly**: Run `monitor_performance.py` for trend analysis
3. **Monthly**: Run `profile_database.py --full` for optimization opportunities

### Setting Up Alerts

Monitor these thresholds:

```yaml
# Example alert thresholds
response_time_p95: 2000ms  # Alert if p95 > 2 seconds
response_time_p99: 3000ms  # Alert if p99 > 3 seconds
cache_hit_ratio: 95%       # Alert if cache hit < 95%
pre_filter_rate: 20%       # Alert if pre-filter rate < 20%
dead_tuple_pct: 20%        # Alert if dead tuples > 20%
```

### Performance Optimization Workflow

1. **Identify Bottleneck**:
   ```bash
   python scripts/monitor_performance.py --count 100
   # Look at "Slowest Component" in summary
   ```

2. **Analyze Specific Component**:
   - **Claude API slow?** → Optimize prompts, cache results, use cheaper model
   - **RAG slow?** → Check indexes: `python scripts/profile_database.py`
   - **DB slow?** → Run `VACUUM ANALYZE`, add indexes, optimize queries
   - **Pre-filter slow?** → Simplify regex patterns, optimize rules

3. **Profile Database** (if DB-related):
   ```bash
   python scripts/profile_database.py --full --output before_optimization.txt
   ```

4. **Make Changes** (indexes, query optimization, etc.)

5. **Re-test**:
   ```bash
   python scripts/monitor_performance.py --count 100
   python scripts/profile_database.py --full --output after_optimization.txt
   ```

6. **Compare Results**: Check p95/p99 improvements

---

## 7. Troubleshooting

### High Latency Issues

**Symptom**: p95 > 2 seconds

**Diagnosis:**
```bash
# Check component breakdown
python scripts/monitor_performance.py --count 50

# Check database
python scripts/profile_database.py
```

**Solutions:**
- If Claude is slow: Optimize prompts, use caching, consider Claude 3 Haiku
- If RAG is slow: Add database indexes, reduce context limit
- If DB is slow: Run `VACUUM ANALYZE`, add connection pooling
- If network is slow: Check network latency, use closer region

### Low Cache Hit Ratio

**Symptom**: Cache hit ratio < 95%

**Diagnosis:**
```bash
python scripts/profile_database.py
# Check "Cache Hit Ratio" section
```

**Solutions:**
1. Increase PostgreSQL `shared_buffers` in `postgresql.conf`
2. Check for slow queries causing disk reads
3. Run `VACUUM ANALYZE` to update statistics
4. Ensure indexes are being used (check EXPLAIN plans)

### High Database Bloat

**Symptom**: Dead tuples > 20%

**Diagnosis:**
```bash
python scripts/profile_database.py
# Check "Dead Tuple Analysis"
```

**Solutions:**
```sql
-- Manual vacuum
VACUUM ANALYZE moderation_logs;

-- Or for all tables
VACUUM ANALYZE;

-- Check autovacuum settings
SHOW autovacuum;
```

---

## 8. Integration with Monitoring Tools

### Prometheus Integration

The performance headers can be scraped by Prometheus:

```python
# Example: Custom metrics exporter
from prometheus_client import Histogram

request_duration = Histogram(
    'moderation_request_duration_seconds',
    'Time spent processing moderation request',
    ['component']
)

# Record metrics from response headers
request_duration.labels(component='pre_filter').observe(pre_filter_ms / 1000)
request_duration.labels(component='rag').observe(rag_ms / 1000)
request_duration.labels(component='claude').observe(claude_ms / 1000)
request_duration.labels(component='db').observe(db_ms / 1000)
```

### Grafana Dashboards

Create dashboards tracking:
- Response time percentiles (p50, p95, p99)
- Component timing breakdown
- Pre-filter effectiveness rate
- Database cache hit ratio
- Cost per request

---

## 9. Cost Optimization

Use performance data to optimize costs:

### Analyze Cost vs Performance

```bash
# Run 100 requests and check results
python scripts/monitor_performance.py --count 100 --output results.json

# Check pre-filter rate and Claude costs
cat results.json | jq '.analysis.summary'
```

### Optimization Strategies

1. **Increase Pre-filter Rate**: Tune rules to catch more violations before LLM
   - Current: 35% → Target: 50%+
   - Saves ~$0.0002 per filtered message

2. **Reduce RAG Context**: If RAG is slow but not improving accuracy
   - Change `limit=3` to `limit=2` in `routes.py`
   - Faster retrieval, lower Claude input costs

3. **Use Cheaper Model for Simple Cases**:
   - Claude 3 Haiku for messages that pass pre-filter with low confidence
   - Claude 3.5 Sonnet for complex or high-stakes decisions

---

## 10. Quick Reference

### Commands Cheat Sheet

```bash
# Performance monitoring
python scripts/monitor_performance.py                    # Default 100 requests
python scripts/monitor_performance.py --count 200        # Custom count
python scripts/monitor_performance.py --output results.json  # Save results

# Database profiling
python scripts/profile_database.py                       # Quick profile
python scripts/profile_database.py --full                # Full profile (requires psql)
python scripts/profile_database.py --full --output db.txt  # Save to file

# API endpoints
curl http://localhost:8000/v1/metrics                    # Get metrics
curl -i http://localhost:8000/v1/moderate -X POST ...    # Check headers

# Database maintenance
psql -U postgres -d ai_moderator -c "VACUUM ANALYZE;"    # Update statistics
psql -U postgres -d ai_moderator -c "SELECT pg_stat_statements_reset();"  # Reset stats
```

### Files Reference

| File | Purpose |
|------|---------|
| `ai-backend/src/api/routes.py` | Contains timing instrumentation |
| `scripts/monitor_performance.py` | Performance testing script |
| `scripts/profile_database.py` | Database profiling wrapper |
| `scripts/profile_db_queries.sql` | SQL profiling queries |
| `PERFORMANCE_INSTRUMENTATION.md` | This guide |

---

## Support

For issues or questions about performance instrumentation:

1. Check logs for timing breakdowns
2. Run `monitor_performance.py` to identify bottlenecks
3. Run `profile_database.py` to check database health
4. Review this guide for optimization strategies

Happy optimizing!
