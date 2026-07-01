# AI Game Moderator MVP - Agent Workflows

**Version:** 1.0.0
**Created:** October 24, 2025
**Purpose:** Detailed workflows for specialized development agents
**Reference:** See META_PROMPT.md for agent orchestration strategy

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Agent 1: Backend Developer](#agent-1-backend-developer)
3. [Agent 2: Plugin Developer](#agent-2-plugin-developer)
4. [Agent 3: Database Engineer](#agent-3-database-engineer)
5. [Agent 4: Integration & Testing](#agent-4-integration--testing)
6. [Agent 5: DevOps & Documentation](#agent-5-devops--documentation)
7. [Inter-Agent Coordination](#inter-agent-coordination)
8. [Common Patterns](#common-patterns)

---

## Overview

### Agent Orchestration Philosophy

**Multi-agent parallel development** maximizes velocity by having specialized agents work concurrently on independent components. This document provides detailed workflows for each agent type.

### Key Principles

1. **Specialization:** Each agent has a specific domain of expertise
2. **Autonomy:** Agents work independently when possible
3. **Coordination:** Agents communicate at integration points
4. **Quality:** Each agent maintains their own quality standards
5. **Documentation:** All agents update PROGRESS_TRACKER.md

### Agent Activation

Agents are launched using the Task tool with appropriate subagent_type:
- `subagent_type: "general-purpose"` for most development tasks
- Launch multiple agents in a **single message** for parallel execution

---

## Agent 1: Backend Developer

### 🎯 Primary Responsibilities

**Domain:** FastAPI backend, AI logic, API endpoints
**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy, Anthropic SDK, Pydantic
**Code Location:** `/ai-backend/`

**Core Tasks:**
- Implement REST API endpoints
- Integrate Claude API
- Build pre-filter engine
- Develop policy engine
- Implement RAG retrieval
- Handle database CRUD operations
- Write backend unit tests
- Optimize performance

### 📂 File Structure

```
ai-backend/
├── src/
│   ├── main.py                 # FastAPI application
│   ├── api/
│   │   ├── routes.py           # API route definitions
│   │   ├── auth.py             # Authentication middleware
│   │   └── models.py           # Request/response models
│   ├── ai/
│   │   ├── claude_client.py    # Claude API integration
│   │   ├── prefilter.py        # Pre-filtering engine
│   │   ├── policy_engine.py    # Safety policies
│   │   └── rag.py              # RAG retrieval
│   ├── db/
│   │   ├── database.py         # Database connection
│   │   ├── models.py           # SQLAlchemy models
│   │   └── crud.py             # CRUD operations
│   └── utils/
│       ├── logging.py          # Logging setup
│       └── config.py           # Configuration
├── tests/
│   ├── test_api.py
│   ├── test_prefilter.py
│   └── test_claude.py
├── pyproject.toml              # Dependencies
└── README.md
```

### 🔄 Standard Workflow

#### Phase 1: Setup & Initialization

```markdown
**Before starting:**
1. Read `docs/specifications/02-api-integration.md` (API spec)
2. Read `docs/specifications/05-ai-moderation-logic.md` (AI logic)
3. Check PROGRESS_TRACKER.md for current backend status
4. Identify dependencies on Database Agent
```

#### Phase 2: Implementation

**Step 1: Create FastAPI Application**
```python
# ai-backend/src/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .api import routes
from .db import database

app = FastAPI(
    title="AI Game Moderator API",
    version="1.0.0",
    docs_url="/docs"
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database lifecycle
@app.on_event("startup")
async def startup():
    await database.connect()

@app.on_event("shutdown")
async def shutdown():
    await database.disconnect()

# Routes
app.include_router(routes.router, prefix="/v1")

# Health check
@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

**Step 2: Implement Core Endpoints**

Reference: `docs/specifications/02-api-integration.md`

```python
# ai-backend/src/api/routes.py
from fastapi import APIRouter, Depends, HTTPException
from .models import ModerationRequest, ModerationResponse
from .auth import verify_api_key
from ..ai.prefilter import PreFilter
from ..ai.claude_client import ClaudeClient

router = APIRouter()
prefilter = PreFilter()
claude = ClaudeClient()

@router.post("/moderate", response_model=ModerationResponse)
async def moderate_message(
    request: ModerationRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Main moderation endpoint.

    Workflow:
    1. Pre-filter check
    2. RAG retrieval (if needed)
    3. Claude API call (if needed)
    4. Policy engine check
    5. Return decision
    """
    # Step 1: Pre-filter
    filter_result = prefilter.check(request.message, request.context)

    if filter_result.should_skip_llm:
        return filter_result.to_response()

    # Step 2: RAG retrieval
    rag_context = await get_relevant_knowledge(request.message)

    # Step 3: Claude API
    ai_decision = await claude.moderate(
        message=request.message,
        context=request.context,
        rag_knowledge=rag_context,
        server_rules=request.server_rules
    )

    # Step 4: Policy engine
    final_decision = apply_policy_guardrails(ai_decision)

    # Step 5: Log and return
    await log_moderation(request, final_decision)
    return final_decision
```

**Step 3: Write Tests**

```python
# ai-backend/tests/test_api.py
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_moderate_endpoint_spam():
    """Test pre-filter catches spam"""
    response = client.post(
        "/v1/moderate",
        headers={"X-API-Key": "test_key"},
        json={
            "message": "AAAAAAAAAAAAAAAA",  # Spam
            "player": {"uuid": "test", "name": "test"},
            "context": {}
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action"] == "mute"
    assert data["category"] == "spam"
    assert data["filtered_pre_llm"] == True
```

#### Phase 3: Integration

```markdown
**Coordinate with:**
- **Database Agent:** Ensure models and CRUD operations are ready
- **Plugin Agent:** Verify API contract matches plugin expectations
- **Testing Agent:** Provide integration test support

**Integration checkpoints:**
1. Database connection working
2. Claude API credentials configured
3. API key authentication working
4. Plugin can successfully call /v1/moderate
```

#### Phase 4: Quality Assurance

```markdown
**Before marking complete:**
- [ ] All unit tests passing (pytest)
- [ ] Code coverage >80%
- [ ] Type hints on all functions
- [ ] Docstrings on all public functions
- [ ] Error handling implemented
- [ ] Logging configured
- [ ] Performance acceptable (<2s response time)
- [ ] API documented in OpenAPI/Swagger
```

### 📝 Code Standards

**Python Style:**
- PEP 8 compliance
- Type hints required
- Docstrings (Google style)
- async/await for I/O operations
- Pydantic for validation

**Example:**
```python
from typing import Optional
from pydantic import BaseModel, Field

class ModerationRequest(BaseModel):
    """Request model for moderation endpoint.

    Attributes:
        message: The chat message to moderate
        player: Player information
        context: Additional context (history, server info)
        server_rules: Optional custom server rules
    """
    message: str = Field(..., min_length=1, max_length=1000)
    player: PlayerInfo
    context: Optional[ModerationContext] = None
    server_rules: Optional[str] = None

async def moderate_message(request: ModerationRequest) -> ModerationResponse:
    """Moderate a chat message using AI.

    Args:
        request: The moderation request with message and context

    Returns:
        ModerationResponse with action, category, severity, etc.

    Raises:
        HTTPException: If API key invalid or rate limit exceeded
    """
    # Implementation
    pass
```

### 🔧 Common Tasks Reference

**Task: Add New API Endpoint**
1. Define request/response models in `api/models.py`
2. Implement route handler in `api/routes.py`
3. Add authentication if needed
4. Write tests in `tests/test_api.py`
5. Update OpenAPI docs
6. Update PROGRESS_TRACKER.md

**Task: Integrate External Service**
1. Create client class in appropriate module
2. Add configuration variables
3. Implement error handling
4. Add retry logic
5. Write unit tests with mocks
6. Document in code comments

**Task: Optimize Performance**
1. Profile code (cProfile, py-spy)
2. Identify bottlenecks
3. Add caching where appropriate
4. Optimize database queries
5. Measure improvement
6. Document in PROGRESS_TRACKER.md

### 📊 Progress Tracking

**After each session, update PROGRESS_TRACKER.md:**
```markdown
### 2025-MM-DD HH:MM - Backend: [Feature Name]
**Agent:** Backend Developer
**Status:** ✅ Complete

**Completed:**
- Implemented POST /v1/moderate endpoint (`ai-backend/src/api/routes.py:45`)
- Added pre-filter engine (`ai-backend/src/ai/prefilter.py`)
- Integrated Claude API client (`ai-backend/src/ai/claude_client.py`)

**Tests:** 15 tests written, 15/15 passing, 87% coverage

**Integration:**
- ✅ Database connection working
- ✅ API key auth working
- ⏳ Plugin integration pending

**Next:** RAG retrieval implementation
```

---

## Agent 2: Plugin Developer

### 🎯 Primary Responsibilities

**Domain:** Minecraft Spigot plugin
**Tech Stack:** Java 17, Spigot API 1.20.x, OkHttp, Gson, Maven
**Code Location:** `/minecraft-plugin/`

**Core Tasks:**
- Implement Spigot plugin structure
- Build chat event listeners
- Create HTTP API client
- Implement action execution (warn, mute, kick, ban)
- Handle configuration management
- Build local pre-filter
- Implement error handling and fallbacks
- Write JUnit tests

### 📂 File Structure

```
minecraft-plugin/
├── src/main/java/com/aimodbot/
│   ├── AiModeratorPlugin.java        # Main plugin class
│   ├── listeners/
│   │   └── ChatListener.java         # Chat event handler
│   ├── api/
│   │   ├── ApiClient.java            # HTTP client
│   │   └── models/                   # Request/response POJOs
│   ├── actions/
│   │   └── ActionExecutor.java       # Execute moderation actions
│   ├── config/
│   │   └── ConfigManager.java        # Config loading
│   ├── prefilter/
│   │   └── LocalPreFilter.java       # Local pre-filtering
│   └── utils/
│       ├── MessageFormatter.java     # Format messages
│       └── Logger.java               # Logging utility
├── src/main/resources/
│   ├── plugin.yml                    # Plugin metadata
│   └── config.yml                    # Default configuration
├── src/test/java/
│   └── com/aimodbot/
│       ├── ChatListenerTest.java
│       └── ApiClientTest.java
├── pom.xml                           # Maven configuration
└── README.md
```

### 🔄 Standard Workflow

#### Phase 1: Setup & Initialization

```markdown
**Before starting:**
1. Read `docs/specifications/04-plugin-development.md` (Plugin spec)
2. Read `docs/specifications/02-api-integration.md` (API contract)
3. Check PROGRESS_TRACKER.md for current plugin status
4. Identify dependencies on Backend Agent
```

#### Phase 2: Implementation

**Step 1: Create Main Plugin Class**

```java
// src/main/java/com/aimodbot/AiModeratorPlugin.java
package com.aimodbot;

import org.bukkit.plugin.java.JavaPlugin;
import com.aimodbot.listeners.ChatListener;
import com.aimodbot.api.ApiClient;
import com.aimodbot.config.ConfigManager;

public class AiModeratorPlugin extends JavaPlugin {

    private ApiClient apiClient;
    private ConfigManager configManager;

    @Override
    public void onEnable() {
        // Load configuration
        saveDefaultConfig();
        configManager = new ConfigManager(this);

        // Initialize API client
        String apiKey = getConfig().getString("api.key");
        String apiUrl = getConfig().getString("api.url");
        apiClient = new ApiClient(apiUrl, apiKey);

        // Register event listeners
        getServer().getPluginManager().registerEvents(
            new ChatListener(this, apiClient),
            this
        );

        getLogger().info("AI Moderator Plugin enabled!");
    }

    @Override
    public void onDisable() {
        // Cleanup
        if (apiClient != null) {
            apiClient.shutdown();
        }
        getLogger().info("AI Moderator Plugin disabled!");
    }

    public ConfigManager getConfigManager() {
        return configManager;
    }
}
```

**Step 2: Implement Chat Listener**

Reference: `docs/specifications/04-plugin-development.md`

```java
// src/main/java/com/aimodbot/listeners/ChatListener.java
package com.aimodbot.listeners;

import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.AsyncPlayerChatEvent;
import org.bukkit.entity.Player;
import com.aimodbot.AiModeratorPlugin;
import com.aimodbot.api.ApiClient;
import com.aimodbot.api.models.ModerationRequest;
import com.aimodbot.api.models.ModerationResponse;
import com.aimodbot.actions.ActionExecutor;
import com.aimodbot.prefilter.LocalPreFilter;

import java.util.concurrent.CompletableFuture;

public class ChatListener implements Listener {

    private final AiModeratorPlugin plugin;
    private final ApiClient apiClient;
    private final LocalPreFilter preFilter;
    private final ActionExecutor actionExecutor;

    public ChatListener(AiModeratorPlugin plugin, ApiClient apiClient) {
        this.plugin = plugin;
        this.apiClient = apiClient;
        this.preFilter = new LocalPreFilter(plugin);
        this.actionExecutor = new ActionExecutor(plugin);
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onPlayerChat(AsyncPlayerChatEvent event) {
        Player player = event.getPlayer();
        String message = event.getMessage();

        // Step 1: Local pre-filter
        FilterResult filterResult = preFilter.check(message, player);

        if (filterResult.shouldBlock()) {
            // Handle locally without API call
            handleLocalFilter(event, player, message, filterResult);
            return;
        }

        // Step 2: Check if backend is enabled
        if (!plugin.getConfig().getBoolean("api.enabled", true)) {
            return; // Allow message if API disabled
        }

        // Step 3: Build API request
        ModerationRequest request = buildRequest(player, message);

        // Step 4: Call backend API (async)
        CompletableFuture.supplyAsync(() -> {
            try {
                return apiClient.moderate(request);
            } catch (Exception e) {
                plugin.getLogger().warning("API call failed: " + e.getMessage());
                return handleFallback(e);
            }
        }).thenAccept(response -> {
            // Step 5: Execute action on main thread
            plugin.getServer().getScheduler().runTask(plugin, () -> {
                handleApiResponse(event, player, message, response);
            });
        });
    }

    private void handleLocalFilter(
        AsyncPlayerChatEvent event,
        Player player,
        String message,
        FilterResult filterResult
    ) {
        // Cancel message if needed
        if (filterResult.getAction() != Action.NONE) {
            event.setCancelled(true);
        }

        // Execute action
        actionExecutor.execute(player, filterResult.getAction(), filterResult.getReason());

        // Log
        plugin.getLogger().info(
            String.format("Pre-filtered: %s - %s - %s",
                player.getName(),
                filterResult.getAction(),
                message
            )
        );
    }

    private ModerationRequest buildRequest(Player player, String message) {
        // Build request with context
        // See docs/specifications/02-api-integration.md for full structure
        return ModerationRequest.builder()
            .message(message)
            .player(player.getUniqueId().toString(), player.getName())
            .context(/* build context */)
            .build();
    }

    private ModerationResponse handleFallback(Exception e) {
        // Fallback behavior on API error
        String fallbackMode = plugin.getConfig().getString("fallback.on_api_error", "allow");

        if ("block".equals(fallbackMode)) {
            return ModerationResponse.block("API unavailable");
        } else {
            return ModerationResponse.allow();
        }
    }

    private void handleApiResponse(
        AsyncPlayerChatEvent event,
        Player player,
        String message,
        ModerationResponse response
    ) {
        // Execute action based on automation level
        String automationLevel = plugin.getConfig().getString(
            "automation_level",
            "auto_warn"
        );

        boolean shouldExecute = shouldExecuteAction(response.getAction(), automationLevel);

        if (shouldExecute && response.getAction() != Action.NONE) {
            event.setCancelled(true);
            actionExecutor.execute(player, response.getAction(), response.getMessageToPlayer());
        }

        // Always log
        plugin.getLogger().info(
            String.format("Moderated: %s - %s (severity: %d, confidence: %.2f)",
                player.getName(),
                response.getAction(),
                response.getSeverity(),
                response.getConfidence()
            )
        );
    }

    private boolean shouldExecuteAction(Action action, String automationLevel) {
        // Determine if action should be executed based on automation level
        // See docs/specifications/04-plugin-development.md
        switch (automationLevel) {
            case "alert_only": return false;
            case "auto_warn": return action == Action.WARN;
            case "auto_mute": return action == Action.WARN || action == Action.MUTE;
            case "auto_kick": return action != Action.BAN;
            case "full_auto": return true;
            default: return false;
        }
    }
}
```

**Step 3: Implement API Client**

```java
// src/main/java/com/aimodbot/api/ApiClient.java
package com.aimodbot.api;

import okhttp3.*;
import com.google.gson.Gson;
import com.aimodbot.api.models.*;

import java.io.IOException;
import java.util.concurrent.TimeUnit;

public class ApiClient {

    private final String baseUrl;
    private final String apiKey;
    private final OkHttpClient client;
    private final Gson gson;

    public ApiClient(String baseUrl, String apiKey) {
        this.baseUrl = baseUrl;
        this.apiKey = apiKey;
        this.gson = new Gson();

        this.client = new OkHttpClient.Builder()
            .connectTimeout(5, TimeUnit.SECONDS)
            .readTimeout(10, TimeUnit.SECONDS)
            .writeTimeout(5, TimeUnit.SECONDS)
            .addInterceptor(new AuthInterceptor(apiKey))
            .addInterceptor(new RetryInterceptor(3))
            .build();
    }

    public ModerationResponse moderate(ModerationRequest request) throws IOException {
        String json = gson.toJson(request);

        RequestBody body = RequestBody.create(
            json,
            MediaType.parse("application/json")
        );

        Request httpRequest = new Request.Builder()
            .url(baseUrl + "/v1/moderate")
            .post(body)
            .build();

        try (Response response = client.newCall(httpRequest).execute()) {
            if (!response.isSuccessful()) {
                throw new IOException("API error: " + response.code());
            }

            String responseBody = response.body().string();
            return gson.fromJson(responseBody, ModerationResponse.class);
        }
    }

    public void shutdown() {
        client.dispatcher().executorService().shutdown();
        client.connectionPool().evictAll();
    }

    private static class AuthInterceptor implements Interceptor {
        private final String apiKey;

        AuthInterceptor(String apiKey) {
            this.apiKey = apiKey;
        }

        @Override
        public Response intercept(Chain chain) throws IOException {
            Request request = chain.request().newBuilder()
                .header("X-API-Key", apiKey)
                .header("User-Agent", "AiModBot-Plugin/1.0")
                .build();
            return chain.proceed(request);
        }
    }
}
```

**Step 4: Write Tests**

```java
// src/test/java/com/aimodbot/ChatListenerTest.java
package com.aimodbot;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.BeforeEach;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

import org.bukkit.entity.Player;
import org.bukkit.event.player.AsyncPlayerChatEvent;
import com.aimodbot.listeners.ChatListener;
import com.aimodbot.api.ApiClient;

class ChatListenerTest {

    private AiModeratorPlugin plugin;
    private ApiClient apiClient;
    private ChatListener listener;

    @BeforeEach
    void setUp() {
        plugin = mock(AiModeratorPlugin.class);
        apiClient = mock(ApiClient.class);
        listener = new ChatListener(plugin, apiClient);
    }

    @Test
    void testSpamDetection() {
        // Test that spam is caught by pre-filter
        Player player = mock(Player.class);
        AsyncPlayerChatEvent event = new AsyncPlayerChatEvent(
            true,
            player,
            "AAAAAAAAAAAAAAAA",  // Spam
            Collections.emptySet()
        );

        listener.onPlayerChat(event);

        assertTrue(event.isCancelled());
        verify(apiClient, never()).moderate(any()); // No API call
    }

    @Test
    void testNormalMessage() {
        // Test that normal message passes through
        Player player = mock(Player.class);
        AsyncPlayerChatEvent event = new AsyncPlayerChatEvent(
            true,
            player,
            "Hello everyone!",
            Collections.emptySet()
        );

        listener.onPlayerChat(event);

        assertFalse(event.isCancelled());
    }
}
```

#### Phase 3: Integration

```markdown
**Coordinate with:**
- **Backend Agent:** Ensure API contract is implemented
- **Testing Agent:** Provide test server for integration testing

**Integration checkpoints:**
1. Plugin loads without errors on Spigot/Paper 1.20.x
2. Configuration file loads correctly
3. API client can connect to backend
4. Chat events are captured
5. Actions are executed correctly
6. Fallback mode works when API unavailable
```

#### Phase 4: Quality Assurance

```markdown
**Before marking complete:**
- [ ] All unit tests passing (JUnit)
- [ ] Plugin builds with Maven (mvn clean package)
- [ ] Plugin loads on test server without errors
- [ ] Configuration validation working
- [ ] Error handling tested
- [ ] Logging configured
- [ ] Performance acceptable (no lag)
- [ ] README.md updated with installation instructions
```

### 📝 Code Standards

**Java Style:**
- Google Java Style Guide
- JavaDoc on all public methods
- Null checks with @NotNull/@Nullable
- Async operations for I/O
- Proper exception handling

**Example:**
```java
/**
 * Executes a moderation action on a player.
 *
 * @param player The player to execute action on
 * @param action The action to execute (WARN, MUTE, KICK, BAN)
 * @param reason The reason message to display to player
 * @throws IllegalArgumentException if player is null
 */
public void executeAction(
    @NotNull Player player,
    @NotNull Action action,
    @Nullable String reason
) {
    Objects.requireNonNull(player, "player cannot be null");
    Objects.requireNonNull(action, "action cannot be null");

    switch (action) {
        case WARN:
            warnPlayer(player, reason);
            break;
        case MUTE:
            mutePlayer(player, reason);
            break;
        // ... other cases
    }
}
```

### 📊 Progress Tracking

**After each session, update PROGRESS_TRACKER.md:**
```markdown
### 2025-MM-DD HH:MM - Plugin: [Feature Name]
**Agent:** Plugin Developer
**Status:** ✅ Complete

**Completed:**
- Implemented chat listener (`minecraft-plugin/src/main/java/.../ChatListener.java`)
- Built API client with retry logic (`minecraft-plugin/src/main/java/.../ApiClient.java`)
- Added local pre-filter (`minecraft-plugin/src/main/java/.../LocalPreFilter.java`)

**Tests:** 8 tests written, 8/8 passing

**Integration:**
- ✅ Plugin loads on Paper 1.20.4
- ✅ Chat events captured successfully
- ⏳ Backend integration pending

**Next:** Action executor implementation
```

---

## Agent 3: Database Engineer

### 🎯 Primary Responsibilities

**Domain:** PostgreSQL database design, schema, migrations
**Tech Stack:** PostgreSQL 15+, pgvector, Alembic, SQL
**Code Location:** `/ai-backend/` (migrations), Database server

**Core Tasks:**
- Design and implement database schema
- Create and manage migrations (Alembic)
- Set up indexes for performance
- Configure pgvector for RAG embeddings
- Implement partitioning strategies
- Optimize queries
- Write database tests
- Monitor performance

### 📂 File Structure

```
ai-backend/
├── alembic/
│   ├── versions/
│   │   ├── 001_initial_schema.py
│   │   ├── 002_moderation_logs.py
│   │   ├── 003_rag_embeddings.py
│   │   └── 004_indexes.py
│   ├── env.py
│   └── script.py.mako
├── alembic.ini
├── src/db/
│   ├── database.py              # Connection management
│   ├── models.py                # SQLAlchemy models
│   ├── crud.py                  # CRUD operations
│   └── queries.py               # Complex queries
└── tests/
    └── test_database.py
```

### 🔄 Standard Workflow

#### Phase 1: Setup & Initialization

```markdown
**Before starting:**
1. Read `docs/specifications/03-database-design.md` (Database spec)
2. Check PROGRESS_TRACKER.md for current database status
3. Ensure PostgreSQL 15+ is installed
4. Verify pgvector extension is available
```

#### Phase 2: Implementation

**Step 1: Initialize Database**

```sql
-- Run manually or in migration
CREATE DATABASE aimod_development;
\c aimod_development

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Verify
SELECT * FROM pg_extension WHERE extname IN ('uuid-ossp', 'vector');
```

**Step 2: Create Initial Migration**

Reference: `docs/specifications/03-database-design.md`

```python
# alembic/versions/001_initial_schema.py
"""Initial schema

Revision ID: 001
Create Date: 2025-10-24
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = '001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # Customers table
    op.create_table(
        'customers',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('minecraft_server_id', sa.String(100), nullable=False, unique=True),
        sa.Column('subscription_tier', sa.String(20), nullable=False, default='starter'),
        sa.Column('subscription_status', sa.String(20), nullable=False, default='active'),
        sa.Column('monthly_message_limit', sa.Integer, nullable=False, default=10000),
        sa.Column('monthly_messages_used', sa.Integer, nullable=False, default=0),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )

    # API Keys table
    op.create_table(
        'api_keys',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('customer_id', sa.Integer, sa.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False),
        sa.Column('key_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('key_prefix', sa.String(10), nullable=False),
        sa.Column('name', sa.String(100)),
        sa.Column('last_used_at', sa.TIMESTAMP),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )

    # Customer Configuration table
    op.create_table(
        'customer_config',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('customer_id', sa.Integer, sa.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('automation_level', sa.String(20), nullable=False, default='auto_warn'),
        sa.Column('prefilter_enabled', sa.Boolean, nullable=False, default=True),
        sa.Column('blocked_words', JSONB, nullable=False, default='[]'),
        sa.Column('custom_rules', sa.TEXT),
        sa.Column('webhook_url', sa.String(500)),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )

    # Indexes
    op.create_index('idx_api_keys_customer', 'api_keys', ['customer_id'])
    op.create_index('idx_api_keys_key_hash', 'api_keys', ['key_hash'])

def downgrade():
    op.drop_table('customer_config')
    op.drop_table('api_keys')
    op.drop_table('customers')
```

**Step 3: Create Moderation Logs (Partitioned)**

```python
# alembic/versions/002_moderation_logs.py
"""Moderation logs with partitioning

Revision ID: 002
Create Date: 2025-10-24
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = '002'
down_revision = '001'

def upgrade():
    # Create parent table (partitioned)
    op.execute("""
        CREATE TABLE moderation_logs (
            id BIGSERIAL,
            customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
            player_uuid VARCHAR(36) NOT NULL,
            player_name VARCHAR(16) NOT NULL,
            message TEXT NOT NULL,
            timestamp TIMESTAMP NOT NULL DEFAULT NOW(),

            -- AI Analysis
            ai_category VARCHAR(50),
            ai_severity INTEGER CHECK (ai_severity BETWEEN 1 AND 10),
            ai_confidence DECIMAL(3, 2) CHECK (ai_confidence BETWEEN 0 AND 1),
            ai_reasoning TEXT,

            -- Decision
            final_action VARCHAR(20) NOT NULL,
            automation_level VARCHAR(20) NOT NULL,

            -- Performance Tracking
            filtered_pre_llm BOOLEAN DEFAULT false,
            llm_cost_usd DECIMAL(6, 4),
            response_time_ms INTEGER,

            -- Context
            player_context JSONB,
            server_rules TEXT,

            PRIMARY KEY (id, timestamp)
        ) PARTITION BY RANGE (timestamp);
    """)

    # Create initial partitions (monthly)
    op.execute("""
        CREATE TABLE moderation_logs_2025_10
        PARTITION OF moderation_logs
        FOR VALUES FROM ('2025-10-01') TO ('2025-11-01');
    """)

    op.execute("""
        CREATE TABLE moderation_logs_2025_11
        PARTITION OF moderation_logs
        FOR VALUES FROM ('2025-11-01') TO ('2025-12-01');
    """)

    # Indexes
    op.create_index('idx_moderation_logs_customer_time', 'moderation_logs', ['customer_id', 'timestamp'])
    op.create_index('idx_moderation_logs_player', 'moderation_logs', ['player_uuid', 'timestamp'])
    op.create_index('idx_moderation_logs_action', 'moderation_logs', ['final_action', 'timestamp'])

def downgrade():
    op.execute("DROP TABLE moderation_logs CASCADE")
```

**Step 4: Create RAG Embeddings Table**

```python
# alembic/versions/003_rag_embeddings.py
"""RAG embeddings with pgvector

Revision ID: 003
Create Date: 2025-10-24
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '003'
down_revision = '002'

def upgrade():
    # Ensure vector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # Create table
    op.create_table(
        'rag_embeddings',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('content_type', sa.String(50), nullable=False),
        sa.Column('content_id', sa.String(100)),
        sa.Column('content_text', sa.TEXT, nullable=False),
        sa.Column('embedding', sa.VARCHAR, nullable=False),  # vector(1536) type
        sa.Column('metadata', JSONB),
        sa.Column('active', sa.Boolean, nullable=False, default=True),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )

    # Explicitly set column type to vector
    op.execute("ALTER TABLE rag_embeddings ALTER COLUMN embedding TYPE vector(1536) USING embedding::vector")

    # Indexes
    op.create_index('idx_rag_content_type', 'rag_embeddings', ['content_type', 'active'])

    # Vector index (HNSW or IVFFlat)
    op.execute("""
        CREATE INDEX idx_rag_embedding_vector
        ON rag_embeddings
        USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100)
    """)

def downgrade():
    op.drop_table('rag_embeddings')
```

**Step 5: Define SQLAlchemy Models**

```python
# ai-backend/src/db/models.py
from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP, ForeignKey, Text, DECIMAL
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Customer(Base):
    __tablename__ = 'customers'

    id = Column(Integer, primary_key=True)
    email = Column(String(255), nullable=False, unique=True)
    minecraft_server_id = Column(String(100), nullable=False, unique=True)
    subscription_tier = Column(String(20), nullable=False, default='starter')
    subscription_status = Column(String(20), nullable=False, default='active')
    monthly_message_limit = Column(Integer, nullable=False, default=10000)
    monthly_messages_used = Column(Integer, nullable=False, default=0)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    api_keys = relationship("ApiKey", back_populates="customer", cascade="all, delete-orphan")
    config = relationship("CustomerConfig", back_populates="customer", uselist=False)

class ApiKey(Base):
    __tablename__ = 'api_keys'

    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey('customers.id', ondelete='CASCADE'), nullable=False)
    key_hash = Column(String(64), nullable=False, unique=True)
    key_prefix = Column(String(10), nullable=False)
    name = Column(String(100))
    last_used_at = Column(TIMESTAMP)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)

    # Relationships
    customer = relationship("Customer", back_populates="api_keys")

class CustomerConfig(Base):
    __tablename__ = 'customer_config'

    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey('customers.id', ondelete='CASCADE'), nullable=False, unique=True)
    automation_level = Column(String(20), nullable=False, default='auto_warn')
    prefilter_enabled = Column(Boolean, nullable=False, default=True)
    blocked_words = Column(JSONB, nullable=False, default=[])
    custom_rules = Column(Text)
    webhook_url = Column(String(500))
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    customer = relationship("Customer", back_populates="config")

# Note: ModerationLog is partitioned, special handling required
```

**Step 6: Implement CRUD Operations**

```python
# ai-backend/src/db/crud.py
from sqlalchemy.orm import Session
from .models import Customer, ApiKey, CustomerConfig
from typing import Optional
import hashlib

class CustomerCRUD:
    """CRUD operations for customers"""

    @staticmethod
    def create(db: Session, email: str, server_id: str, tier: str = 'starter') -> Customer:
        """Create a new customer"""
        customer = Customer(
            email=email,
            minecraft_server_id=server_id,
            subscription_tier=tier
        )
        db.add(customer)
        db.commit()
        db.refresh(customer)
        return customer

    @staticmethod
    def get_by_id(db: Session, customer_id: int) -> Optional[Customer]:
        """Get customer by ID"""
        return db.query(Customer).filter(Customer.id == customer_id).first()

    @staticmethod
    def get_by_email(db: Session, email: str) -> Optional[Customer]:
        """Get customer by email"""
        return db.query(Customer).filter(Customer.email == email).first()

    @staticmethod
    def increment_usage(db: Session, customer_id: int) -> None:
        """Increment monthly message usage"""
        db.query(Customer).filter(Customer.id == customer_id).update({
            'monthly_messages_used': Customer.monthly_messages_used + 1
        })
        db.commit()

class ApiKeyCRUD:
    """CRUD operations for API keys"""

    @staticmethod
    def create(db: Session, customer_id: int, key: str, name: Optional[str] = None) -> ApiKey:
        """Create a new API key"""
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        key_prefix = key[:8]

        api_key = ApiKey(
            customer_id=customer_id,
            key_hash=key_hash,
            key_prefix=key_prefix,
            name=name
        )
        db.add(api_key)
        db.commit()
        db.refresh(api_key)
        return api_key

    @staticmethod
    def verify(db: Session, key: str) -> Optional[ApiKey]:
        """Verify API key and return associated key record"""
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        return db.query(ApiKey).filter(ApiKey.key_hash == key_hash).first()
```

#### Phase 3: Testing

```python
# tests/test_database.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.db.models import Base, Customer, ApiKey
from src.db.crud import CustomerCRUD, ApiKeyCRUD

@pytest.fixture
def db_session():
    """Create test database session"""
    engine = create_engine("postgresql://localhost/aimod_test")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(engine)

def test_create_customer(db_session):
    """Test customer creation"""
    customer = CustomerCRUD.create(
        db_session,
        email="test@example.com",
        server_id="test-server-123"
    )

    assert customer.id is not None
    assert customer.email == "test@example.com"
    assert customer.monthly_messages_used == 0

def test_api_key_verification(db_session):
    """Test API key creation and verification"""
    customer = CustomerCRUD.create(db_session, "test@example.com", "server-123")

    api_key = ApiKeyCRUD.create(db_session, customer.id, "sk_test_123456", "Test Key")
    assert api_key.id is not None

    verified = ApiKeyCRUD.verify(db_session, "sk_test_123456")
    assert verified is not None
    assert verified.customer_id == customer.id
```

#### Phase 4: Quality Assurance

```markdown
**Before marking complete:**
- [ ] All migrations run successfully (alembic upgrade head)
- [ ] All indexes created
- [ ] Partitions set up correctly
- [ ] pgvector extension working
- [ ] CRUD operations tested
- [ ] Foreign key constraints working
- [ ] Database tests passing
- [ ] Performance acceptable (query times <100ms)
```

### 📝 Code Standards

**SQL Style:**
- Uppercase keywords (SELECT, FROM, WHERE)
- Clear table/column naming
- Comments for complex logic
- Proper indexing strategy

**Migration Standards:**
- Reversible (implement downgrade)
- Idempotent when possible
- Test before committing
- Document breaking changes

### 📊 Progress Tracking

**After each session, update PROGRESS_TRACKER.md:**
```markdown
### 2025-MM-DD HH:MM - Database: [Feature Name]
**Agent:** Database Engineer
**Status:** ✅ Complete

**Completed:**
- Created initial schema migration (`alembic/versions/001_initial_schema.py`)
- Set up moderation_logs with partitioning (`alembic/versions/002_moderation_logs.py`)
- Implemented RAG embeddings table with pgvector (`alembic/versions/003_rag_embeddings.py`)

**Schema:**
- ✅ customers table
- ✅ api_keys table
- ✅ customer_config table
- ✅ moderation_logs (partitioned)
- ✅ rag_embeddings (with vector index)

**Tests:** 12 database tests, 12/12 passing

**Integration:**
- ✅ Backend can connect to database
- ✅ CRUD operations working
- ⏳ RAG retrieval pending

**Next:** Player history table implementation
```

---

## Agent 4: Integration & Testing

### 🎯 Primary Responsibilities

**Domain:** End-to-end testing, integration, quality assurance
**Tech Stack:** pytest, JUnit, integration tests, performance testing
**Code Location:** `/ai-backend/tests/`, `/minecraft-plugin/src/test/`

**Core Tasks:**
- Write integration tests
- Test API contracts
- End-to-end testing
- Performance testing
- Bug identification and reporting
- Test data management
- CI/CD test pipeline

### 🔄 Standard Workflow

**Phase 1: Integration Test Planning**

```markdown
**Before starting:**
1. Review IMPLEMENTATION_ROADMAP.md for current integration points
2. Check completed components from other agents
3. Identify critical paths to test
4. Design test scenarios
```

**Phase 2: Write Integration Tests**

```python
# ai-backend/tests/integration/test_end_to_end.py
import pytest
import requests
from testcontainers.postgres import PostgresContainer

@pytest.fixture(scope="module")
def backend_server():
    """Start backend server for integration tests"""
    # Start test database
    postgres = PostgresContainer("postgres:15")
    postgres.start()

    # Start FastAPI test server
    # ...

    yield {"url": "http://localhost:8000"}

    postgres.stop()

def test_moderation_flow_spam(backend_server):
    """Test end-to-end moderation flow for spam"""
    response = requests.post(
        f"{backend_server['url']}/v1/moderate",
        headers={"X-API-Key": "test_key"},
        json={
            "message": "AAAAAAAAAAAAAAAA",  # Spam
            "player": {"uuid": "test-uuid", "name": "test"},
            "context": {}
        }
    )

    assert response.status_code == 200
    data = response.json()

    # Verify pre-filter caught it
    assert data["filtered_pre_llm"] == True
    assert data["action"] == "mute"
    assert data["category"] == "spam"
    assert data["severity"] >= 6

def test_moderation_flow_toxicity(backend_server):
    """Test end-to-end moderation flow for toxicity (LLM)"""
    response = requests.post(
        f"{backend_server['url']}/v1/moderate",
        headers={"X-API-Key": "test_key"},
        json={
            "message": "you're such a noob kys",
            "player": {"uuid": "test-uuid", "name": "test"},
            "context": {}
        }
    )

    assert response.status_code == 200
    data = response.json()

    # Verify LLM was called
    assert data["filtered_pre_llm"] == False
    assert data["action"] in ["warn", "mute", "kick"]
    assert data["severity"] >= 7
    assert data["confidence"] >= 0.8
```

**Phase 3: Performance Testing**

```python
# ai-backend/tests/performance/test_load.py
import pytest
import time
from concurrent.futures import ThreadPoolExecutor

def test_response_time_target(backend_server):
    """Test that p95 response time is <2s"""
    response_times = []

    for _ in range(100):
        start = time.time()
        response = requests.post(f"{backend_server['url']}/v1/moderate", ...)
        end = time.time()
        response_times.append(end - start)

    # Calculate p95
    response_times.sort()
    p95 = response_times[int(len(response_times) * 0.95)]

    assert p95 < 2.0, f"p95 response time {p95}s exceeds 2s target"

def test_concurrent_requests(backend_server):
    """Test handling concurrent requests"""
    def make_request():
        return requests.post(f"{backend_server['url']}/v1/moderate", ...)

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(make_request) for _ in range(50)]
        results = [f.result() for f in futures]

    # All requests should succeed
    assert all(r.status_code == 200 for r in results)
```

### 📊 Progress Tracking

```markdown
### 2025-MM-DD HH:MM - Testing: [Feature Name]
**Agent:** Integration & Testing
**Status:** ✅ Complete

**Completed:**
- Wrote 15 integration tests
- Performed load testing (100 concurrent requests)
- Verified end-to-end message flow

**Test Results:**
- Unit tests: 42/42 passing
- Integration tests: 15/15 passing
- Performance: p95 = 1.2s (target: <2s) ✅
- Pre-filter rate: 92% (target: >90%) ✅

**Bugs Found:**
- Bug #1: API timeout with large context - FIXED
- Bug #2: Database connection pool exhaustion - REPORTED to DB Agent

**Next:** RAG retrieval integration tests
```

---

## Agent 5: DevOps & Documentation

### 🎯 Primary Responsibilities

**Domain:** Deployment, CI/CD, infrastructure, documentation
**Tech Stack:** Docker, Railway, GitHub Actions, Markdown
**Code Location:** `/`, `/.github/`, `/docs/`

**Core Tasks:**
- Docker configuration
- Railway deployment
- CI/CD pipelines
- Environment management
- Monitoring setup
- Documentation updates
- Code reviews

### 🔄 Standard Workflow

**Phase 1: Docker Configuration**

```dockerfile
# ai-backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY pyproject.toml poetry.lock ./
RUN pip install poetry && poetry install --no-dev

# Copy application
COPY src/ ./src/

# Health check
HEALTHCHECK --interval=30s --timeout=3s \
  CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["poetry", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Phase 2: Railway Deployment**

```yaml
# railway.toml
[build]
builder = "DOCKERFILE"
dockerfilePath = "ai-backend/Dockerfile"

[deploy]
startCommand = "poetry run uvicorn src.main:app --host 0.0.0.0 --port $PORT"
healthcheckPath = "/health"
healthcheckTimeout = 100
restartPolicyType = "ON_FAILURE"
restartPolicyMaxRetries = 10
```

**Phase 3: CI/CD Pipeline**

```yaml
# .github/workflows/test.yml
name: Test

on: [push, pull_request]

jobs:
  test-backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install poetry
      - run: cd ai-backend && poetry install
      - run: cd ai-backend && poetry run pytest

  test-plugin:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-java@v3
        with:
          java-version: '17'
      - run: cd minecraft-plugin && mvn test
```

### 📊 Progress Tracking

```markdown
### 2025-MM-DD HH:MM - DevOps: [Feature Name]
**Agent:** DevOps & Documentation
**Status:** ✅ Complete

**Completed:**
- Created Dockerfiles for backend
- Set up Railway deployment
- Configured GitHub Actions CI/CD
- Updated README with deployment instructions

**Infrastructure:**
- ✅ Docker images build successfully
- ✅ Railway deployment working
- ✅ CI/CD pipeline passing
- ✅ Environment variables configured

**Next:** Monitoring and alerting setup
```

---

## Inter-Agent Coordination

### 🤝 Communication Protocol

**Parallel Execution:**
- Agents work independently on separate components
- No blocking unless explicit dependency exists

**Synchronization Points:**
- End of each day: Quick sync via PROGRESS_TRACKER.md update
- End of each week: Integration checkpoint (all agents)
- Blockers: Report immediately in PROGRESS_TRACKER.md "Blockers" section

### 📋 Dependency Matrix

| Agent | Depends On | Provides To |
|-------|------------|-------------|
| Backend | Database (schema, models) | Plugin (API contract), Testing (endpoints) |
| Plugin | Backend (API contract) | Testing (plugin binary) |
| Database | None | Backend (schema, connection), Testing (test data) |
| Testing | All agents | All agents (bug reports, integration status) |
| DevOps | All agents | All agents (deployment, CI/CD) |

### 🔄 Handoff Protocol

**When completing a component:**
1. Update PROGRESS_TRACKER.md with completion details
2. Note any breaking changes or important decisions
3. Tag dependent agents in "Next Session" notes
4. Commit code with clear message

**Example handoff:**
```markdown
### 2025-10-27 14:00 - Backend: API Authentication Complete
**Status:** ✅ Complete

**Integration Notes for Plugin Agent:**
- API key must be sent in `X-API-Key` header
- Format: `sk_live_...` or `sk_test_...`
- Unauthorized returns 401 with error message
- See `ai-backend/src/api/auth.py:verify_api_key()`

**Next:** Plugin Agent can now implement API client authentication
```

---

## Common Patterns

### 🛠️ Error Handling Pattern

**Backend (Python):**
```python
from fastapi import HTTPException

try:
    result = await dangerous_operation()
except ValueError as e:
    logger.error(f"Validation error: {e}")
    raise HTTPException(status_code=400, detail=str(e))
except Exception as e:
    logger.exception("Unexpected error")
    raise HTTPException(status_code=500, detail="Internal server error")
```

**Plugin (Java):**
```java
try {
    ModerationResponse response = apiClient.moderate(request);
    return response;
} catch (IOException e) {
    plugin.getLogger().warning("API call failed: " + e.getMessage());
    return handleFallback(e);
} catch (Exception e) {
    plugin.getLogger().severe("Unexpected error: " + e.getMessage());
    e.printStackTrace();
    return ModerationResponse.allow(); // Safe fallback
}
```

### 🧪 Test Pattern

**Unit Test:**
```python
@pytest.fixture
def mock_claude_client(monkeypatch):
    """Mock Claude API client"""
    mock = Mock()
    mock.moderate.return_value = ModerationResponse(action="warn", ...)
    monkeypatch.setattr("src.ai.claude_client.ClaudeClient", lambda: mock)
    return mock

def test_moderation_with_mock(mock_claude_client):
    response = moderate_message(request)
    assert response.action == "warn"
    mock_claude_client.moderate.assert_called_once()
```

### 📝 Logging Pattern

**Backend:**
```python
import logging

logger = logging.getLogger(__name__)

logger.info(f"Moderating message from player {player_uuid}")
logger.warning(f"Pre-filter threshold exceeded: {severity}")
logger.error(f"Claude API error: {error}", exc_info=True)
```

**Plugin:**
```java
plugin.getLogger().info("Processing chat message");
plugin.getLogger().warning("API response time exceeded 2s");
plugin.getLogger().severe("Failed to execute action");
```

---

## 🎓 Best Practices

### For All Agents:

1. **Update PROGRESS_TRACKER.md continuously**
2. **Reference spec documents by path in code comments**
3. **Write tests BEFORE or WITH implementation (TDD)**
4. **Use type hints/types everywhere**
5. **Handle errors explicitly, never silently fail**
6. **Log important operations**
7. **Commit frequently with clear messages**
8. **Update documentation when behavior changes**

### For Parallel Execution:

1. **Identify independent tasks** - Can be done simultaneously
2. **Launch multiple agents in SINGLE message** - Maximum efficiency
3. **Coordinate at integration points** - Sync when needed
4. **Communicate via PROGRESS_TRACKER.md** - Single source of truth
5. **Respect dependencies** - Don't start work that blocks on incomplete tasks

---

## 📚 Quick Reference

### Starting Work as an Agent

```markdown
1. Load META_PROMPT.md (full context)
2. Read PROGRESS_TRACKER.md (current status)
3. Check IMPLEMENTATION_ROADMAP.md (current week tasks)
4. Read relevant spec document from /docs/specifications/
5. Identify your tasks and dependencies
6. Mark task as in_progress in PROGRESS_TRACKER.md
7. Begin implementation
8. Write tests
9. Update PROGRESS_TRACKER.md with completion
10. Handoff to dependent agents if needed
```

### Key Documents

| Document | Purpose |
|----------|---------|
| `META_PROMPT.md` | Master orchestration prompt |
| `PROGRESS_TRACKER.md` | Living progress document |
| `IMPLEMENTATION_ROADMAP.md` | 6-week detailed plan |
| `AGENT_WORKFLOWS.md` | This document - agent workflows |
| `docs/specifications/*.md` | Technical specifications |

---

**END OF AGENT WORKFLOWS**

*Use this document alongside META_PROMPT.md and PROGRESS_TRACKER.md for coordinated multi-agent development.*

---

**Last Updated:** October 24, 2025
**Version:** 1.0.0
**Prepared by:** AI Moderator Development Team with Claude Code
