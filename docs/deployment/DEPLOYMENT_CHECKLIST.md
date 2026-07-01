# AI MODERATOR - DEPLOYMENT CHECKLIST

**Last Updated:** 2025-10-25
**Version:** 1.0.0
**Target Environment:** Production (Railway.app)

---

## TABLE OF CONTENTS

1. [Pre-Deployment](#pre-deployment)
2. [Railway Deployment](#railway-deployment)
3. [Database Setup](#database-setup)
4. [Environment Configuration](#environment-configuration)
5. [Post-Deployment Verification](#post-deployment-verification)
6. [Monitoring Setup](#monitoring-setup)
7. [Rollback Procedures](#rollback-procedures)
8. [Troubleshooting](#troubleshooting)

---

## PRE-DEPLOYMENT

### 1. Code Readiness
- [ ] All tests passing (95%+ pass rate)
- [ ] No critical bugs or blockers
- [ ] Code reviewed and approved
- [ ] Documentation complete and up-to-date
- [ ] CHANGELOG.md updated with release notes
- [ ] Version number bumped in package.json

### 2. Security Audit
- [ ] No SQL injection vulnerabilities
- [ ] No XSS vulnerabilities
- [ ] API keys rotated (production keys generated)
- [ ] Secrets removed from code (using environment variables)
- [ ] HTTPS/SSL configured
- [ ] CORS properly configured for production domains
- [ ] Rate limiting enabled and tested

### 3. Performance Validation
- [ ] Load testing completed (100+ concurrent users)
- [ ] Response times within targets (p95 < 2s)
- [ ] Pre-filter effectiveness validated (90%+)
- [ ] Database queries optimized (<100ms)
- [ ] Frontend bundle size optimized (<500KB gzipped)

### 4. Environment Preparation
- [ ] Production .env file created (DO NOT commit to git)
- [ ] API keys generated for production (Anthropic Claude)
- [ ] Database credentials prepared
- [ ] Domain name configured (if applicable)
- [ ] SSL certificate ready (Railway provides auto-SSL)

### 5. Backup & Recovery
- [ ] Database backup strategy defined
- [ ] Rollback plan documented
- [ ] Emergency contact list prepared
- [ ] Monitoring alerts configured

---

## RAILWAY DEPLOYMENT

### Step 1: Create Railway Account
1. Go to [Railway.app](https://railway.app/)
2. Sign up with GitHub account
3. Verify email address

### Step 2: Install Railway CLI (Optional but Recommended)
```bash
# macOS/Linux
npm install -g @railway/cli

# Windows
npm install -g @railway/cli

# Login
railway login
```

### Step 3: Create New Project
1. **Via Web UI:**
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Connect your GitHub account
   - Select AI Moderator repository
   - Railway will auto-detect and deploy

2. **Via CLI:**
   ```bash
   cd ai-backend
   railway init
   railway up
   ```

### Step 4: Configure Backend Service
- [ ] Service name: `ai-moderator-backend`
- [ ] Build command: (Railway auto-detects from Dockerfile)
- [ ] Start command: `gunicorn src.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT`
- [ ] Root directory: `/ai-backend`
- [ ] Health check path: `/health`

### Step 5: Configure Dashboard Service (Optional)
If deploying dashboard separately:
- [ ] Service name: `ai-moderator-dashboard`
- [ ] Build command: `npm run build`
- [ ] Start command: `npm run preview`
- [ ] Root directory: `/dashboard`
- [ ] Environment: Node.js 18+

**Alternative:** Serve dashboard as static files from backend

---

## DATABASE SETUP

### Option 1: Railway PostgreSQL (Recommended)
1. **Add PostgreSQL Plugin:**
   - In Railway project, click "New"
   - Select "Database" → "PostgreSQL"
   - Railway will provision database automatically

2. **Get Database Credentials:**
   ```bash
   # Via CLI
   railway variables

   # Via Web UI
   # Go to PostgreSQL service → Variables
   ```

3. **Connect to Database:**
   ```bash
   # Get connection string
   railway variables get DATABASE_URL

   # Connect via psql
   psql $DATABASE_URL
   ```

4. **Initialize Schema:**
   ```bash
   # Upload schema.sql via psql
   psql $DATABASE_URL < scripts/database/schema.sql

   # Or via Railway CLI
   railway run psql $DATABASE_URL < scripts/database/schema.sql
   ```

5. **Install pgvector Extension:**
   ```sql
   -- Connect to database
   \c your_database_name

   -- Create extension
   CREATE EXTENSION IF NOT EXISTS vector;

   -- Verify
   SELECT * FROM pg_extension WHERE extname = 'vector';
   ```

### Option 2: External PostgreSQL (Neon, Supabase, etc.)
1. Create PostgreSQL 15+ database with pgvector support
2. Run schema initialization scripts
3. Add connection string to Railway environment variables

### Database Configuration Checklist
- [ ] PostgreSQL 15+ running
- [ ] pgvector extension installed (version 0.8.1+)
- [ ] Database schema created (schema.sql)
- [ ] Indexes created (optimize_queries.sql)
- [ ] Test data populated (optional for staging)
- [ ] Backups configured (automatic via Railway)
- [ ] Connection pooling configured (max 10 connections)

---

## ENVIRONMENT CONFIGURATION

### Required Environment Variables

#### Backend API (.env)
```bash
# Database
DATABASE_URL=postgresql://user:password@host:5432/database

# Anthropic Claude API
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here

# OpenAI (for embeddings)
OPENAI_API_KEY=sk-proj-your-key-here

# Application Settings
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# Security
SECRET_KEY=generate-a-secure-random-key-here
ALLOWED_HOSTS=your-domain.railway.app,your-custom-domain.com
CORS_ORIGINS=https://your-domain.com,https://dashboard.your-domain.com

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_STARTER=10
RATE_LIMIT_GROWTH=50
RATE_LIMIT_ENTERPRISE=200

# Feature Flags
ENABLE_RAG=true
ENABLE_PRE_FILTER=true
ENABLE_METRICS=true
ENABLE_CACHING=true

# Cache Settings
CACHE_TTL_PROMPT=300
CACHE_TTL_RAG=600

# Performance
WORKERS=4
MAX_CONNECTIONS=10
POOL_SIZE=5
POOL_MAX_OVERFLOW=10
```

#### Dashboard (.env)
```bash
VITE_API_BASE_URL=https://your-backend.railway.app
VITE_ENVIRONMENT=production
```

### Setting Variables in Railway

**Via Web UI:**
1. Go to project → Select service
2. Click "Variables" tab
3. Add variables one by one
4. Click "Deploy" to apply changes

**Via CLI:**
```bash
# Set single variable
railway variables set ANTHROPIC_API_KEY=sk-ant-api03-...

# Set multiple variables from file
railway variables set --from-file .env.production

# View all variables
railway variables
```

### Security Best Practices
- [ ] Never commit .env files to git
- [ ] Use Railway's built-in secret management
- [ ] Rotate API keys regularly
- [ ] Use different keys for staging vs production
- [ ] Enable 2FA on Railway account
- [ ] Limit access to production environment

---

## POST-DEPLOYMENT VERIFICATION

### 1. Health Checks
```bash
# Backend health
curl https://your-backend.railway.app/health

# Expected response:
{
  "status": "healthy",
  "timestamp": "2025-10-25T12:00:00Z",
  "version": "1.0.0",
  "database": "connected"
}

# Database health
curl https://your-backend.railway.app/health/database

# API docs
curl https://your-backend.railway.app/docs
```

### 2. Functional Tests
- [ ] Test moderation endpoint with sample message
  ```bash
  curl -X POST https://your-backend.railway.app/v1/moderate \
    -H "X-API-Key: your-production-key" \
    -H "Content-Type: application/json" \
    -d '{
      "message": "test message",
      "player_uuid": "550e8400-e29b-41d4-a716-446655440000",
      "player_name": "TestPlayer",
      "server_name": "TestServer"
    }'
  ```

- [ ] Test RAG query endpoint
- [ ] Test dashboard API endpoints
- [ ] Login to dashboard and verify all pages load
- [ ] Test analytics charts with real data

### 3. Performance Verification
- [ ] Response time < 2s (p95)
- [ ] Database queries < 100ms
- [ ] No timeout errors
- [ ] Memory usage within limits
- [ ] CPU usage acceptable

### 4. Security Verification
- [ ] HTTPS enforced (no HTTP access)
- [ ] API key authentication working
- [ ] Rate limiting active
- [ ] CORS properly configured
- [ ] No exposed secrets in logs

### 5. Database Verification
```sql
-- Connect to production database
psql $DATABASE_URL

-- Check tables exist
\dt

-- Check pgvector extension
SELECT * FROM pg_extension WHERE extname = 'vector';

-- Verify sample data (if applicable)
SELECT COUNT(*) FROM customers;
SELECT COUNT(*) FROM api_keys;
SELECT COUNT(*) FROM moderation_logs;

-- Check indexes
\di

-- Verify schema version
SELECT * FROM schema_version;
```

---

## MONITORING SETUP

### 1. Railway Built-in Monitoring
- [ ] Enable metrics in Railway dashboard
- [ ] Set up uptime monitoring
- [ ] Configure deployment notifications
- [ ] Enable automatic deploys from main branch (optional)

### 2. Sentry Error Tracking (Recommended)

**Setup:**
1. Create Sentry account at [sentry.io](https://sentry.io)
2. Create new project (Python for backend, React for dashboard)
3. Get DSN (Data Source Name)

**Backend Integration:**
```python
# ai-backend/src/main.py
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

sentry_sdk.init(
    dsn="your-sentry-dsn-here",
    integrations=[FastApiIntegration()],
    traces_sample_rate=0.1,  # 10% of requests
    environment="production",
)
```

**Dashboard Integration:**
```javascript
// dashboard/src/main.jsx
import * as Sentry from "@sentry/react";

Sentry.init({
  dsn: "your-sentry-dsn-here",
  integrations: [new Sentry.BrowserTracing()],
  tracesSampleRate: 0.1,
  environment: "production",
});
```

### 3. Uptime Monitoring
Options:
- **UptimeRobot** (free, 50 monitors)
- **Pingdom** (paid, comprehensive)
- **Railway built-in** (basic)

Configure:
- [ ] Monitor `/health` endpoint every 5 minutes
- [ ] Alert on 3 consecutive failures
- [ ] Email/SMS notifications to team

### 4. Log Aggregation
Railway provides basic logs. For advanced logging:
- **Datadog** (paid, comprehensive)
- **Logtail** (paid, simple)
- **Railway logs** (basic, free)

### 5. Performance Monitoring
- [ ] Set up APM (Application Performance Monitoring)
- [ ] Track response times
- [ ] Monitor database query performance
- [ ] Track Claude API usage and costs

### 6. Cost Tracking
- [ ] Monitor Railway usage ($5/month starter plan)
- [ ] Track Anthropic Claude API costs
- [ ] Track OpenAI API costs (embeddings)
- [ ] Set budget alerts

### 7. Alerts Configuration
Configure alerts for:
- [ ] API downtime (>5 minutes)
- [ ] Error rate >5%
- [ ] Response time >5s (p95)
- [ ] Database connection failures
- [ ] High CPU/memory usage (>80%)
- [ ] Budget exceeded

---

## ROLLBACK PROCEDURES

### Scenario 1: Deployment Failure (Code Issue)

**Symptoms:** Deployment fails, service won't start

**Rollback Steps:**
1. Via Railway Web UI:
   - Go to Deployments tab
   - Find last successful deployment
   - Click "Redeploy"

2. Via CLI:
   ```bash
   railway rollback
   ```

3. Verify:
   ```bash
   curl https://your-backend.railway.app/health
   ```

### Scenario 2: Database Migration Issue

**Symptoms:** Database errors after migration

**Rollback Steps:**
1. Connect to database:
   ```bash
   psql $DATABASE_URL
   ```

2. If using Alembic migrations:
   ```bash
   # Downgrade one version
   alembic downgrade -1

   # Or downgrade to specific version
   alembic downgrade <revision_id>
   ```

3. Manual rollback (if needed):
   ```sql
   -- Restore from backup
   pg_restore -d $DATABASE_URL backup.dump

   -- Or manually revert schema changes
   DROP TABLE new_table;
   ALTER TABLE old_table ...;
   ```

### Scenario 3: Environment Variable Issue

**Symptoms:** Service starts but features broken

**Rollback Steps:**
1. Check current variables:
   ```bash
   railway variables
   ```

2. Restore previous values:
   ```bash
   railway variables set KEY=old_value
   ```

3. Trigger redeployment:
   ```bash
   railway up
   ```

### Scenario 4: Complete Disaster Recovery

**Symptoms:** Everything is broken, need full restore

**Steps:**
1. **Restore Database:**
   ```bash
   # From Railway backup
   railway backups restore <backup_id>

   # Or from manual backup
   pg_restore -d $DATABASE_URL backup.dump
   ```

2. **Restore Code:**
   ```bash
   git revert <commit_hash>
   git push origin main
   # Railway will auto-deploy
   ```

3. **Restore Environment Variables:**
   - Use backup of .env.production
   - Restore via Railway CLI or web UI

4. **Verify Services:**
   - Check all health endpoints
   - Run smoke tests
   - Monitor for errors

### Emergency Contacts
- **Railway Support:** support@railway.app
- **Team Lead:** [Your contact]
- **DevOps:** [Your contact]
- **On-call:** [Your contact]

---

## TROUBLESHOOTING

### Issue 1: "Database connection failed"

**Symptoms:**
- Health check returns `database: disconnected`
- Errors in logs: `could not connect to server`

**Solutions:**
1. Check DATABASE_URL is correct:
   ```bash
   railway variables get DATABASE_URL
   ```

2. Verify database is running:
   ```bash
   railway status
   ```

3. Test connection manually:
   ```bash
   psql $DATABASE_URL -c "SELECT 1;"
   ```

4. Check connection pool settings:
   - Reduce `POOL_SIZE` if hitting connection limits
   - Increase `POOL_MAX_OVERFLOW` if needed

5. Restart database service (Railway UI)

### Issue 2: "502 Bad Gateway"

**Symptoms:**
- API returns 502 error
- Service shows as unhealthy in Railway

**Solutions:**
1. Check application logs:
   ```bash
   railway logs
   ```

2. Verify health endpoint works:
   ```bash
   railway run curl localhost:8000/health
   ```

3. Check if app is binding to correct port:
   ```python
   # Must use Railway's $PORT
   port = int(os.environ.get("PORT", 8000))
   uvicorn.run(app, host="0.0.0.0", port=port)
   ```

4. Increase timeout settings if needed

### Issue 3: "Rate limit exceeded" (Claude API)

**Symptoms:**
- Errors: `rate_limit_error`
- Moderation requests failing

**Solutions:**
1. Check Anthropic API dashboard for limits
2. Implement request queuing
3. Increase pre-filter effectiveness (reduce Claude calls)
4. Upgrade Anthropic API tier if needed

### Issue 4: "Out of memory"

**Symptoms:**
- App crashes randomly
- Railway shows high memory usage

**Solutions:**
1. Check memory usage:
   ```bash
   railway metrics
   ```

2. Reduce worker count:
   ```bash
   railway variables set WORKERS=2
   ```

3. Optimize cache sizes:
   ```bash
   railway variables set CACHE_MAX_SIZE=100
   ```

4. Upgrade Railway plan for more memory

### Issue 5: "Slow response times"

**Symptoms:**
- API responses >5s
- Timeouts in dashboard

**Solutions:**
1. Check database query performance:
   ```sql
   SELECT * FROM pg_stat_statements
   ORDER BY mean_exec_time DESC
   LIMIT 10;
   ```

2. Verify indexes exist:
   ```bash
   psql $DATABASE_URL < scripts/database/optimize_queries.sql
   ```

3. Check Claude API latency (usually 2-3s baseline)

4. Enable caching:
   ```bash
   railway variables set ENABLE_CACHING=true
   ```

5. Increase worker count:
   ```bash
   railway variables set WORKERS=4
   ```

### Issue 6: "CORS errors in dashboard"

**Symptoms:**
- Dashboard can't reach API
- Browser console: `CORS policy blocked`

**Solutions:**
1. Verify CORS_ORIGINS includes dashboard domain:
   ```bash
   railway variables get CORS_ORIGINS
   ```

2. Update if needed:
   ```bash
   railway variables set CORS_ORIGINS=https://dashboard.yourdomain.com
   ```

3. Check FastAPI CORS middleware configuration

### Issue 7: "pgvector extension missing"

**Symptoms:**
- Errors: `type "vector" does not exist`
- RAG queries failing

**Solutions:**
1. Connect to database:
   ```bash
   psql $DATABASE_URL
   ```

2. Install extension:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```

3. Verify:
   ```sql
   SELECT * FROM pg_extension WHERE extname = 'vector';
   ```

4. If not available, upgrade PostgreSQL or use external provider (Neon, Supabase)

---

## PRODUCTION CHECKLIST SUMMARY

### Before Deployment
- [ ] All tests passing
- [ ] Security audit complete
- [ ] Performance validated
- [ ] Backups configured
- [ ] Monitoring set up

### During Deployment
- [ ] Railway project created
- [ ] Database provisioned and initialized
- [ ] Environment variables configured
- [ ] Services deployed successfully
- [ ] Health checks passing

### After Deployment
- [ ] Functional tests passed
- [ ] Performance verified
- [ ] Monitoring active
- [ ] Team notified
- [ ] Documentation updated

### Ongoing
- [ ] Monitor error rates daily
- [ ] Review logs weekly
- [ ] Check costs weekly
- [ ] Update dependencies monthly
- [ ] Security audit quarterly

---

## ADDITIONAL RESOURCES

### Documentation
- [Railway Documentation](https://docs.railway.app/)
- [PostgreSQL on Railway](https://docs.railway.app/databases/postgresql)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [Sentry Integration](https://docs.sentry.io/platforms/python/guides/fastapi/)

### Support
- Railway Discord: https://discord.gg/railway
- Railway Support: support@railway.app
- Project Documentation: See /docs folder

### Cost Estimates
- **Railway Starter:** $5/month (includes PostgreSQL)
- **Railway Pro:** $20/month (better performance, higher limits)
- **Anthropic Claude API:** ~$0.002 per request (with pre-filtering)
- **OpenAI Embeddings:** ~$0.0001 per 1K tokens

### Recommended Tools
- **Railway CLI:** For deployment and management
- **psql:** For database administration
- **curl/Postman:** For API testing
- **Sentry:** For error tracking
- **UptimeRobot:** For uptime monitoring

---

**Last Review Date:** 2025-10-25
**Next Review Date:** 2025-11-25
**Owner:** DevOps Team
**Status:** Ready for Production
