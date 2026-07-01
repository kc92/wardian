# AI Moderator - Monitoring & Alerting Setup Guide

**Last Updated:** 2025-10-25
**Status:** Production Deployment Preparation
**Priority:** HIGH - Required for production operations

---

## 📊 Overview

This guide provides comprehensive monitoring and alerting setup for AI Moderator in production, covering:

- Error tracking with Sentry
- Uptime monitoring with UptimeRobot
- Railway metrics and logs
- Custom performance monitoring
- Alert configuration
- Incident response procedures

---

## 🔍 1. Sentry Error Tracking Setup

### Why Sentry?

- Real-time error tracking
- Stack trace analysis
- Performance monitoring
- Release tracking
- User context

### Installation

**Step 1: Create Sentry Account**
1. Sign up at [sentry.io](https://sentry.io/)
2. Create new project → Select "Python"
3. Copy your DSN (Data Source Name)

**Step 2: Install Sentry SDK**

Add to `ai-backend/requirements.txt`:
```txt
sentry-sdk[fastapi]>=1.40.0
```

**Step 3: Configure Sentry in Application**

Update `ai-backend/src/main.py`:

```python
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

# Initialize Sentry
if os.getenv("SENTRY_DSN"):
    sentry_sdk.init(
        dsn=os.getenv("SENTRY_DSN"),
        environment=os.getenv("ENVIRONMENT", "production"),
        traces_sample_rate=0.1,  # 10% of transactions for performance monitoring
        integrations=[
            FastApiIntegration(),
            SqlalchemyIntegration(),
        ],
        # Send PII (Personally Identifiable Information) - be careful!
        send_default_pii=False,

        # Set sample rates
        traces_sample_rate=0.1,  # Performance monitoring
        profiles_sample_rate=0.1,  # Profiling

        # Release tracking
        release=os.getenv("RAILWAY_GIT_COMMIT_SHA", "development"),

        # Additional options
        attach_stacktrace=True,
        max_breadcrumbs=50,
    )
```

**Step 4: Add Environment Variable**

In Railway dashboard → Backend service → Variables:
```env
SENTRY_DSN=https://xxxxx@xxxxx.ingest.sentry.io/xxxxx
```

**Step 5: Test Sentry Integration**

```python
# Add test endpoint (remove in production)
@app.get("/debug/sentry-test")
async def sentry_test():
    raise Exception("Sentry test error")
```

Visit `/debug/sentry-test` and check Sentry dashboard for error.

### Custom Error Context

Add custom context to errors:

```python
from sentry_sdk import set_context, set_tag, set_user

# In authentication function
set_user({"id": customer.id, "tier": customer.tier.value})
set_tag("api_key_prefix", api_key[:16])

# In moderation function
set_context("moderation", {
    "player_uuid": request.player.uuid,
    "message_length": len(request.message),
    "pre_filter_result": pre_filter_result.passed,
})
```

### Sentry Alerts

Configure in Sentry dashboard → Alerts:

1. **High Error Rate Alert**
   - Trigger: >10 errors in 5 minutes
   - Notify: Slack + Email
   - Priority: High

2. **Critical Error Alert**
   - Trigger: Any error with level=fatal
   - Notify: PagerDuty + Slack + Email
   - Priority: Critical

3. **Performance Degradation**
   - Trigger: p95 response time >2s
   - Notify: Slack
   - Priority: Medium

---

## ⏱️ 2. UptimeRobot Monitoring

### Why UptimeRobot?

- 99.9% uptime monitoring
- HTTP/HTTPS checks
- Keyword monitoring
- SSL certificate monitoring
- Multi-location checks

### Setup

**Step 1: Create UptimeRobot Account**
1. Sign up at [uptimerobot.com](https://uptimerobot.com/)
2. Choose Free plan (50 monitors, 5-minute intervals)

**Step 2: Create Monitors**

1. **Health Endpoint Monitor**
   - Type: HTTP(S)
   - URL: `https://your-api.up.railway.app/health`
   - Interval: 5 minutes
   - Keyword: `"status": "healthy"`
   - Alert when: Keyword not found OR status ≠ 200

2. **API Endpoint Monitor**
   - Type: HTTP(S)
   - URL: `https://your-api.up.railway.app/v1/moderate`
   - Method: POST
   - Headers: `Authorization: Bearer YOUR_MONITORING_API_KEY`
   - Body: `{"message": "test", "player": {"uuid": "monitor", "name": "Monitor"}, "timestamp": "2025-01-01T00:00:00Z"}`
   - Keyword: `"action"`
   - Interval: 5 minutes

3. **Dashboard Monitor**
   - Type: HTTP(S)
   - URL: `https://your-dashboard.up.railway.app`
   - Keyword: `"AI Moderator Dashboard"`
   - Interval: 5 minutes

4. **SSL Certificate Monitor**
   - Type: Port monitoring
   - Port: 443
   - Alert when: Certificate expires in <30 days

**Step 3: Configure Alert Contacts**

1. Email: `alerts@yourdomain.com`
2. Slack webhook: Create in Slack → Apps → Incoming Webhooks
3. SMS (optional, paid plan): +1-XXX-XXX-XXXX

**Step 4: Status Page (Optional)**

Create public status page:
- URL: `https://status.aimoderator.com`
- Shows: Uptime percentage, incident history
- Subscribe: Email notifications for incidents

---

## 📈 3. Railway Metrics

### Built-in Metrics

Railway provides:
- CPU usage
- Memory usage
- Network I/O
- Request count
- Response times

**Access:**
1. Railway dashboard → Your project
2. Click backend service
3. Metrics tab

### Key Metrics to Monitor

| Metric | Normal Range | Alert Threshold |
|--------|--------------|----------------|
| CPU | 10-40% | >80% for >5 min |
| Memory | 200-500 MB | >80% of limit |
| Response Time (p95) | <1s | >2s |
| Error Rate | <0.1% | >1% |
| Request Rate | Varies | Sudden 10x spike |

### Railway Alerts

Configure in Railway dashboard → Project Settings → Notifications:

1. **Resource Alerts**
   - CPU >80%: Warning
   - Memory >80%: Warning
   - Deployment failure: Critical

2. **Webhook Integration**
   ```json
   {
     "url": "https://your-webhook-endpoint.com/railway-alerts",
     "events": ["deployment.failed", "deployment.crashed", "resource.high"]
   }
   ```

---

## 🔔 4. Custom Performance Monitoring

### Implemented Monitoring

Our application already has:
- Component-level timing (src/api/routes.py)
- HTTP response headers with timing
- Database query profiling

**Example Headers:**
```
X-Response-Time: 0.523
X-Timing-Pre-Filter: 0.012
X-Timing-RAG-Retrieval: 0.089
X-Timing-Claude-API: 0.385
X-Timing-Database: 0.037
```

### Monitoring Script

Use `scripts/monitor_performance.py`:

```bash
# Monitor production API
python scripts/monitor_performance.py --url https://your-api.up.railway.app --duration 3600

# Output:
# Performance Report (1 hour):
# - Total Requests: 1,234
# - Avg Response Time: 456ms
# - p50: 423ms
# - p95: 891ms
# - p99: 1,234ms
# - Error Rate: 0.08%
```

### Custom Metrics Endpoint

Add metrics endpoint for Prometheus/Grafana integration:

```python
from prometheus_client import Counter, Histogram, generate_latest

# Define metrics
request_count = Counter('moderation_requests_total', 'Total moderation requests')
request_duration = Histogram('moderation_request_duration_seconds', 'Moderation request duration')
rate_limit_hits = Counter('rate_limit_exceeded_total', 'Rate limit exceeded count')

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type="text/plain")
```

---

## 🚨 5. Alert Configuration

### Alert Priority Levels

**P0 - Critical (Page immediately)**
- Service down (>1 minute)
- Database connection lost
- Authentication system failure
- Error rate >5%

**P1 - High (Alert within 15 minutes)**
- Error rate >1%
- Response time >5s (p95)
- CPU/Memory >90%
- Rate limit bypass detected

**P2 - Medium (Alert within 1 hour)**
- Error rate >0.5%
- Response time >2s (p95)
- Unusual traffic patterns
- Failed background jobs

**P3 - Low (Daily digest)**
- Minor errors
- Performance degradation <2s
- Non-critical warnings

### Alert Channels

**Slack Integration:**

1. Create Slack webhook
2. Configure in Sentry/UptimeRobot
3. Example message:
   ```
   🚨 CRITICAL: AI Moderator API Down
   Service: Backend API
   Status: 503 Service Unavailable
   Duration: 2 minutes
   Impact: All moderation requests failing
   Action: Investigate immediately
   Runbook: https://docs.aimoderator.com/runbooks/api-down
   ```

**PagerDuty Integration (Optional):**

For 24/7 on-call rotation:
1. Create PagerDuty account
2. Add integration in Sentry
3. Configure escalation policy

---

## 📋 6. Monitoring Checklist

### Daily Checks
- [ ] Review Sentry error reports
- [ ] Check uptime percentage (target: >99.9%)
- [ ] Review Railway metrics
- [ ] Verify backup completion
- [ ] Check disk space usage

### Weekly Checks
- [ ] Analyze performance trends
- [ ] Review rate limit violations
- [ ] Check database query performance
- [ ] Update documentation if needed
- [ ] Review and close resolved incidents

### Monthly Checks
- [ ] Security audit review
- [ ] Dependency updates
- [ ] Cost optimization review
- [ ] Capacity planning assessment
- [ ] Disaster recovery drill

---

## 🔧 7. Incident Response

### Incident Response Runbook

**Step 1: Acknowledge**
- Respond to alert within SLA
- Assign incident commander
- Start incident channel (#incident-YYYY-MM-DD)

**Step 2: Assess**
- Check Railway logs: `railway logs --tail 100`
- Check Sentry for errors
- Check UptimeRobot status
- Determine impact and severity

**Step 3: Mitigate**
- If service down: Check Railway deployment status
- If high error rate: Rollback recent deployment
- If performance issue: Scale resources or enable maintenance mode
- If security issue: Rotate compromised credentials

**Step 4: Communicate**
- Update status page
- Notify affected customers
- Post updates every 15 minutes

**Step 5: Resolve**
- Fix root cause
- Verify resolution
- Monitor for 30 minutes
- Close incident

**Step 6: Post-Mortem**
- Write incident report
- Identify root cause
- Document prevention measures
- Update runbooks

### Common Issues & Solutions

**Issue: High Response Times**
- Check: Claude API latency
- Check: Database query performance
- Check: Railway resource usage
- Solution: Scale resources or optimize queries

**Issue: Rate Limit Errors**
- Check: Sudden traffic spike
- Check: DDoS attack
- Solution: Adjust rate limits or block IP

**Issue: Database Connection Errors**
- Check: Railway database status
- Check: Connection pool exhaustion
- Solution: Restart service or increase pool size

---

## 📊 8. Dashboards

### Grafana Dashboard (Optional)

If using Grafana:

**Panels:**
1. Request Rate (requests/second)
2. Response Time (p50, p95, p99)
3. Error Rate (%)
4. Active Connections
5. Database Query Time
6. Cache Hit Rate
7. Rate Limit Violations
8. CPU/Memory Usage

### Sentry Dashboard

Configure widgets:
- Error frequency
- Issue status (new, regression, resolved)
- Release health
- Performance issues

---

## 🎯 Success Metrics

### SLIs (Service Level Indicators)

1. **Availability:** 99.9% uptime
2. **Latency:** p95 <2s, p99 <5s
3. **Error Rate:** <0.1%
4. **Throughput:** Handle tier limits without degradation

### SLOs (Service Level Objectives)

- **Uptime:** 99.9% (8.76 hours downtime/year)
- **Response Time:** p95 <2s
- **Error Budget:** 0.1% of requests can fail
- **Incident Response:** Acknowledge P0 within 5 minutes

### Monitoring Coverage

| Component | Monitoring | Alerting | Status |
|-----------|-----------|----------|--------|
| API Health | ✅ UptimeRobot | ✅ Slack/Email | Active |
| Errors | ✅ Sentry | ✅ Slack/Email | Active |
| Performance | ✅ Railway | ✅ Slack | Active |
| Database | ✅ Railway | ✅ Slack | Active |
| Rate Limiting | ✅ Custom | ✅ Sentry | Active |
| SSL Certificate | ✅ UptimeRobot | ✅ Email | Active |

---

## 🚀 Quick Start Commands

```bash
# View Railway logs
railway logs --tail 100

# Check deployment status
railway status

# Run performance monitor
python scripts/monitor_performance.py --url https://your-api.up.railway.app

# Check database performance
python scripts/profile_database.py

# Verify production readiness
python scripts/verify_production_readiness.py --environment production

# Test Sentry integration
curl https://your-api.up.railway.app/debug/sentry-test
```

---

## 📞 Contact & Escalation

**On-Call Rotation:**
- Primary: [Name] - [Phone] - [Email]
- Secondary: [Name] - [Phone] - [Email]
- Escalation: [Manager] - [Phone] - [Email]

**External Support:**
- Railway Support: support@railway.app
- Sentry Support: support@sentry.io
- Anthropic Support: support@anthropic.com

---

**Created:** 2025-10-25
**Maintained By:** DevOps Team
**Review Frequency:** Monthly
