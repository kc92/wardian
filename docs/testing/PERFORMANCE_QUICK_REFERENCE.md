# Performance Monitoring - Quick Reference Card

## Quick Start

### 1. Check Current Performance
```bash
# View real-time metrics (last 5 minutes)
curl http://localhost:8000/v1/metrics

# Quick database health check
python scripts/profile_database.py
```

### 2. Run Performance Test
```bash
# Test with 100 requests, generate report
python scripts/monitor_performance.py --count 100

# Save results for later analysis
python scripts/monitor_performance.py --count 100 --output results.json
```

### 3. Profile Database
```bash
# Quick profile (no psql required)
python scripts/profile_database.py

# Full profile with recommendations
python scripts/profile_database.py --full --output db_report.txt
```

---

## Response Headers

Every `/v1/moderate` response includes these headers:

| Header | What It Measures |
|--------|------------------|
| `X-Response-Time` | Total server processing time |
| `X-Timing-Pre-Filter` | Rule-based filter check time |
| `X-Timing-RAG` | Knowledge base retrieval time |
| `X-Timing-Claude` | Claude API call time |
| `X-Timing-DB` | Database logging time |
| `X-Request-ID` | Unique request identifier |

**Example:**
```bash
curl -i -X POST http://localhost:8000/v1/moderate \
  -H "X-API-Key: test_key_12345" \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello!","timestamp":"2025-10-25T10:00:00Z","player":{"uuid":"test","name":"Test"}}' \
  | grep "X-Timing"
```

---

## Performance Targets

| Component | Good | Warning | Action Needed |
|-----------|------|---------|---------------|
| Pre-filter | <5ms | 5-20ms | >20ms |
| RAG | <50ms | 50-100ms | >100ms |
| Claude API | <1s | 1-2s | >2s |
| Database | <50ms | 50-100ms | >100ms |
| **Total p95** | **<1.5s** | **1.5-3s** | **>3s** |

---

## Common Issues & Solutions

### Issue: High Latency (p95 > 2s)

**Diagnose:**
```bash
python scripts/monitor_performance.py --count 50
# Look at "Slowest Component"
```

**Solutions by Component:**

| If Slow Component Is | Then |
|---------------------|------|
| **claude** | Optimize prompts, use caching, try Haiku model |
| **rag** | Add indexes, reduce context limit, run VACUUM |
| **db** | Add indexes, enable pooling, run VACUUM ANALYZE |
| **pre_filter** | Simplify regex patterns, reduce rules |

### Issue: Low Cache Hit Ratio (<95%)

**Diagnose:**
```bash
python scripts/profile_database.py
# Check "Cache Hit Ratio" section
```

**Fix:**
```sql
-- Increase shared_buffers in postgresql.conf
shared_buffers = 256MB  # or higher

-- Update statistics
VACUUM ANALYZE;
```

### Issue: Database Bloat (>20% dead tuples)

**Diagnose:**
```bash
python scripts/profile_database.py
# Check "Dead Tuple Analysis"
```

**Fix:**
```sql
-- Run vacuum on affected tables
VACUUM ANALYZE moderation_logs;
VACUUM ANALYZE player_history;

-- Or vacuum all tables
VACUUM ANALYZE;
```

---

## Essential Database Indexes

```sql
-- Copy/paste to add recommended indexes:

-- Moderation logs
CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_created
  ON moderation_logs(customer_id, created_at DESC);

CREATE INDEX CONCURRENTLY idx_moderation_logs_customer_player
  ON moderation_logs(customer_id, player_uuid);

-- Player history
CREATE INDEX CONCURRENTLY idx_player_history_customer_player
  ON player_history(customer_id, player_uuid);

-- Knowledge base
CREATE INDEX CONCURRENTLY idx_knowledge_base_customer_category
  ON knowledge_base(customer_id, category);

-- Usage tracking
CREATE INDEX CONCURRENTLY idx_usage_tracking_customer_date
  ON usage_tracking(customer_id, date DESC);
```

---

## Log Format

Look for this in application logs:

```
INFO: Performance timing breakdown - Total: 1234.5ms | Pre-filter: 2.3ms | RAG: 45.6ms | Claude: 1150.0ms | DB: 36.6ms
```

**JSON format:**
```json
{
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

## Monitoring Schedule

### Daily
```bash
curl http://localhost:8000/v1/metrics
# Check for anomalies in p95/p99
```

### Weekly
```bash
python scripts/monitor_performance.py --count 100
# Compare with previous week
```

### Monthly
```bash
python scripts/profile_database.py --full --output monthly_$(date +%Y%m%d).txt
# Review recommendations, add indexes
```

---

## Alert Thresholds

Set up monitoring alerts for:

```yaml
response_time_p95_ms: 2000    # Alert if p95 > 2s
response_time_p99_ms: 3000    # Alert if p99 > 3s
cache_hit_ratio_pct: 95       # Alert if cache < 95%
pre_filter_rate_pct: 30       # Alert if pre-filter < 30%
dead_tuple_pct: 20            # Alert if bloat > 20%
```

---

## Files Reference

| File | Purpose | Location |
|------|---------|----------|
| `routes.py` | API with timing instrumentation | `ai-backend/src/api/routes.py` |
| `monitor_performance.py` | Performance testing script | `scripts/monitor_performance.py` |
| `profile_database.py` | DB profiling wrapper | `scripts/profile_database.py` |
| `profile_db_queries.sql` | SQL profiling queries | `scripts/profile_db_queries.sql` |
| Full Guide | Complete documentation | `PERFORMANCE_INSTRUMENTATION.md` |

---

## Optimization Workflow

1. **Identify:** Run `monitor_performance.py` → Check "Slowest Component"
2. **Profile:** Run `profile_database.py --full` if DB-related
3. **Fix:** Add indexes, optimize queries, tune config
4. **Verify:** Re-run `monitor_performance.py` → Compare p95/p99
5. **Deploy:** Apply changes to production

---

## Cost Optimization

### Check Pre-Filter Rate
```bash
python scripts/monitor_performance.py --count 100
# Look at "Pre-Filter Rate" in summary
# Target: >40% to reduce LLM costs
```

### Optimize Strategy
- Higher pre-filter rate = Lower costs
- Each pre-filtered message saves ~$0.0002
- 50% pre-filter rate on 1M msgs = $100 saved

---

## Need Help?

1. Check logs for timing breakdown
2. Run `monitor_performance.py` to identify bottlenecks
3. Run `profile_database.py` for DB issues
4. See `PERFORMANCE_INSTRUMENTATION.md` for detailed guide
5. Review `AGENT4_PERFORMANCE_SUMMARY.md` for implementation details

---

**Last Updated:** 2025-10-25
