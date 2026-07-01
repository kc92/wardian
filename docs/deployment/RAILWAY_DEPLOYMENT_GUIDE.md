# Railway Deployment Guide - AI Moderator

**Last Updated:** 2025-10-25
**Status:** Ready for Production Deployment
**Security Fixes:** ✅ SEC-001 & SEC-002 Applied

---

## 📋 Pre-Deployment Checklist

### Security Fixes Applied ✅
- [x] **SEC-001:** API key hashing migrated from bcrypt to SHA-256 (10-50x faster)
- [x] **SEC-002:** Rate limiting implemented with slowapi + Redis
- [x] Database migration created for API key index
- [x] Redis service added to docker-compose.yml

### Files Modified/Created
- ✅ `ai-backend/src/db/crud.py` - SHA-256 hashing
- ✅ `ai-backend/src/api/rate_limiter.py` - New rate limiting module
- ✅ `ai-backend/src/api/auth.py` - Request state for rate limiter
- ✅ `ai-backend/src/main.py` - Rate limiting middleware
- ✅ `ai-backend/src/api/routes.py` - Rate limit decorators
- ✅ `ai-backend/requirements.txt` - Added slowapi
- ✅ `ai-backend/alembic/versions/20251025_001_migrate_api_key_hashing.py` - Migration
- ✅ `scripts/regenerate_api_keys.py` - Key regeneration script
- ✅ `docker-compose.yml` - Redis service
- ✅ `.env.production` - Production environment template

---

## 🚀 Railway Deployment Steps

### Step 1: Create Railway Account

1. Go to [Railway.app](https://railway.app/)
2. Sign up with GitHub account
3. Verify email address

### Step 2: Create New Project

**Via Web UI:**
1. Click "New Project"
2. Select "Deploy from GitHub repo"
3. Authorize Railway to access your GitHub
4. Select "AI Moderator" repository
5. Choose `main` branch

**Via CLI (Alternative):**
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Initialize project
cd ai-backend
railway init

# Link to repository
railway link
```

### Step 3: Add Database Services

**Add PostgreSQL:**
1. In Railway dashboard, click "New" → "Database" → "Add PostgreSQL"
2. Railway automatically provisions database
3. Copy `DATABASE_URL` from variables tab

**Add Redis:**
1. Click "New" → "Database" → "Add Redis"
2. Railway automatically provisions Redis
3. Copy `REDIS_URL` from variables tab

### Step 4: Configure Environment Variables

Go to your backend service → Variables → Add the following:

```env
# Core
ENVIRONMENT=production
API_HOST=0.0.0.0
API_PORT=8000
API_RELOAD=false

# Database (auto-set by Railway plugin)
DATABASE_URL=${{Postgres.DATABASE_URL}}
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=40

# Redis (auto-set by Railway plugin)
REDIS_URL=${{Redis.REDIS_URL}}

# AI APIs (REQUIRED)
ANTHROPIC_API_KEY=sk-ant-YOUR_KEY_HERE
OPENAI_API_KEY=sk-YOUR_KEY_HERE

# Security
API_KEY_SECRET=<generate with: python -c "import secrets; print(secrets.token_hex(32))">
CORS_ORIGINS=https://your-production-domain.com

# Logging
LOG_LEVEL=INFO
APP_VERSION=0.1.0
```

### Step 5: Configure Build Settings

**Root Directory:** `ai-backend`

**Build Command:** (Auto-detected from Dockerfile)
```bash
# Railway uses Dockerfile.prod automatically
```

**Start Command:**
```bash
gunicorn src.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT
```

**Health Check Path:** `/health`

### Step 6: Run Database Migration

**Option 1: Via Railway CLI**
```bash
# Connect to project
railway link

# Run migration
railway run alembic upgrade head
```

**Option 2: Via Railway Shell**
1. Open project in Railway dashboard
2. Go to backend service → Settings → Open Shell
3. Run:
```bash
alembic upgrade head
```

**Verify Migration:**
```bash
railway run psql $DATABASE_URL -c "\d api_keys"
# Should show idx_api_keys_key_hash_active index
```

### Step 7: Generate Production API Keys

**IMPORTANT:** All existing API keys were deactivated during migration!

1. Connect to Railway project:
```bash
railway link
```

2. Generate new keys for customers:
```bash
railway run python scripts/regenerate_api_keys.py customer@example.com "Production Key"
```

3. Send new keys to customers via secure channel

### Step 8: Deploy

**Auto-Deploy (Recommended):**
- Push to `main` branch triggers automatic deployment
- Railway builds and deploys automatically

**Manual Deploy:**
```bash
railway up
```

**Monitor Deployment:**
1. Watch logs in Railway dashboard
2. Verify deployment status
3. Check health endpoint: `https://your-app.up.railway.app/health`

### Step 9: Configure Custom Domain (Optional)

1. Go to service → Settings → Domains
2. Click "Generate Domain" for Railway subdomain
3. Or add custom domain:
   - Add domain name
   - Update DNS records as shown
   - Railway auto-provisions SSL

### Step 10: Verify Deployment

**Test Health Endpoint:**
```bash
curl https://your-app.up.railway.app/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "database": "connected",
  "timestamp": "2025-10-25T..."
}
```

**Test Rate Limiting:**
```bash
# Should return 429 after 60 requests/minute for Starter tier
for i in {1..65}; do
  curl -X POST https://your-app.up.railway.app/v1/moderate \
    -H "Authorization: Bearer YOUR_API_KEY" \
    -H "Content-Type: application/json" \
    -d '{"message": "test", "player": {"uuid": "test", "name": "Test"}, "timestamp": "2025-10-25T00:00:00Z"}'
done
```

**Test Authentication Performance:**
```bash
# Should be <10ms (vs 100-500ms with bcrypt)
time curl https://your-app.up.railway.app/v1/moderate \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"message": "test", "player": {"uuid": "test", "name": "Test"}, "timestamp": "2025-10-25T00:00:00Z"}'
```

---

## 🔍 Monitoring & Operations

### View Logs
```bash
# Via CLI
railway logs

# Via Dashboard
Go to service → Deployments → Click deployment → View logs
```

### Scale Services
```bash
# Increase replicas (Pro plan)
railway scale --replicas 3
```

### Database Backups
```bash
# Manual backup
railway run pg_dump $DATABASE_URL > backup.sql

# Restore
railway run psql $DATABASE_URL < backup.sql
```

---

## 📊 Performance Expectations

### With Security Fixes Applied

**Authentication Performance:**
- Before (bcrypt): 100-500ms per request
- After (SHA-256): <10ms per request
- **Improvement: 10-50x faster**

**Rate Limiting:**
- Starter: 60 requests/minute
- Professional: 300 requests/minute
- Enterprise: 1,000 requests/minute
- Unauthenticated: 20 requests/minute

**Database Queries:**
- Before: O(n) linear scan of all API keys
- After: O(1) indexed lookup
- **Improvement: 100x faster with 100+ customers**

---

## 🔐 Security Notes

1. **API Key Migration:** All existing API keys were deactivated and MUST be regenerated
2. **Rate Limiting:** Active on all endpoints with tier-based limits
3. **HTTPS:** Railway provides automatic SSL/TLS
4. **Environment Variables:** Stored securely in Railway, not in code
5. **Database:** Encrypted at rest (Railway feature)

---

## 🐛 Troubleshooting

### Migration Failed
```bash
# Check migration status
railway run alembic current

# Force to specific version
railway run alembic upgrade <revision_id>

# Rollback
railway run alembic downgrade -1
```

### Rate Limiting Not Working
1. Verify `REDIS_URL` is set correctly
2. Check Redis service is running in Railway
3. View logs: `railway logs --service redis`
4. Fallback: Rate limiter uses in-memory if Redis unavailable

### Authentication Slow
1. Verify migration applied: Check for `idx_api_keys_key_hash_active` index
2. Regenerate API keys (old bcrypt keys won't work)
3. Check database query performance in logs

### Service Won't Start
1. Check environment variables are set
2. Verify `DATABASE_URL` and `REDIS_URL` are correct
3. Check build logs for errors
4. Ensure `gunicorn` and `uvicorn` are in requirements.txt

---

## 📞 Support & Resources

- **Railway Docs:** https://docs.railway.app/
- **Railway Status:** https://status.railway.app/
- **AI Moderator Docs:** See `DEPLOYMENT_CHECKLIST.md`
- **Security Audit:** See `SECURITY_AUDIT_REPORT.md`
- **Security Fixes:** See `SECURITY_HARDENING_GUIDE.md`

---

## ✅ Post-Deployment Checklist

- [ ] Health endpoint responding
- [ ] Database migration applied
- [ ] Redis connected and working
- [ ] Rate limiting enforced
- [ ] API keys regenerated and distributed
- [ ] Custom domain configured (if applicable)
- [ ] Monitoring/logging set up
- [ ] Backup strategy confirmed
- [ ] Load testing completed
- [ ] Customer notification sent

---

**Deployment Complete!** 🎉

Your AI Moderator API is now live on Railway with:
- ✅ 10-50x faster authentication
- ✅ Tier-based rate limiting
- ✅ Production-ready security
- ✅ Auto-scaling infrastructure
- ✅ Automatic SSL/TLS
