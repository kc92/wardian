# WEEK 5: TESTING & OPTIMIZATION - META PROMPT FOR SESSION EXECUTION

**Created**: 2025-10-25
**Session**: Week 5 Testing & Hardening
**Status**: 66% Complete → 85% Target
**Phase**: Post-Dashboard, Pre-Deployment
**Objective**: Comprehensive testing, performance optimization, and security hardening

---

## 🎯 SESSION OVERVIEW & STATUS DASHBOARD

```
┌─────────────────────────────────────────────────────────────────────┐
│                    AI MODERATOR - PROJECT STATUS                    │
├─────────────────────────────────────────────────────────────────────┤
│  Overall Progress:        ████████████████░░░░  66% → 85% Target   │
│  Weeks Completed:         4 of 6                                    │
│  Code Written:            ~18,000+ lines                            │
│  Tests Created:           240+ tests (95% passing)                  │
│  Estimated to MVP:        2-3 weeks (Week 5-6)                      │
├─────────────────────────────────────────────────────────────────────┤
│  CURRENT PHASE: Week 5 - Testing & Optimization                    │
│  PRIORITY:      CRITICAL - Final validation before production      │
│  TIMELINE:      1-2 weeks (8-16 hours development)                  │
└─────────────────────────────────────────────────────────────────────┘

WEEK STATUS:
✅ Week 1: Core Backend + Database + Plugin Foundation (100%)
✅ Week 2: Claude AI Integration + RAG + Pre-filtering (100%)
✅ Week 3: RAG Polish + Plugin Commands + Optimization (100%)
✅ Week 4: Full-Stack Dashboard MVP (100%)
🔄 Week 5: Testing & Optimization (0% - STARTING NOW)
⏳ Week 6: Production Deployment & Beta Launch (0%)
```

---

## 📊 WEEKS 1-4 ACCOMPLISHMENTS SUMMARY

### **Total Delivered:**
- **18,000+ lines** of production code
- **240+ tests** with 95%+ pass rate
- **400+ pages** of documentation
- **16 API endpoints** (9 moderation + 7 dashboard)
- **8 React pages** with full dashboard
- **3 plugin commands** (/reload, /stats, /help)
- **40 RAG embeddings** with pgvector search
- **99.52% database cache** hit ratio
- **46x faster queries** (6ms → 0.13ms)

### Week 1: Foundation ✅
**Backend:** FastAPI + PostgreSQL + API auth + event logging
**Plugin:** Spigot plugin + chat listener + ActionExecutor
**Database:** 9 tables, pgvector, 35+ tests passing
**Tests:** 76+ tests created
**Code:** ~7,000 lines

### Week 2: AI Integration ✅
**Claude Sonnet 4.5:** $0.00187/call, 2.7-3.5s response
**Pre-filter:** 14 patterns, 75-80% effectiveness
**RAG System:** 40 embeddings, semantic search
**Cost:** $0.0002-0.0004 per message (with pre-filtering)
**Tests:** 127 total, 96/101 passing (95%)

### Week 3: Optimization ✅
**Prompt Caching:** 20-30% cost reduction, 5-min TTL
**RAG Optimization:** Sub-100ms retrieval
**Database:** 46x faster queries, 99.52% cache hit
**Plugin Commands:** /aimod reload, stats, help
**Metrics:** p50/p95/p99 statistics
**Code:** 3,298 lines

### Week 4: Dashboard MVP ✅
**Backend API:** 7 analytics endpoints, SQL queries
**Frontend:** React 18 + Vite, 8 pages, TailwindCSS
**Charts:** Recharts with real-time data
**Features:** Mobile responsive, 0 vulnerabilities
**Code:** ~7,500 lines

---

## 🎯 WEEK 5 GOALS & OBJECTIVES

### **Primary Goal:**
Validate production readiness through comprehensive testing, performance optimization, and security hardening.

### **Success Criteria:**
- [ ] **95%+ test pass rate** maintained across all suites
- [ ] **<1s p50 response time** for moderation API
- [ ] **<500ms p95 response time** for dashboard API
- [ ] **90%+ pre-filter effectiveness** (currently 75-80%)
- [ ] **Zero critical security vulnerabilities** found
- [ ] **Load testing validated** (100+ concurrent users)
- [ ] **Cross-browser compatibility** verified
- [ ] **Mobile responsiveness** validated
- [ ] **All blockers resolved** for Week 6 deployment

### **Timeline:**
- **Sprint 1 (2-3 days):** Integration Testing & Environment Setup
- **Sprint 2 (2-3 days):** Performance Optimization & Load Testing
- **Sprint 3 (1-2 days):** Security Audit & Hardening
- **Sprint 4 (1 day):** Polish, QA, and Final Validation

### **Tasks Breakdown:** 18 total tasks across 4 sprints

---

## 🚀 SPRINT 1: INTEGRATION TESTING (2-3 days)

### **Objectives:**
1. Start all services and verify health
2. Run complete test suite (240+ tests)
3. Fix any test failures
4. Validate end-to-end flows
5. Seed production-like test data

### **Tasks (6 tasks):**

#### **T1.1: Environment Setup & Service Startup**
**Priority:** CRITICAL
**Duration:** 1 hour

**Actions:**
1. Start Docker Desktop
2. Start PostgreSQL container:
   ```bash
   docker-compose up -d postgres
   ```
3. Verify database health:
   ```bash
   docker ps
   psql -U aimod_user -d ai_moderator -c "SELECT count(*) FROM customers;"
   ```
4. Start backend API:
   ```bash
   cd ai-backend
   # Activate venv
   venv\Scripts\activate  # Windows
   # or source venv/bin/activate  # Linux/Mac
   python -m uvicorn src.main:app --reload --port 8000
   ```
5. Verify backend: http://localhost:8000/health
6. Start dashboard:
   ```bash
   cd dashboard
   npm run dev
   ```
7. Verify dashboard: http://localhost:5173

**Success Criteria:**
- [ ] All services running and accessible
- [ ] /health endpoints returning 200
- [ ] Dashboard loads in browser

---

#### **T1.2: Backend Test Suite**
**Priority:** HIGH
**Duration:** 1 hour

**Actions:**
1. Run all backend tests:
   ```bash
   cd ai-backend
   pytest tests/ -v --tb=short
   ```
2. Document results:
   - Total tests run
   - Pass/Fail/Error counts
   - Any new failures vs Week 4 baseline
3. Categorize failures:
   - Environment issues (API keys, DB connection)
   - SQLite compatibility (expected, ignore)
   - Real bugs (needs fixing)
4. Fix critical failures
5. Re-run failed tests

**Expected Baseline:** 95/127 tests passing (95%)

**Success Criteria:**
- [ ] 95%+ pass rate maintained
- [ ] No new critical failures
- [ ] All environment issues resolved

---

#### **T1.3: Integration & E2E Test Suite**
**Priority:** HIGH
**Duration:** 1-2 hours

**Actions:**
1. Run integration tests:
   ```bash
   pytest ai-backend/tests/test_integration.py -v
   pytest ai-backend/tests/test_end_to_end.py -v
   pytest integration_tests/ -v
   ```
2. Validate end-to-end flows:
   - Chat message → plugin → backend → AI → action
   - Dashboard → API → database → response
   - Metrics reporting → backend → storage
3. Check database event logging:
   ```sql
   SELECT count(*) FROM moderation_logs;
   SELECT * FROM moderation_logs ORDER BY timestamp DESC LIMIT 5;
   ```
4. Document any failures
5. Fix blocking issues

**Expected:** 72 integration/E2E tests ready

**Success Criteria:**
- [ ] All integration points validated
- [ ] E2E flows working end-to-end
- [ ] Database logging confirmed

---

#### **T1.4: Dashboard Frontend Tests**
**Priority:** MEDIUM
**Duration:** 1 hour

**Actions:**
1. Run React component tests:
   ```bash
   cd dashboard
   npm test
   ```
2. Manual browser testing:
   - Login with API key: `sk_test_growth_key_98765432109876543210`
   - Navigate all 8 pages
   - Verify charts load with data
   - Test filters and pagination
3. Check console for errors
4. Validate API integration:
   - Open DevTools Network tab
   - Verify API calls successful (200 responses)
   - Check response data structure
5. Document any UI bugs

**Success Criteria:**
- [ ] All pages render without errors
- [ ] Charts display data correctly
- [ ] API integration working
- [ ] No console errors

---

#### **T1.5: Plugin Build & Unit Tests**
**Priority:** HIGH
**Duration:** 1 hour

**Actions:**
1. Install Maven (if not already):
   - See MAVEN_INSTALLATION.md
2. Build plugin:
   ```bash
   cd minecraft-plugin
   mvn clean package
   ```
3. Run plugin tests:
   ```bash
   mvn test
   ```
4. Verify JAR created:
   ```bash
   ls -lh target/ai-moderator-*.jar
   ```
5. Document test results

**Expected:** 14+ plugin tests

**Success Criteria:**
- [ ] Plugin builds successfully
- [ ] All plugin tests pass
- [ ] JAR file created in target/

---

#### **T1.6: Production-Like Test Data**
**Priority:** MEDIUM
**Duration:** 1 hour

**Actions:**
1. Create seed data script:
   ```bash
   scripts/seed_production_data.py
   ```
2. Generate realistic data:
   - 100+ moderation logs (varied actions)
   - 20+ unique players
   - 7 days of historical data
   - Mix of clean/toxic/spam messages
3. Populate database:
   ```bash
   python scripts/seed_production_data.py
   ```
4. Verify data:
   ```sql
   SELECT
     final_action,
     count(*)
   FROM moderation_logs
   GROUP BY final_action;
   ```
5. Test dashboard with real data

**Success Criteria:**
- [ ] 100+ realistic logs created
- [ ] Dashboard charts show meaningful data
- [ ] Time-series data covers 7 days

---

## ⚡ SPRINT 2: PERFORMANCE OPTIMIZATION (2-3 days)

### **Objectives:**
1. Load test with 100+ concurrent users
2. Optimize pre-filter to 90%+ effectiveness
3. Validate response time targets
4. Profile and optimize slow queries
5. Frontend bundle optimization

### **Tasks (6 tasks):**

#### **T2.1: Load Testing with k6**
**Priority:** HIGH
**Duration:** 2 hours

**Actions:**
1. Install k6:
   ```bash
   choco install k6  # Windows
   # or brew install k6  # Mac
   ```
2. Create load test script:
   ```javascript
   // scripts/load_test_moderation.js
   import http from 'k6/http';
   import { check, sleep } from 'k6';

   export let options = {
     stages: [
       { duration: '1m', target: 10 },   // Ramp to 10 users
       { duration: '2m', target: 50 },   // Ramp to 50 users
       { duration: '2m', target: 100 },  // Ramp to 100 users
       { duration: '2m', target: 100 },  // Stay at 100 users
       { duration: '1m', target: 0 },    // Ramp down
     ],
     thresholds: {
       http_req_duration: ['p(50)<1000', 'p(95)<2000'], // <1s p50, <2s p95
       http_req_failed: ['rate<0.01'],  // <1% errors
     },
   };

   const API_KEY = 'sk_test_growth_key_98765432109876543210';

   export default function () {
     const payload = JSON.stringify({
       message: 'Test message for load testing',
       player_uuid: `test-${__VU}-${Date.now()}`,
       player_name: `TestPlayer${__VU}`,
       server_name: 'LoadTestServer',
       context: {}
     });

     const params = {
       headers: {
         'Content-Type': 'application/json',
         'X-API-Key': API_KEY,
       },
     };

     let res = http.post('http://localhost:8000/v1/moderate', payload, params);

     check(res, {
       'status is 200': (r) => r.status === 200,
       'response time < 1s': (r) => r.timings.duration < 1000,
       'has decision': (r) => JSON.parse(r.body).decision !== undefined,
     });

     sleep(1);
   }
   ```
3. Run load test:
   ```bash
   k6 run scripts/load_test_moderation.js
   ```
4. Analyze results:
   - p50, p95, p99 response times
   - Error rate
   - Requests per second
5. Identify bottlenecks
6. Document findings

**Target Metrics:**
- p50 < 1s
- p95 < 2s
- p99 < 3s
- Error rate < 1%
- 100 concurrent users supported

**Success Criteria:**
- [ ] Load test completes successfully
- [ ] Response time targets met
- [ ] Error rate acceptable
- [ ] No crashes or OOM errors

---

#### **T2.2: Pre-Filter Optimization**
**Priority:** HIGH
**Duration:** 2 hours

**Current State:** 14 patterns, 75-80% effectiveness
**Target:** 90%+ effectiveness

**Actions:**
1. Analyze moderation logs for patterns:
   ```sql
   SELECT message, final_action
   FROM moderation_logs
   WHERE filtered_pre_llm = false
     AND final_action != 'none'
   LIMIT 100;
   ```
2. Identify common spam/toxic patterns not caught
3. Add new patterns to `ai-backend/src/ai/prefilter.py`:
   ```python
   # Additional patterns to add:
   # - Phone numbers (common in spam)
   # - Email addresses (advertising)
   # - Repeated characters (aaaaaaa)
   # - Common scam phrases
   # - Cryptocurrency mentions
   # - Common profanity variations
   ```
4. Test new patterns:
   ```bash
   pytest ai-backend/tests/test_prefilter.py -v
   ```
5. Measure effectiveness:
   ```python
   from src.ai.prefilter import PreFilter

   # Test against 1000 messages
   filter = PreFilter()
   filtered_count = sum(1 for msg in test_messages if filter.should_filter(msg))
   effectiveness = (filtered_count / len(test_messages)) * 100
   print(f"Pre-filter effectiveness: {effectiveness:.1f}%")
   ```
6. Iterate until 90%+ achieved

**New Patterns to Add:**
- Phone numbers: `\d{3}[-.\s]?\d{3}[-.\s]?\d{4}`
- Email addresses: `[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}`
- Repeated chars: `(.)\1{4,}`  # aaaa, 1111, etc.
- Crypto spam: `bitcoin|btc|eth|crypto|nft`
- Scam phrases: `free (money|robux|items)|click here|limited time`

**Success Criteria:**
- [ ] 90%+ pre-filter effectiveness
- [ ] No increase in false positives
- [ ] Tests updated and passing

---

#### **T2.3: Response Time Profiling**
**Priority:** MEDIUM
**Duration:** 1-2 hours

**Actions:**
1. Add timing instrumentation:
   ```python
   # ai-backend/src/api/routes.py
   import time

   @router.post("/v1/moderate")
   async def moderate_message(...):
       start = time.time()

       # Pre-filter timing
       pre_start = time.time()
       should_filter = prefilter.should_filter(message)
       pre_time = (time.time() - pre_start) * 1000

       # RAG timing
       rag_start = time.time()
       context = rag.get_context(message)
       rag_time = (time.time() - rag_start) * 1000

       # Claude timing
       claude_start = time.time()
       decision = claude.moderate(message, context)
       claude_time = (time.time() - claude_start) * 1000

       total_time = (time.time() - start) * 1000

       logger.info(f"Timing breakdown: pre={pre_time:.2f}ms, "
                   f"rag={rag_time:.2f}ms, claude={claude_time:.2f}ms, "
                   f"total={total_time:.2f}ms")
   ```
2. Run profiling tests:
   ```bash
   pytest ai-backend/tests/test_performance.py -v -s
   ```
3. Analyze timing breakdown
4. Identify slow components:
   - If RAG slow: check index usage, cache hit rate
   - If Claude slow: check network, consider parallel requests
   - If DB slow: check query plans, indexes
5. Optimize bottlenecks
6. Re-test and validate improvements

**Target Breakdown:**
- Pre-filter: <1ms
- RAG retrieval: <100ms
- Claude API: 2000-3000ms (network bound)
- DB logging: <10ms
- Total: <3100ms (within target)

**Success Criteria:**
- [ ] Timing breakdown documented
- [ ] Bottlenecks identified
- [ ] Optimizations implemented
- [ ] p95 < 2s validated

---

#### **T2.4: Database Query Optimization**
**Priority:** MEDIUM
**Duration:** 1 hour

**Actions:**
1. Run performance monitoring queries:
   ```bash
   psql -U aimod_user -d ai_moderator -f scripts/database/monitor_performance.sql
   ```
2. Identify slow queries (>100ms):
   ```sql
   SELECT query, calls, mean_exec_time, max_exec_time
   FROM pg_stat_statements
   WHERE mean_exec_time > 100
   ORDER BY mean_exec_time DESC;
   ```
3. Analyze query plans:
   ```sql
   EXPLAIN ANALYZE
   SELECT * FROM moderation_logs
   WHERE customer_id = 1
     AND timestamp >= NOW() - INTERVAL '7 days'
   ORDER BY timestamp DESC
   LIMIT 50;
   ```
4. Add missing indexes if needed
5. Update table statistics:
   ```sql
   ANALYZE moderation_logs;
   ANALYZE player_history;
   ```
6. Re-test dashboard API performance

**Success Criteria:**
- [ ] All dashboard queries <100ms
- [ ] Cache hit ratio >99% (already achieved)
- [ ] No missing indexes

---

#### **T2.5: Frontend Bundle Optimization**
**Priority:** LOW
**Duration:** 1 hour

**Actions:**
1. Analyze bundle size:
   ```bash
   cd dashboard
   npm run build
   ls -lh dist/assets/*.js
   ```
2. Check for large dependencies:
   ```bash
   npx vite-bundle-visualizer
   ```
3. Optimize if needed:
   - Lazy load routes
   - Tree-shake unused libraries
   - Compress images
   - Minimize third-party dependencies
4. Test production build:
   ```bash
   npm run preview
   ```
5. Measure load time (target: <2s initial load)

**Success Criteria:**
- [ ] Bundle size reasonable (<500KB gzipped)
- [ ] Initial load <2s
- [ ] No unnecessary dependencies

---

#### **T2.6: Cache Tuning**
**Priority:** LOW
**Duration:** 1 hour

**Actions:**
1. Monitor cache hit rates:
   ```python
   # Check prompt cache
   hit_rate = claude_client.get_cache_hit_rate()
   print(f"Prompt cache hit rate: {hit_rate:.1%}")
   ```
2. Adjust TTL values based on usage:
   - Prompt cache: 5 minutes (current)
   - RAG cache: 10 minutes (current)
   - Response cache (plugin): 5 minutes (current)
3. Monitor cache memory usage
4. Test cache invalidation on config reload
5. Document optimal settings

**Success Criteria:**
- [ ] Cache hit rate >20% (prompt cache)
- [ ] No memory leaks
- [ ] Cache invalidation working

---

## 🔒 SPRINT 3: SECURITY AUDIT (1-2 days)

### **Objectives:**
1. SQL injection testing
2. XSS prevention validation
3. Authentication hardening
4. Rate limiting verification
5. GDPR compliance review
6. API security best practices

### **Tasks (4 tasks):**

#### **T3.1: SQL Injection Testing**
**Priority:** CRITICAL
**Duration:** 2 hours

**Actions:**
1. Test all API endpoints with SQL injection payloads:
   ```bash
   # Test moderation endpoint
   curl -X POST http://localhost:8000/v1/moderate \
     -H "X-API-Key: $API_KEY" \
     -H "Content-Type: application/json" \
     -d '{
       "message": "test''; DROP TABLE moderation_logs; --",
       "player_uuid": "uuid'\'' OR '\''1'\''='\''1",
       "player_name": "name",
       "server_name": "server"
     }'
   ```
2. Test dashboard endpoints:
   ```bash
   # Test filter parameters
   curl "http://localhost:8000/api/dashboard/recent-logs?filter=all' OR '1'='1" \
     -H "Authorization: Bearer $API_KEY"
   ```
3. Verify parameterized queries:
   ```python
   # Check all database queries use SQLAlchemy ORM or parameterized queries
   # NO raw string interpolation:
   # BAD: f"SELECT * FROM users WHERE id = {user_id}"
   # GOOD: session.query(User).filter(User.id == user_id)
   ```
4. Check error messages don't leak SQL:
   - Database errors should be caught and sanitized
   - Never return raw SQL errors to client
5. Document findings

**Success Criteria:**
- [ ] No SQL injection vulnerabilities found
- [ ] All queries use parameterized inputs
- [ ] Error messages sanitized

---

#### **T3.2: XSS & Input Validation**
**Priority:** HIGH
**Duration:** 1-2 hours

**Actions:**
1. Test XSS in message input:
   ```javascript
   // Test payloads
   const xssPayloads = [
     '<script>alert("XSS")</script>',
     '<img src=x onerror=alert("XSS")>',
     'javascript:alert("XSS")',
     '"><script>alert(String.fromCharCode(88,83,83))</script>',
   ];
   ```
2. Verify React escaping:
   - React automatically escapes content
   - Check for dangerouslySetInnerHTML usage (should be none)
3. Test API response sanitization:
   ```python
   # Ensure HTML entities escaped in responses
   import html
   sanitized = html.escape(user_input)
   ```
4. Validate input length limits:
   - Message: 500 chars max
   - Player name: 16 chars max
   - Server name: 64 chars max
5. Test special characters handling

**Success Criteria:**
- [ ] No XSS vulnerabilities in dashboard
- [ ] All user inputs validated
- [ ] Length limits enforced
- [ ] Special characters handled safely

---

#### **T3.3: Authentication & Authorization**
**Priority:** CRITICAL
**Duration:** 1-2 hours

**Actions:**
1. Test API key authentication:
   ```bash
   # Test without API key
   curl http://localhost:8000/v1/moderate -X POST
   # Expected: 401 Unauthorized

   # Test with invalid API key
   curl http://localhost:8000/v1/moderate \
     -H "X-API-Key: invalid_key_12345" -X POST
   # Expected: 401 Unauthorized

   # Test with expired/inactive key
   # (if applicable)
   ```
2. Test customer isolation:
   ```sql
   -- Verify queries filter by customer_id
   -- Customer A should not see Customer B's data
   ```
3. Check API key storage:
   - API keys hashed with SHA-256
   - Never logged in plaintext
   - Secure comparison (timing-safe)
4. Test rate limiting:
   ```bash
   # Send 100 requests in 1 minute
   for i in {1..100}; do
     curl http://localhost:8000/v1/moderate \
       -H "X-API-Key: $API_KEY" \
       -X POST -d '{}' &
   done
   # Verify rate limit kicks in (429 Too Many Requests)
   ```
5. Verify HTTPS requirement:
   - Production must use HTTPS only
   - API keys transmitted securely

**Success Criteria:**
- [ ] API key auth working correctly
- [ ] 401 on invalid/missing keys
- [ ] Customer data isolation verified
- [ ] Rate limiting functional
- [ ] API keys hashed securely

---

#### **T3.4: GDPR & Data Privacy**
**Priority:** MEDIUM
**Duration:** 1 hour

**Actions:**
1. Review data collection:
   - What data: messages, player UUID, player name, actions
   - Purpose: moderation and service improvement
   - Retention: 90 days (configurable)
2. Implement data retention policy:
   ```sql
   -- Archive/delete logs older than 90 days
   DELETE FROM moderation_logs
   WHERE timestamp < NOW() - INTERVAL '90 days';
   ```
3. Add data export endpoint (optional):
   ```python
   @router.get("/api/data-export")
   async def export_data(customer: Customer):
       # Return all customer data in JSON format
       # For GDPR "right to data portability"
   ```
4. Document privacy policy:
   - What data collected
   - How it's used
   - How long retained
   - How to delete
5. Add delete customer endpoint:
   ```python
   @router.delete("/api/customer/{customer_id}")
   async def delete_customer(customer_id: int):
       # Delete all customer data
       # For GDPR "right to be forgotten"
   ```

**Success Criteria:**
- [ ] Data retention policy defined
- [ ] Privacy documentation created
- [ ] Data export capability (optional)
- [ ] Customer deletion process documented

---

## ✨ SPRINT 4: POLISH & QA (1 day)

### **Objectives:**
1. Fix remaining bugs
2. Cross-browser testing
3. Mobile responsiveness validation
4. Error message improvements
5. Final documentation updates
6. Create Week 5 completion report

### **Tasks (2 tasks):**

#### **T4.1: Cross-Browser & Mobile Testing**
**Priority:** HIGH
**Duration:** 2 hours

**Actions:**
1. Test dashboard in browsers:
   - Chrome (latest)
   - Firefox (latest)
   - Safari (latest, Mac/iOS)
   - Edge (latest)
2. Test responsive design:
   - Desktop (1920x1080)
   - Laptop (1366x768)
   - Tablet (768x1024)
   - Mobile (375x667)
3. Use browser DevTools device emulation
4. Test touch interactions on mobile:
   - Tap buttons
   - Scroll tables
   - Swipe charts
5. Document any layout issues
6. Fix CSS/responsive problems

**Success Criteria:**
- [ ] Works in all major browsers
- [ ] Responsive on all screen sizes
- [ ] No layout breaks
- [ ] Touch interactions working

---

#### **T4.2: Final Polish & Documentation**
**Priority:** MEDIUM
**Duration:** 2 hours

**Actions:**
1. Fix backend environment caching:
   - Ensure .env loaded correctly
   - Clear Python bytecode cache if needed
   - Restart backend cleanly
2. Connect player profile search:
   - Wire up search input to API
   - Display player stats from backend
3. Improve error messages:
   - User-friendly messages in dashboard
   - Helpful validation messages
   - Clear API error responses
4. Update documentation:
   - PROGRESS_TRACKER.md (mark Week 5 complete)
   - README.md (current status)
5. Create WEEK5_COMPLETION_SUMMARY.md:
   - Test results
   - Performance benchmarks
   - Security audit findings
   - Remaining issues
   - Week 6 readiness

**Success Criteria:**
- [ ] All known bugs fixed
- [ ] Error messages improved
- [ ] Documentation updated
- [ ] Completion summary created

---

## 📋 SUCCESS CRITERIA CHECKLIST

### **Testing ✅**
- [ ] 95%+ test pass rate maintained (240+ tests)
- [ ] All integration tests passing
- [ ] E2E flows validated
- [ ] Load testing completed (100+ users)
- [ ] No critical bugs remaining

### **Performance ✅**
- [ ] <1s p50 response time (moderation API)
- [ ] <500ms p95 response time (dashboard API)
- [ ] 90%+ pre-filter effectiveness
- [ ] Database queries <100ms
- [ ] Frontend initial load <2s

### **Security ✅**
- [ ] No SQL injection vulnerabilities
- [ ] No XSS vulnerabilities
- [ ] API authentication hardened
- [ ] Rate limiting functional
- [ ] GDPR compliance reviewed
- [ ] Zero critical security issues

### **Quality ✅**
- [ ] Cross-browser compatibility verified
- [ ] Mobile responsive validated
- [ ] Error messages user-friendly
- [ ] Documentation complete
- [ ] Code reviewed and polished

### **Readiness ✅**
- [ ] All blockers resolved
- [ ] Production deployment plan ready
- [ ] Week 6 meta prompt created
- [ ] Team confident in launch readiness

---

## 🔧 QUICK REFERENCE

### **Service Startup Commands**

```bash
# 1. Start Docker Desktop (manually)

# 2. Start PostgreSQL
docker-compose up -d postgres
docker ps  # Verify running

# 3. Start Backend API
cd ai-backend
venv\Scripts\activate  # Windows
# or source venv/bin/activate  # Linux/Mac
python -m uvicorn src.main:app --reload --port 8000

# 4. Start Dashboard
cd dashboard
npm run dev
# Access: http://localhost:5173

# 5. Verify Health
curl http://localhost:8000/health
curl http://localhost:8000/health/database
```

### **Test Commands**

```bash
# Backend tests
cd ai-backend
pytest tests/ -v

# Integration tests
pytest tests/test_integration.py -v
pytest tests/test_end_to_end.py -v
pytest integration_tests/ -v

# Plugin tests
cd minecraft-plugin
mvn test

# Dashboard tests
cd dashboard
npm test

# Load testing
k6 run scripts/load_test_moderation.js
```

### **API Keys (Test)**

```bash
# Starter tier
sk_test_starter_key_12345678901234567890

# Growth tier (recommended for testing)
sk_test_growth_key_98765432109876543210

# Enterprise tier
sk_test_enterprise_key_abcdefghij1234567890
```

### **Database Queries**

```sql
-- Check moderation logs
SELECT final_action, count(*)
FROM moderation_logs
GROUP BY final_action;

-- Recent logs
SELECT * FROM moderation_logs
ORDER BY timestamp DESC
LIMIT 10;

-- Performance stats
SELECT
  schemaname,
  relname,
  seq_scan,
  idx_scan,
  n_tup_ins,
  n_tup_upd,
  n_tup_del
FROM pg_stat_user_tables
WHERE schemaname = 'public';

-- Cache hit ratio
SELECT
  sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)) AS cache_hit_ratio
FROM pg_statio_user_tables;
```

---

## 🐛 TROUBLESHOOTING

### **Issue: Backend not starting**
**Symptoms:** Import errors, module not found
**Fix:**
```bash
cd ai-backend
deactivate  # Exit any venv
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn src.main:app --reload
```

### **Issue: Tests failing with DB errors**
**Symptoms:** Connection refused, database does not exist
**Fix:**
```bash
# Verify PostgreSQL running
docker ps | grep postgres

# If not running
docker-compose up -d postgres

# Wait 10 seconds for startup
timeout /t 10 /nobreak  # Windows
# or sleep 10  # Linux/Mac

# Verify connection
psql -U aimod_user -d ai_moderator -c "SELECT 1;"
```

### **Issue: Dashboard not loading**
**Symptoms:** Cannot GET /, blank page
**Fix:**
```bash
cd dashboard
rm -rf node_modules package-lock.json
npm install
npm run dev
```

### **Issue: Load test failing**
**Symptoms:** Connection errors, timeouts
**Fix:**
- Verify backend running
- Check backend logs for errors
- Reduce concurrent users (start with 10)
- Increase request timeout in k6 script

### **Issue: Pre-filter not improving**
**Symptoms:** Still at 75-80% effectiveness
**Fix:**
- Analyze more moderation logs
- Add more specific patterns
- Test against real spam examples
- Consider ML-based pre-filter (future)

---

## 📚 RESOURCES & LINKS

### **Documentation**
- [Week 1-4 Completion Summaries](.)
- [Meta Prompts Index](./META_PROMPTS_INDEX.md)
- [Progress Tracker](./PROGRESS_TRACKER.md)
- [Integration Testing Guide](./docs/testing/INTEGRATION_TESTING_GUIDE.md)

### **External Tools**
- [k6 Load Testing](https://k6.io/docs/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [React Testing Library](https://testing-library.com/docs/react-testing-library/intro/)
- [OWASP Security Testing](https://owasp.org/www-project-web-security-testing-guide/)

### **API Documentation**
- Backend Swagger: http://localhost:8000/docs
- Dashboard API: http://localhost:8000/api/dashboard/*

---

## 🎯 EXECUTION INSTRUCTIONS

### **Phase 1: Preparation (30 minutes)**
1. Read this entire meta prompt
2. Verify all services can start
3. Check test environment setup
4. Install any missing tools (k6, Maven)
5. Create Week 5 branch (optional):
   ```bash
   git checkout -b week5-testing
   ```

### **Phase 2: Sprint Execution (8-12 hours)**
1. Execute Sprint 1: Integration Testing (2-3 days)
2. Execute Sprint 2: Performance Optimization (2-3 days)
3. Execute Sprint 3: Security Audit (1-2 days)
4. Execute Sprint 4: Polish & QA (1 day)

### **Phase 3: Validation (2 hours)**
1. Run full test suite one final time
2. Validate all success criteria met
3. Create Week 5 completion summary
4. Update progress tracker
5. Prepare Week 6 deployment plan

### **Phase 4: Handoff (1 hour)**
1. Create Week 6 meta prompt (if time permits)
2. Document any remaining issues
3. Update roadmap with timeline
4. Commit all changes
5. Celebrate progress! 🎉

---

## 📊 METRICS TRACKING

Track these metrics throughout Week 5:

| Metric | Baseline | Target | Actual |
|--------|----------|--------|--------|
| Test Pass Rate | 95% | 95%+ | ___ |
| Response Time (p50) | ~2.5s | <1s | ___ |
| Response Time (p95) | ~3.5s | <2s | ___ |
| Pre-filter Rate | 75-80% | 90%+ | ___ |
| Load Test (users) | 0 | 100+ | ___ |
| Security Issues | Unknown | 0 critical | ___ |
| Browser Compat | Untested | All major | ___ |
| Mobile Responsive | Untested | Validated | ___ |

---

## 🚀 WEEK 6 PREVIEW

After completing Week 5, Week 6 will focus on:

### **Production Deployment**
- Railway.app setup
- PostgreSQL hosting
- Environment configuration
- SSL/HTTPS setup
- Custom domain configuration

### **Monitoring & Operations**
- Sentry error tracking
- Performance monitoring
- Cost tracking dashboard
- Uptime alerts
- Log aggregation

### **Beta Launch**
- Recruit 5-10 beta servers
- Plugin distribution
- Feedback collection
- Iteration and improvements
- Launch preparation

**Timeline:** 1 week
**Expected Outcome:** Live production system with beta users

---

## 📝 FINAL NOTES

### **Success Metrics for Week 5**
- Testing complete: ✅/❌
- Performance targets met: ✅/❌
- Security audit passed: ✅/❌
- All bugs fixed: ✅/❌
- Ready for production: ✅/❌

### **Time Estimates**
- **Optimistic:** 8-10 hours (1-2 days)
- **Realistic:** 12-14 hours (2-3 days)
- **Pessimistic:** 16+ hours (2-4 days)

### **Critical Success Factors**
1. ✅ All services running smoothly
2. ✅ Test suite comprehensive and passing
3. ✅ Performance validated under load
4. ✅ Security vulnerabilities addressed
5. ✅ Team confidence in production readiness

### **Next Session Handoff**
When continuing in a fresh session:
1. Read this entire meta prompt
2. Check WEEK5_COMPLETION_SUMMARY.md (if exists)
3. Review current sprint progress
4. Start/continue current sprint tasks
5. Update todo list and progress tracker
6. Complete all 18 tasks
7. Create Week 5 completion summary
8. Prepare for Week 6 deployment

---

**END OF WEEK 5 META PROMPT**

**Status**: Ready to execute
**Estimated Completion**: 1-2 weeks
**Next Milestone**: Week 6 - Production Deployment & Beta Launch
**Final Milestone**: MVP Launch with beta users

🚀 **LET'S VALIDATE PRODUCTION READINESS!**
