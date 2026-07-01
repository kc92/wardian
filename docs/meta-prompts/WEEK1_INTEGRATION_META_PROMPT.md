# META-PROMPT: Week 1 Integration & Testing (Session 2)
## AI Game Moderator MVP - Days 5-7 Completion

**Version:** 2.0.0
**Created:** October 24, 2025
**Session:** Week 1 Integration Phase (Days 5-7)
**Previous Session:** Week 1 Foundation (Days 1-4) - COMPLETE ✅
**Approach:** Parallel multi-agent development with integration focus

---

## 🎯 SESSION OVERVIEW

### Quick Start

When starting this development session, you are continuing from a **completed foundation phase**. Load this prompt to:

1. **Understand what's already built** (7,000+ lines of code, 76+ tests)
2. **Get integration details** (API keys, connection strings, test data)
3. **Execute Week 1 Days 5-7 tasks** (integration, action execution, E2E testing)
4. **Prepare for Week 2** (Claude API integration preview)

---

## 📊 CURRENT STATUS DASHBOARD

### Overall Progress

```
┌─────────────────────────────────────────────────────────┐
│  AI GAME MODERATOR MVP - WEEK 1 STATUS                 │
├─────────────────────────────────────────────────────────┤
│  Week 1 Progress: Days 1-4 ✅ | Days 5-7 ⏳            │
│  Overall MVP: ████████░░░░░░░░░░░░░░ 25%              │
├─────────────────────────────────────────────────────────┤
│  COMPONENT STATUS:                                      │
│  ✅ Documentation   ████████████████████ 100%          │
│  ✅ Backend Core    ████████░░░░░░░░░░░░  40%          │
│  ✅ Plugin Core     ███████░░░░░░░░░░░░░  35%          │
│  ✅ Database        ████████████░░░░░░░░  60%          │
│  ⏳ Integration     ███░░░░░░░░░░░░░░░░░  15%          │
│  ⏳ Testing         ██░░░░░░░░░░░░░░░░░░  10%          │
├─────────────────────────────────────────────────────────┤
│  NEXT MILESTONE: Week 1 PoC Complete                   │
│  TARGET: End-to-end moderation working                 │
│  ESTIMATED TIME: 3-4 days                               │
└─────────────────────────────────────────────────────────┘
```

### Component Readiness

| Component | Status | Tests | Ready for Integration? |
|-----------|--------|-------|------------------------|
| **Backend API** | ✅ Built | 27/27 ✅ | YES - needs DB connection |
| **Minecraft Plugin** | ✅ Built | 14 📝 | YES - needs Maven build |
| **PostgreSQL DB** | ✅ Built | 35+ ✅ | YES - needs Docker start |
| **Integration** | ⏳ Pending | 0 | NO - this session's focus |

### Test Coverage Summary

- **Total Tests Written:** 76+
- **Currently Passing:** 62+ (backend + database)
- **Pending:** 14 (plugin - requires Maven)
- **Integration Tests:** 0 (to be written this session)

### Code Statistics

- **Production Code:** ~7,000 lines
- **Test Code:** ~1,700 lines
- **Documentation:** ~3,000 lines
- **Total Files Created:** 50+

---

## ✅ WHAT'S ALREADY COMPLETE (Days 1-4)

### Backend API (Agent 1) ✅

**Status:** Production-ready foundation

**Created:**
- `ai-backend/src/main.py` - FastAPI app with CORS, logging, error handling
- `ai-backend/src/api/models.py` - Pydantic request/response models (8 models)
- `ai-backend/src/api/routes.py` - Health check + mock moderation endpoints
- `ai-backend/src/api/auth.py` - API key authentication (Bearer token)
- `ai-backend/src/api/errors.py` - Custom exception hierarchy
- `ai-backend/tests/` - 27 comprehensive tests (ALL PASSING ✅)

**Features:**
- ✅ `GET /health` - Health check (no auth)
- ✅ `POST /v1/moderate` - Mock moderation (auth required)
- ✅ API key authentication middleware
- ✅ Structured error responses
- ✅ Request validation (Pydantic)
- ✅ CORS configured for localhost

**Mock Logic:**
- 60% none, 30% warn, 10% mute (weighted random)

**What's Needed:**
- ⏳ Connect to PostgreSQL database
- ⏳ Replace mock API key validation with DB lookup
- ⏳ Log moderation events to database
- ⏳ Load customer configuration from DB

---

### Minecraft Plugin (Agent 2) ✅

**Status:** Build-ready foundation

**Created:**
- `minecraft-plugin/pom.xml` - Maven config with dependencies
- `minecraft-plugin/src/main/java/com/aimod/plugin/AiModeratorPlugin.java` - Main class
- `minecraft-plugin/src/main/java/com/aimod/plugin/config/ConfigManager.java` - Config handler
- `minecraft-plugin/src/main/java/com/aimod/plugin/api/ApiClient.java` - HTTP client (OkHttp)
- `minecraft-plugin/src/main/java/com/aimod/plugin/listeners/ChatListener.java` - Event listener
- `minecraft-plugin/src/test/java/` - 14 tests (JUnit 5 + MockWebServer)

**Features:**
- ✅ Maven project structure
- ✅ Chat event listener (async)
- ✅ HTTP client with timeout handling
- ✅ Configuration system with validation
- ✅ Request/response models
- ✅ Fallback mode ("allow" or "block")

**Mock Actions:**
- Currently logs responses, doesn't execute actions

**What's Needed:**
- ⏳ Build JAR with Maven (`mvn clean package`)
- ⏳ Implement ActionExecutor class
- ⏳ Execute warn/mute/kick actions in-game
- ⏳ Test on real Minecraft server
- ⏳ Handle action execution errors

---

### PostgreSQL Database (Agent 3) ✅

**Status:** Production-ready schema

**Created:**
- `docker-compose.yml` - PostgreSQL 15 + pgAdmin
- `scripts/database/create_schema.sql` - Complete schema (9 tables, 20+ indexes)
- `scripts/database/seed_test_data.sql` - Test data with API keys
- `ai-backend/src/db/models.py` - SQLAlchemy ORM models
- `ai-backend/src/db/database.py` - Connection management
- `ai-backend/src/db/crud.py` - 40+ CRUD functions
- `ai-backend/tests/test_database.py` - 35+ tests (ALL PASSING ✅)

**Schema:**
- ✅ 9 tables (customers, api_keys, config, logs, history, users, reviews, embeddings, usage)
- ✅ 20+ indexes (B-tree, GIN, IVFFlat)
- ✅ Foreign keys with CASCADE
- ✅ Triggers for auto-updates
- ✅ Time-based partitioning ready

**Test Data:**
- ✅ 3 customers (starter, growth, enterprise tiers)
- ✅ 4 API keys (documented below)
- ✅ 4 admin users
- ✅ Sample logs and player history

**What's Needed:**
- ⏳ Start Docker containers
- ⏳ Load schema with `create_schema.sql`
- ⏳ Load test data with `seed_test_data.sql`
- ⏳ Verify connectivity from backend

---

## 🔑 INTEGRATION REFERENCE DATA

### Test API Keys (READY TO USE)

**Customer 1 (Starter Tier - Trial Status):**
```
sk_test_starter_key_12345678901234567890
```
- Tier: starter
- Status: trial
- Automation: alert_only
- Monthly quota: 50,000 messages

**Customer 2 (Growth Tier - Active Status):**
```
sk_test_growth_key_98765432109876543210
```
- Tier: growth
- Status: active
- Automation: full_auto
- Monthly quota: 200,000 messages

**Customer 3 (Enterprise Tier - Active Status):**
```
sk_test_enterprise_key_abcdefghij1234567890
```
- Tier: enterprise
- Status: active
- Automation: full_auto
- Monthly quota: 1,000,000 messages

### Connection Strings

**PostgreSQL Database:**
```
postgresql://aimod:dev_password@localhost:5432/aimod_development
```

**Backend API:**
```
http://localhost:8000
```
- Health: `http://localhost:8000/health`
- Moderate: `http://localhost:8000/v1/moderate`
- Docs: `http://localhost:8000/docs`

**pgAdmin (Optional):**
```
http://localhost:5050
```
- Email: `admin@aimod.local`
- Password: `admin`

### Test Dashboard Credentials

```
Email: admin@example.com
Password: password123
```

### Port Mapping

| Service | Host Port | Container Port | Purpose |
|---------|-----------|----------------|---------|
| PostgreSQL | 5432 | 5432 | Database |
| pgAdmin | 5050 | 80 | DB Admin UI |
| Backend API | 8000 | 8000 | FastAPI |
| Minecraft | 25565 | 25565 | Game Server (future) |

---

## 🔄 CURRENT BLOCKERS

### 1. Maven Not Installed ⚠️

**Impact:** Cannot build Minecraft plugin JAR

**Solution:**
1. Download from: https://maven.apache.org/download.cgi
2. Extract to `C:\Program Files\Apache\maven` (Windows)
3. Add to PATH: `C:\Program Files\Apache\maven\bin`
4. Verify: `mvn -version`

**Verification:**
```bash
mvn -version
# Should show: Apache Maven 3.9+ with Java 17+
```

### 2. Docker Not Started ⚠️

**Impact:** Cannot run PostgreSQL database

**Solution:**
1. Install Docker Desktop (if not installed): https://www.docker.com/products/docker-desktop/
2. Start Docker Desktop
3. Wait for Docker to fully start (check system tray icon)
4. Verify: `docker --version`

**Verification:**
```bash
docker --version
docker ps
# Should show empty list (no containers yet)
```

---

## 🤖 WEEK 1 DAYS 5-7: PARALLEL AGENT TASKS

### Integration Strategy

Launch **4 specialized agents in parallel**:

1. **Agent 1 (DevOps):** Environment setup
2. **Agent 2 (Backend):** Database integration
3. **Agent 3 (Plugin):** Action executor
4. **Agent 4 (Testing):** Integration tests

**Execution:** Use **single message with 4 Task tool calls** for true parallelism.

---

### AGENT 1: DevOps & Environment Setup

**Role:** Environment Engineer
**Duration:** 1-2 hours
**Dependencies:** None (can start immediately)

#### Tasks

**Task 1.1: Install Maven**
```bash
# Verify Java 17+ installed
java -version

# Download Maven from https://maven.apache.org/download.cgi
# Extract and add to PATH
# Verify installation
mvn -version
```

**Task 1.2: Start Docker and PostgreSQL**
```bash
# Start Docker Desktop (manual step)
# Then:
cd "C:\Users\kaine\Downloads\Coding Projects\AI Moderator"
docker-compose up -d

# Wait 10 seconds for PostgreSQL startup
sleep 10

# Verify running
docker ps
```

**Task 1.3: Load Database Schema**
```bash
# Load schema
docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/create_schema.sql

# Load test data
docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/seed_test_data.sql

# Verify
docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "\dt"
docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "SELECT email, tier FROM customers;"
```

**Task 1.4: Verify All Services**
```bash
# Test database connection
cd ai-backend
python -c "from src.db.database import test_connection; test_connection()"

# Test health endpoint
curl http://localhost:8000/health
```

**Task 1.5: Document Running Services**
Create `SERVICES_STATUS.md` with:
- List of running containers
- Port mappings
- Health check results
- Common commands (start, stop, restart)

#### Deliverables
- ✅ Maven installed and verified
- ✅ Docker running with PostgreSQL container
- ✅ Database schema loaded
- ✅ Test data present (3 customers, 4 API keys)
- ✅ All services healthy
- ✅ SERVICES_STATUS.md created

#### Success Criteria
- `mvn -version` shows Maven 3.6+
- `docker ps` shows running postgres container
- `psql` query returns 3 customers
- Backend health endpoint returns 200 OK

---

### AGENT 2: Backend Database Integration

**Role:** Backend Developer
**Duration:** 2-3 hours
**Dependencies:** Agent 1 must complete database setup

#### Tasks

**Task 2.1: Connect Backend to Database**

Update `ai-backend/src/main.py`:
```python
from src.db.database import engine, test_connection

@app.on_event("startup")
async def startup():
    logger.info("Starting AI Moderator Backend...")
    test_connection()  # Verify DB connectivity
    logger.info("Database connection verified")
```

**Task 2.2: Replace Mock Authentication**

Update `ai-backend/src/api/auth.py`:
```python
from src.db.crud import get_customer_by_api_key
from src.db.database import get_db

async def verify_api_key(
    authorization: str = Header(...),
    db = Depends(get_db)
):
    # Extract key from "Bearer <key>"
    api_key = extract_api_key(authorization)

    # Look up in database (replaces mock)
    customer = get_customer_by_api_key(db, api_key)

    if not customer or customer.status != "active":
        raise AuthenticationError("Invalid or inactive API key")

    return customer
```

**Task 2.3: Log Moderation Events to Database**

Update `ai-backend/src/api/routes.py`:
```python
from src.db.crud import create_moderation_log, increment_usage

@app.post("/v1/moderate")
async def moderate(
    request: ModerationRequest,
    customer = Depends(verify_api_key),
    db = Depends(get_db)
):
    # Generate mock decision (same as before)
    decision = generate_mock_decision(request.message)

    # Log to database (NEW)
    create_moderation_log(
        db,
        customer_id=customer.id,
        player_uuid=request.player.uuid,
        player_name=request.player.name,
        message=request.message,
        ai_category=decision.category,
        ai_severity=decision.severity,
        ai_confidence=decision.confidence,
        recommended_action=decision.action,
        final_action=decision.action
    )

    # Track usage (NEW)
    increment_usage(db, customer.id)

    return decision
```

**Task 2.4: Load Customer Configuration**

Create `ai-backend/src/api/config.py`:
```python
from src.db.crud import get_customer_config

def get_automation_level(customer_id: int, db) -> str:
    config = get_customer_config(db, customer_id)
    return config.automation_level.value
```

**Task 2.5: Add Database Health Check**

Update health endpoint:
```python
@app.get("/health")
async def health(db = Depends(get_db)):
    db_status = "healthy" if db else "unhealthy"
    return {
        "status": "ok",
        "database": db_status,
        "timestamp": datetime.utcnow()
    }
```

**Task 2.6: Write Integration Tests**

Create `ai-backend/tests/test_integration.py`:
```python
def test_database_authentication():
    """Test real API key from database"""
    response = client.post(
        "/v1/moderate",
        headers={"Authorization": "Bearer sk_test_starter_key_12345678901234567890"},
        json=test_request
    )
    assert response.status_code == 200

def test_moderation_logging():
    """Test that moderation events are logged to DB"""
    # Make moderation request
    # Query database to verify log entry exists
    pass

def test_usage_tracking():
    """Test that usage is incremented"""
    # Check initial usage count
    # Make moderation request
    # Verify usage incremented
    pass
```

#### Deliverables
- ✅ Backend connected to PostgreSQL
- ✅ Real API key authentication from database
- ✅ Moderation events logged to `moderation_logs` table
- ✅ Usage tracking in `usage_tracking` table
- ✅ Customer config loading working
- ✅ Database health check in `/health` endpoint
- ✅ Integration tests written and passing

#### Success Criteria
- Backend starts without database errors
- Authentication works with test API keys from database
- Moderation requests create log entries
- Usage count increments correctly
- All integration tests pass

---

### AGENT 3: Plugin Action Executor

**Role:** Plugin Developer
**Duration:** 3-4 hours
**Dependencies:** Agent 1 must complete Maven installation

#### Tasks

**Task 3.1: Build Plugin JAR**

```bash
cd minecraft-plugin
mvn clean package

# Verify JAR created
ls -lh target/ai-moderator-plugin-1.0.0-SNAPSHOT.jar
```

**Task 3.2: Implement ActionExecutor Class**

Create `minecraft-plugin/src/main/java/com/aimod/plugin/actions/ActionExecutor.java`:
```java
package com.aimod.plugin.actions;

import org.bukkit.entity.Player;
import org.bukkit.plugin.Plugin;

public class ActionExecutor {
    private final Plugin plugin;

    public ActionExecutor(Plugin plugin) {
        this.plugin = plugin;
    }

    public void executeAction(
        Player player,
        String action,
        String reasoning
    ) {
        switch (action.toLowerCase()) {
            case "warn":
                executeWarn(player, reasoning);
                break;
            case "mute":
                executeMute(player, reasoning);
                break;
            case "kick":
                executeKick(player, reasoning);
                break;
            case "none":
                // No action needed
                break;
            default:
                plugin.getLogger().warning("Unknown action: " + action);
        }
    }

    private void executeWarn(Player player, String reasoning) {
        player.sendMessage("§c[AI Moderator] §7Warning: " + reasoning);
        plugin.getLogger().info("WARN issued to " + player.getName() + ": " + reasoning);

        // Notify ops
        notifyAdmins("§e" + player.getName() + " §7was warned: " + reasoning);
    }

    private void executeMute(Player player, String reasoning) {
        // Log mute (actual mute requires external plugin)
        plugin.getLogger().warning(
            "MUTE recommended for " + player.getName() + ": " + reasoning
        );

        player.sendMessage("§c[AI Moderator] §7You have been flagged for review.");

        // TODO: Integrate with LiteBans or similar mute plugin
        // For now, just notify admins
        notifyAdmins("§c[MUTE NEEDED] §e" + player.getName() + " §7- " + reasoning);
    }

    private void executeKick(Player player, String reasoning) {
        String kickMessage = "§c[AI Moderator]\n§7" + reasoning;
        player.kickPlayer(kickMessage);

        plugin.getLogger().severe("KICK issued to " + player.getName() + ": " + reasoning);
        notifyAdmins("§c" + player.getName() + " §7was kicked: " + reasoning);
    }

    private void notifyAdmins(String message) {
        plugin.getServer().getOnlinePlayers().stream()
            .filter(p -> p.hasPermission("aimod.notify"))
            .forEach(p -> p.sendMessage("§8[§6AI Mod§8] " + message));
    }
}
```

**Task 3.3: Update ChatListener to Use ActionExecutor**

Update `minecraft-plugin/src/main/java/com/aimod/plugin/listeners/ChatListener.java`:
```java
// Add field
private final ActionExecutor actionExecutor;

// In constructor
this.actionExecutor = new ActionExecutor(plugin);

// In handleModerationResponse method
ModerationResponse response = // ... parse response
actionExecutor.executeAction(player, response.getAction(), response.getReasoning());
```

**Task 3.4: Add Error Handling for Actions**

Wrap action execution in try-catch:
```java
try {
    actionExecutor.executeAction(player, response.getAction(), response.getReasoning());
} catch (Exception e) {
    plugin.getLogger().severe("Failed to execute action: " + e.getMessage());
    player.sendMessage("§c[AI Moderator] §7An error occurred. Admins have been notified.");
}
```

**Task 3.5: Add Configuration for Actions**

Update `config.yml`:
```yaml
actions:
  warn:
    enabled: true
    message-prefix: "§c[AI Moderator] §7"
  mute:
    enabled: true
    notify-admins: true
  kick:
    enabled: true

notifications:
  notify-admins: true
  admin-permission: "aimod.notify"
```

**Task 3.6: Write Action Executor Tests**

Create `ActionExecutorTest.java`:
```java
@Test
public void testWarnAction() {
    // Mock player and plugin
    // Execute warn
    // Verify player received message
}

@Test
public void testKickAction() {
    // Mock player
    // Execute kick
    // Verify player was kicked with correct message
}
```

#### Deliverables
- ✅ Plugin JAR built successfully
- ✅ ActionExecutor class implemented
- ✅ Warn action working (message to player)
- ✅ Mute action implemented (log + admin notification)
- ✅ Kick action working (Bukkit API)
- ✅ ChatListener updated to use ActionExecutor
- ✅ Error handling for action execution
- ✅ Configuration for actions in config.yml
- ✅ Tests for ActionExecutor

#### Success Criteria
- `mvn clean package` builds successfully
- Warn sends message to player
- Kick removes player from server
- Mute notifies admins (full integration in Week 2)
- Actions configurable via config.yml
- Errors handled gracefully

---

### AGENT 4: Integration & End-to-End Testing

**Role:** QA Engineer / Integration Specialist
**Duration:** 2-3 hours
**Dependencies:** Agents 1, 2, and 3 must be mostly complete

#### Tasks

**Task 4.1: Set Up Test Minecraft Server**

Create `testing/minecraft-server/` directory:
```bash
mkdir -p testing/minecraft-server
cd testing/minecraft-server

# Download Paper 1.20.4
wget https://api.papermc.io/v2/projects/paper/versions/1.20.4/builds/496/downloads/paper-1.20.4-496.jar

# Create start script
echo "java -Xmx2G -Xms2G -jar paper-1.20.4-496.jar --nogui" > start.sh
chmod +x start.sh

# First start (accept EULA)
./start.sh
# (will fail - need to accept EULA)

# Accept EULA
echo "eula=true" > eula.txt

# Start again
./start.sh
```

**Task 4.2: Install Plugin on Test Server**

```bash
# Stop server
# Copy plugin JAR
cp ../../minecraft-plugin/target/ai-moderator-plugin-1.0.0-SNAPSHOT.jar plugins/

# Configure plugin
nano plugins/AIModerator/config.yml
# Set API key to: sk_test_starter_key_12345678901234567890
# Set API URL to: http://localhost:8000

# Start server
./start.sh
```

**Task 4.3: Write Integration Test Suite**

Create `ai-backend/tests/test_end_to_end.py`:
```python
def test_full_moderation_flow():
    """
    Test complete flow:
    1. Send chat message (simulated)
    2. Plugin captures and sends to backend
    3. Backend validates API key from DB
    4. Backend returns decision
    5. Backend logs event to DB
    6. Verify log entry exists
    """
    # Simulate plugin request
    response = client.post(
        "/v1/moderate",
        headers={"Authorization": "Bearer sk_test_starter_key_12345678901234567890"},
        json={
            "message": "Test message from integration test",
            "player": {"uuid": "test-integration-uuid", "name": "TestPlayer"},
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert data["action"] in ["none", "warn", "mute"]

    # Verify database log entry
    # (query moderation_logs table)
```

Create `integration_tests/test_plugin_backend.py`:
```python
def test_plugin_backend_connectivity():
    """Test that plugin can reach backend"""
    # Start backend
    # Make request from plugin (or simulate with curl)
    pass

def test_authentication_flow():
    """Test API key authentication end-to-end"""
    pass

def test_response_time():
    """Verify <2s response time requirement"""
    import time
    start = time.time()
    # Make request
    response = # ...
    end = time.time()

    assert (end - start) < 2.0, "Response time exceeded 2 seconds"
```

**Task 4.4: Performance Testing**

Create `integration_tests/test_performance.py`:
```python
def test_concurrent_requests():
    """Test handling of multiple simultaneous requests"""
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [
            executor.submit(make_moderation_request)
            for _ in range(100)
        ]

        results = [f.result() for f in futures]

    # All should succeed
    assert all(r.status_code == 200 for r in results)

def test_response_time_p95():
    """Verify p95 response time <2s"""
    times = []
    for _ in range(100):
        start = time.time()
        # Make request
        end = time.time()
        times.append(end - start)

    p95 = np.percentile(times, 95)
    assert p95 < 2.0
```

**Task 4.5: Fallback Mode Testing**

Test plugin behavior when backend is down:
```python
def test_fallback_allow_mode():
    """Test that messages are allowed when backend is unreachable"""
    # Stop backend
    # Send chat message in game
    # Verify message went through
    # Verify error logged
    pass

def test_fallback_block_mode():
    """Test that messages are blocked when backend is down (if configured)"""
    # Configure plugin fallback mode to "block"
    # Stop backend
    # Send chat message
    # Verify message was blocked
    pass
```

**Task 4.6: Create Integration Test Report**

Document in `INTEGRATION_TEST_REPORT.md`:
- Test scenarios executed
- Pass/fail results
- Performance metrics
- Issues found
- Recommendations

#### Deliverables
- ✅ Test Minecraft server set up and running
- ✅ Plugin installed and configured on test server
- ✅ End-to-end test suite written
- ✅ Performance tests written
- ✅ Fallback mode tests written
- ✅ All integration tests passing
- ✅ Response time <2s validated
- ✅ INTEGRATION_TEST_REPORT.md created

#### Success Criteria
- Can send chat message in test server
- Plugin captures message and sends to backend
- Backend returns decision within 2 seconds
- Action executed in-game (warn message shown, etc.)
- Event logged to database
- All integration tests pass
- Performance targets met (p95 <2s)

---

## ✅ WEEK 1 SUCCESS CRITERIA

Check all boxes before marking Week 1 complete:

### Environment
- [ ] Maven installed and working (`mvn -version`)
- [ ] Docker running (`docker ps`)
- [ ] PostgreSQL container running and healthy
- [ ] Database schema loaded (9 tables present)
- [ ] Test data loaded (3 customers queryable)

### Backend Integration
- [ ] Backend starts without errors
- [ ] Backend connects to PostgreSQL successfully
- [ ] Health endpoint returns database status
- [ ] API key authentication uses database (not mock)
- [ ] Moderation events logged to `moderation_logs` table
- [ ] Usage tracking increments in `usage_tracking` table
- [ ] All backend tests passing (27+ tests)

### Plugin Integration
- [ ] Plugin JAR builds successfully (`mvn clean package`)
- [ ] Plugin loads on Minecraft server without errors
- [ ] Chat events captured by plugin
- [ ] Plugin sends requests to backend API
- [ ] Plugin receives and parses responses
- [ ] ActionExecutor implemented
- [ ] Warn action working (player sees message)
- [ ] Mute action implemented (admin notification)
- [ ] Kick action working (player removed from server)
- [ ] All plugin tests passing (14+ tests)

### End-to-End Flow
- [ ] Chat message → Plugin → Backend → Database flow working
- [ ] Backend → Plugin → Action execution flow working
- [ ] Full round-trip: message sent, decision made, action executed
- [ ] Response time <2 seconds (p95)
- [ ] Fallback mode working (messages allowed/blocked when API down)
- [ ] Integration tests written and passing

### Quality Gates
- [ ] No critical bugs or errors
- [ ] All tests passing (backend, plugin, integration)
- [ ] Code documented (docstrings, Javadoc, comments)
- [ ] PROGRESS_TRACKER.md updated with session results
- [ ] Week 1 PoC demonstrable (can show working system)

---

## 🔮 WEEK 2 PREVIEW

Once Week 1 is complete, Week 2 focuses on **real AI integration** and **optimization**:

### Core Tasks

**Backend - Claude API Integration:**
- Integrate Anthropic Python SDK
- Build Claude API client (`src/ai/claude_client.py`)
- Implement prompt builder with context
- Parse Claude JSON responses
- Add retry logic and error handling
- Replace mock moderation with real AI

**Backend - Pre-Filter Engine:**
- Implement local filtering (`src/ai/prefilter.py`)
- Rules: spam, caps, links, profanity patterns
- Target: 90-95% messages filtered locally
- Reduce LLM API calls by 10x+
- Add pre-filter bypass for edge cases

**Backend - Policy Engine:**
- Implement automation levels (alert_only, semi_auto, full_auto)
- Confidence threshold checks
- Manual review queue for low-confidence decisions
- Customer-specific rule overrides

**Plugin - Enhanced Context:**
- Send player history to backend
- Include recent messages (last 5-10)
- Add server context (rules, game mode)
- Build richer request payload

**Database - RAG Preparation:**
- Enable pgvector extension
- Create `rag_embeddings` table
- Generate embeddings for knowledge base
- Implement vector similarity search

### Success Criteria (Week 2)

- [ ] Claude API integrated and working
- [ ] Pre-filter catches 90%+ obvious violations
- [ ] Real AI decisions with reasoning
- [ ] Policy engine applies automation levels correctly
- [ ] Manual review queue functional
- [ ] RAG knowledge base populated
- [ ] Cost per moderation <$0.001

---

## 🛠️ TROUBLESHOOTING GUIDE

### Maven Issues

**Problem:** `mvn: command not found`
**Solution:**
```bash
# Verify Maven installation
where mvn  # Windows
which mvn  # Linux/Mac

# If not found, add to PATH or reinstall
```

**Problem:** Maven build fails with "Java version error"
**Solution:**
```bash
# Verify Java version
java -version  # Must be 17+

# Set JAVA_HOME if needed
export JAVA_HOME=/path/to/java17  # Linux/Mac
set JAVA_HOME=C:\Path\To\Java17   # Windows
```

### Docker Issues

**Problem:** `docker: command not found`
**Solution:**
```bash
# Install Docker Desktop from https://www.docker.com/products/docker-desktop/
# After installation, restart terminal
docker --version
```

**Problem:** PostgreSQL container won't start
**Solution:**
```bash
# Check logs
docker-compose logs postgres

# Common fix: Port 5432 already in use
# Edit docker-compose.yml:
ports:
  - "5433:5432"  # Use different host port
```

**Problem:** Database connection refused
**Solution:**
```bash
# Verify container is running
docker ps | grep postgres

# Check if PostgreSQL is accepting connections
docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "SELECT 1;"

# Restart if needed
docker-compose restart postgres
```

### Backend Issues

**Problem:** `ModuleNotFoundError: No module named 'fastapi'`
**Solution:**
```bash
# Activate virtual environment
cd ai-backend
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

**Problem:** Backend can't connect to database
**Solution:**
```python
# Check environment variable
echo $DATABASE_URL

# Verify in .env file
DATABASE_URL=postgresql://aimod:dev_password@localhost:5432/aimod_development

# Test connection
python -c "from src.db.database import test_connection; test_connection()"
```

**Problem:** API key authentication fails
**Solution:**
```bash
# Verify test data loaded
docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "SELECT * FROM api_keys;"

# Should show 4 API keys including sk_test_starter_key_...

# Test with curl
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_test_starter_key_12345678901234567890" \
  -H "Content-Type: application/json" \
  -d '{"message":"test","player":{"uuid":"test","name":"test"},"timestamp":"2025-10-24T00:00:00Z"}'
```

### Plugin Issues

**Problem:** Plugin JAR won't build
**Solution:**
```bash
# Clean and rebuild
cd minecraft-plugin
mvn clean
mvn package

# Check for compilation errors
mvn compile
```

**Problem:** Plugin won't load on server
**Solution:**
```bash
# Check server logs for errors
tail -f logs/latest.log

# Common issues:
# 1. Wrong Spigot version (need 1.20.x)
# 2. Missing dependencies (check pom.xml)
# 3. Plugin.yml syntax error
```

**Problem:** Plugin can't reach backend API
**Solution:**
```yaml
# Check config.yml
api:
  url: "http://localhost:8000"  # Correct
  # NOT "http://127.0.0.1:8000" if using Docker

# Test connectivity from server
curl http://localhost:8000/health
```

### Integration Issues

**Problem:** End-to-end flow not working
**Solution:**
```bash
# Verify each component separately:

# 1. Backend health
curl http://localhost:8000/health

# 2. Database connectivity
docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "SELECT COUNT(*) FROM customers;"

# 3. Plugin loaded
# Check server console for "[AIModerator] Plugin enabled"

# 4. Test with curl (simulating plugin)
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_test_starter_key_12345678901234567890" \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello world","player":{"uuid":"550e8400-e29b-41d4-a716-446655440000","name":"steve"},"timestamp":"2025-10-24T15:00:00Z"}'
```

---

## 📝 EXECUTION INSTRUCTIONS

### Starting This Session

1. **Load This Prompt**
   ```
   "Load WEEK1_INTEGRATION_META_PROMPT.md and begin Week 1 Days 5-7 integration with parallel agents"
   ```

2. **Review Current State**
   - Read PROGRESS_TRACKER.md
   - Check SESSION_SUMMARY_2025-10-24.md
   - Verify all foundation work complete

3. **Launch Parallel Agents**
   Use **single message with 4 Task tool calls**:
   ```
   I will launch 4 agents in parallel:
   - Agent 1 (DevOps): Environment setup
   - Agent 2 (Backend): Database integration
   - Agent 3 (Plugin): Action executor
   - Agent 4 (Testing): Integration tests

   *Sends 4 Task tool calls in one message*
   ```

4. **Monitor Progress**
   - Use TodoWrite to track each agent's tasks
   - Mark tasks complete as agents finish
   - Update PROGRESS_TRACKER.md continuously

### During Development

1. **Use TodoWrite Actively**
   - Create todo for each major task
   - Mark in_progress when starting
   - Mark completed immediately when done

2. **Test Continuously**
   - Run tests after each change
   - Verify integration points
   - Check performance (<2s requirement)

3. **Update Documentation**
   - Log decisions in PROGRESS_TRACKER.md
   - Document issues and solutions
   - Update component READMEs if needed

4. **Coordinate Integration**
   - Agents 1, 2, 3 can work in parallel
   - Agent 4 needs Agents 1-3 mostly complete
   - Check integration points at milestones

### Ending This Session

1. **Update PROGRESS_TRACKER.md**
   - Add session log entry (use template)
   - List all files created/modified
   - Document test results
   - Note decisions made
   - List any blockers for next session

2. **Verify Success Criteria**
   - Check all Week 1 success criteria boxes
   - Run all tests (should be 90+ passing)
   - Test end-to-end flow
   - Validate performance targets

3. **Commit Code**
   ```bash
   git add .
   git commit -m "Week 1 Integration Complete - E2E flow working

   - Connected backend to PostgreSQL database
   - Implemented real API key authentication from DB
   - Added moderation event logging to database
   - Implemented ActionExecutor in plugin (warn/mute/kick)
   - Built plugin JAR with Maven
   - Created integration test suite
   - Validated <2s response time requirement
   - All 90+ tests passing

   🤖 Generated with Claude Code
   Co-Authored-By: Claude <noreply@anthropic.com>"
   ```

4. **Prepare for Week 2**
   - Review Week 2 Preview section
   - Note next priorities
   - Update roadmap if needed

---

## 📚 QUICK REFERENCE

### Key File Paths

**Backend:**
- `ai-backend/src/main.py` - FastAPI app
- `ai-backend/src/api/routes.py` - API endpoints
- `ai-backend/src/api/auth.py` - Authentication
- `ai-backend/src/db/crud.py` - Database operations
- `ai-backend/tests/` - Test suite

**Plugin:**
- `minecraft-plugin/src/main/java/com/aimod/plugin/AiModeratorPlugin.java` - Main class
- `minecraft-plugin/src/main/java/com/aimod/plugin/actions/ActionExecutor.java` - Action execution
- `minecraft-plugin/src/main/java/com/aimod/plugin/listeners/ChatListener.java` - Event handling
- `minecraft-plugin/pom.xml` - Build configuration

**Database:**
- `docker-compose.yml` - Database container config
- `scripts/database/create_schema.sql` - Database schema
- `scripts/database/seed_test_data.sql` - Test data
- `ai-backend/src/db/models.py` - ORM models

**Documentation:**
- `PROGRESS_TRACKER.md` - Session history and status
- `IMPLEMENTATION_ROADMAP.md` - 6-week plan
- `SESSION_SUMMARY_2025-10-24.md` - Week 1 Days 1-4 summary
- `QUICK_START_DATABASE.md` - Database quick reference

### Essential Commands

**Start Services:**
```bash
# Database
docker-compose up -d

# Backend
cd ai-backend
uvicorn src.main:app --reload

# Build Plugin
cd minecraft-plugin
mvn clean package
```

**Run Tests:**
```bash
# Backend tests
cd ai-backend
pytest tests/ -v

# Plugin tests
cd minecraft-plugin
mvn test

# Integration tests
cd ai-backend
pytest tests/test_integration.py -v
```

**Database Operations:**
```bash
# Load schema
docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/create_schema.sql

# Connect to database
docker exec -it aimod_postgres psql -U aimod -d aimod_development

# Check customers
docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "SELECT * FROM customers;"
```

**Health Checks:**
```bash
# Backend
curl http://localhost:8000/health

# Database
docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "SELECT 1;"

# Moderation endpoint
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_test_starter_key_12345678901234567890" \
  -H "Content-Type: application/json" \
  -d '{"message":"test","player":{"uuid":"test","name":"test"},"timestamp":"2025-10-24T00:00:00Z"}'
```

### Specification References

- **System Architecture:** `docs/specifications/01-system-architecture.md`
- **API Integration:** `docs/specifications/02-api-integration.md`
- **Database Design:** `docs/specifications/03-database-design.md`
- **Plugin Development:** `docs/specifications/04-plugin-development.md`
- **AI Moderation Logic:** `docs/specifications/05-ai-moderation-logic.md`
- **Operations:** `docs/specifications/06-07-08-consolidated.md`

---

## 🎬 READY TO START

You are now fully contextualized to complete **Week 1 Integration (Days 5-7)**.

**Your first action should be:**

1. Verify blockers status (Maven and Docker)
2. Launch 4 parallel agents (DevOps, Backend, Plugin, Testing)
3. Execute integration tasks
4. Test end-to-end flow
5. Update PROGRESS_TRACKER.md
6. Validate Week 1 success criteria

**Remember:**
- ✅ Maximum parallelization (4 agents in single message)
- ✅ Continuous testing and validation
- ✅ Update progress tracker frequently
- ✅ Document all decisions and issues
- ✅ Focus on integration, not new features

---

**Let's complete Week 1 and achieve the first working PoC!** 🚀

---

**END OF META-PROMPT**

*Use this prompt to continue development from Week 1 Days 1-4 completion.*
*Previous session: SESSION_SUMMARY_2025-10-24.md*
*Progress tracker: PROGRESS_TRACKER.md*
*Next phase: Week 2 (Claude API Integration)*
