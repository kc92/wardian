# Consolidated Specifications
## Deployment, Security, and User Documentation

---

**Document Version:** 1.0.0
**Status:** Draft
**Created:** October 24, 2025

This document consolidates the Deployment & Operations Manual, Security & Compliance Guide, and User Documentation.

---

## PART 1: DEPLOYMENT & OPERATIONS MANUAL

### 1.1 Infrastructure Setup (Railway.app MVP)

**Initial Setup:**
```bash
# 1. Create Railway project
railway login
railway init

# 2. Add PostgreSQL
railway add postgresql

# 3. Set environment variables
railway variables set CLAUDE_API_KEY=sk-ant-xxx
railway variables set ENVIRONMENT=production

# 4. Deploy backend
cd ai-backend
railway up
```

**Environment Variables:**
```
DATABASE_URL=postgresql://...  (auto-provided by Railway)
CLAUDE_API_KEY=sk-ant-xxx
STRIPE_API_KEY=sk_live_xxx
JWT_SECRET=random_secret_key
ENVIRONMENT=production
LOG_LEVEL=INFO
```

### 1.2 Monitoring & Alerts

**Sentry Integration:**
```python
import sentry_sdk

sentry_sdk.init(
    dsn="https://xxx@sentry.io/xxx",
    environment="production",
    traces_sample_rate=0.1
)
```

**Key Metrics to Monitor:**
- API response time (p50, p95, p99)
- Error rate
- Database connection pool usage
- LLM API costs
- Queue depth (manual reviews)

### 1.3 Logging Strategy

```python
import logging
import structlog

# Structured logging
logger = structlog.get_logger()

logger.info(
    "moderation_decision",
    customer_id=42,
    player_uuid="550e8400...",
    action="warn",
    severity=7,
    confidence=0.92
)
```

### 1.4 Deployment Checklist

**Pre-Deployment:**
- [ ] All tests pass
- [ ] Database migrations reviewed
- [ ] Environment variables configured
- [ ] Backup taken
- [ ] Monitoring alerts configured

**Deployment:**
- [ ] Deploy to staging
- [ ] Run smoke tests
- [ ] Monitor for 30 minutes
- [ ] Deploy to production
- [ ] Monitor for 2 hours

**Post-Deployment:**
- [ ] Verify key endpoints
- [ ] Check error rates
- [ ] Review logs
- [ ] Update documentation

---

## PART 2: SECURITY & COMPLIANCE GUIDE

### 2.1 Security Architecture

**Defense in Depth:**
1. **Network:** HTTPS/TLS 1.3, firewall rules
2. **Application:** API key auth, rate limiting, input validation
3. **Data:** Encryption at rest and in transit, minimal collection
4. **Infrastructure:** IAM policies, secrets management

### 2.2 Authentication & Authorization

**API Key Security:**
```python
import bcrypt

# Generate API key
api_key = f"sk_live_{secrets.token_urlsafe(36)}"

# Hash for storage
key_hash = bcrypt.hashpw(api_key.encode(), bcrypt.gensalt(12))

# Store only hash
db.execute(
    "INSERT INTO api_keys (customer_id, key_hash, key_prefix) VALUES ($1, $2, $3)",
    customer_id, key_hash, api_key[:15]
)

# Show key once to user
return {"api_key": api_key}  # ONLY ONCE!
```

**API Key Validation:**
```python
def validate_api_key(provided_key: str) -> Optional[int]:
    # Lookup by prefix (fast)
    prefix = provided_key[:15]

    result = db.execute(
        "SELECT customer_id, key_hash FROM api_keys WHERE key_prefix = $1 AND active = true",
        prefix
    )

    if not result:
        return None

    # Verify full key (slow but secure)
    if bcrypt.checkpw(provided_key.encode(), result['key_hash']):
        return result['customer_id']

    return None
```

### 2.3 Data Privacy & GDPR

**Data Collected:**
- Player UUIDs (pseudonymous identifiers)
- Player names (can change)
- Chat messages (for moderation only)
- Timestamps

**Data NOT Collected:**
- IP addresses
- Email addresses (unless customer provides)
- Real names
- Payment info (handled by Stripe)

**GDPR Compliance:**
```python
# Right to Access
@app.get("/v1/gdpr/data-export")
async def export_data(customer_id: int):
    """Export all customer data."""
    data = {
        "account": get_account_data(customer_id),
        "moderation_logs": get_all_logs(customer_id),
        "player_history": get_player_history(customer_id)
    }
    return JSONResponse(data)

# Right to Delete
@app.delete("/v1/gdpr/delete-account")
async def delete_account(customer_id: int):
    """Cascade delete all customer data."""
    db.execute("DELETE FROM customers WHERE id = $1", customer_id)
    # Foreign keys handle cascade
    return {"status": "deleted"}
```

### 2.4 Vulnerability Management

**Security Checklist:**
- [ ] Dependencies updated monthly
- [ ] SQL injection: Use parameterized queries (ORM)
- [ ] XSS: Output escaping, CSP headers
- [ ] CSRF: SameSite cookies, CSRF tokens
- [ ] Rate limiting: Prevent brute force
- [ ] Input validation: Pydantic models
- [ ] Secrets: Never in code, use env vars

**Security Testing:**
```bash
# Dependency scanning
safety check

# SAST
bandit -r src/

# DAST (manual penetration testing recommended)
```

### 2.5 Incident Response Plan

**Detection → Assessment → Containment → Eradication → Recovery → Post-Mortem**

**Example: API Key Leaked**
1. Immediately revoke compromised key
2. Review logs for unauthorized access
3. Notify customer
4. Generate new key
5. Document incident
6. Review detection gaps

---

## PART 3: USER DOCUMENTATION

### 3.1 Quick Start Guide

**For Minecraft Server Owners:**

**Step 1: Get API Key**
1. Sign up at https://dashboard.aimodbot.com
2. Subscribe to a plan
3. Copy your API key (starts with `sk_live_`)

**Step 2: Install Plugin**
1. Download `AIModerator-1.0.0.jar`
2. Copy to your server's `plugins/` folder
3. Restart server

**Step 3: Configure**
1. Stop server
2. Edit `plugins/AIModerator/config.yml`
3. Paste your API key:
   ```yaml
   api:
     key: "sk_live_YOUR_KEY_HERE"
   ```
4. Start server

**Step 4: Test**
1. Join your server
2. Type a test toxic message (AI will moderate it)
3. Check console logs
4. View logs at https://dashboard.aimodbot.com

### 3.2 Configuration Guide

**Automation Levels:**

| Level | What AI Can Do | Best For |
|-------|---------------|----------|
| **alert_only** | Analyze only, no actions | Testing, cautious admins |
| **auto_warn** | Send warnings automatically | Most servers (recommended) |
| **auto_mute** | Warn + mute automatically | Busy servers |
| **auto_kick** | Warn + mute + kick | Strict moderation |
| **full_auto** | All actions including bans | Trusted AI, experienced admins |

**Example config.yml:**
```yaml
api:
  key: "sk_live_abc123..."
  url: "https://api.aimodbot.com"
  timeout: 5

# Start with auto_warn, increase as you trust the system
automation_level: auto_warn

prefilter:
  enabled: true
  blocked_words:
    - "discord.gg"  # Block Discord invites
    - "your-competitor-server.com"

  spam_threshold_messages: 5
  spam_window_seconds: 10

fallback:
  # If API is down, allow messages (don't disrupt gameplay)
  on_api_error: "allow"

actions:
  warn_message: "&c⚠ Warning: Please follow server rules."
  mute_message: "&cYou have been muted for violating chat rules."

notifications:
  notify_admins: true  # Notify online admins of actions
```

### 3.3 Dashboard Guide

**Key Features:**

**Usage Dashboard:**
- Monthly message count
- Usage vs tier limit
- Cost breakdown
- Reset date

**Moderation Logs:**
- Search and filter logs
- View AI reasoning
- Export logs (CSV/JSON)

**Manual Review Queue:**
- Low-confidence decisions
- Approve/reject AI suggestions
- Customize actions

**Configuration:**
- Update automation level
- Edit server rules
- Manage blocked words
- Set confidence thresholds

### 3.4 Troubleshooting

**Problem: Plugin says "Invalid API key"**
- Check API key is correct (copy-paste carefully)
- Ensure no extra spaces
- Verify key status in dashboard

**Problem: No moderation happening**
- Check automation level (not `alert_only`)
- Check plugin logs for errors
- Test with known toxic message
- Verify API key has quota remaining

**Problem: Too many false positives**
- Lower confidence threshold
- Switch to `alert_only` mode
- Use manual review queue
- Contact support with examples

**Problem: High API costs**
- Enable pre-filtering
- Review blocked words (filter locally)
- Check for spam/flood attacks
- Consider higher tier (better rates)

### 3.5 Best Practices

**Starting Out:**
1. Use `alert_only` mode first week
2. Review AI decisions
3. Adjust server rules if needed
4. Gradually increase automation

**Ongoing:**
- Review logs weekly
- Handle manual reviews promptly
- Update blocked words as needed
- Monitor usage to avoid overage

**Advanced:**
- Fine-tune confidence thresholds
- Create custom escalation policies
- Integrate with Discord notifications
- Use API for custom integrations

### 3.6 Support

**Self-Service:**
- Documentation: https://docs.aimodbot.com
- FAQ: https://docs.aimodbot.com/faq
- Status: https://status.aimodbot.com

**Contact Support:**
- Email: support@aimodbot.com
- Response time: 24-48 hours
- Include: Server name, error messages, log excerpts

---

## Appendix: Complete Configuration Reference

```yaml
# ==================================================
# AI MODERATOR - COMPLETE CONFIGURATION REFERENCE
# ==================================================

api:
  key: "sk_live_..."              # REQUIRED: Your API key
  url: "https://api.aimodbot.com"  # Default API endpoint
  timeout: 5                       # Request timeout (seconds)
  retry_attempts: 3                # Retry failed requests

# Automation level determines what AI can do automatically
# Options: alert_only, auto_warn, auto_mute, auto_kick, full_auto
automation_level: auto_warn

# Pre-filtering catches obvious violations without AI
prefilter:
  enabled: true
  blocked_words: []              # Custom words to block
  spam_threshold_messages: 5     # Max messages in window
  spam_window_seconds: 10        # Spam detection window
  caps_threshold_percent: 80     # % of message that's caps
  caps_min_length: 10            # Min length to check caps

# Fallback behavior if API is unreachable
fallback:
  on_api_error: "allow"          # "allow" or "block"

# Messages sent to players
actions:
  warn_message: "&c⚠ Warning: Your message violated server rules."
  mute_message: "&cYou have been muted for violating chat rules."
  kick_message: "Kicked for chat violations."

# Admin notifications
notifications:
  notify_admins: true
  admin_permission: "aimod.notify"

# Logging
logging:
  log_actions: true              # Log all moderation actions
  log_all_messages: false        # Log every message (verbose)
```

---

**END OF CONSOLIDATED DOCUMENT**

These three critical operational documents provide complete guidance for deployment, security, and user adoption of the AI Game Moderator platform.
