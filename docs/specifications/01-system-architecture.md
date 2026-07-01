# System Architecture Specification
## AI Game Moderator SAAS Platform

---

**Document Version:** 1.0.0
**Status:** Draft
**Created:** October 24, 2025
**Last Updated:** October 24, 2025
**Author:** AI Moderator Development Team
**Classification:** Internal - Technical Specification

---

## Document Control

### Change Log

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2025-10-24 | Development Team | Initial draft |

### Reviewers

| Name | Role | Review Date | Status |
|------|------|-------------|--------|
| TBD | Technical Architect | TBD | Pending |
| TBD | Security Architect | TBD | Pending |

### Distribution

- Development Team
- Architecture Review Board
- Security Team
- Product Management

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [System Overview](#2-system-overview)
3. [Architectural Principles](#3-architectural-principles)
4. [High-Level Architecture](#4-high-level-architecture)
5. [Component Architecture](#5-component-architecture)
6. [Data Architecture](#6-data-architecture)
7. [Integration Architecture](#7-integration-architecture)
8. [Deployment Architecture](#8-deployment-architecture)
9. [Technology Stack](#9-technology-stack)
10. [Scalability & Performance](#10-scalability--performance)
11. [Security Architecture](#11-security-architecture)
12. [Disaster Recovery](#12-disaster-recovery)
13. [Appendices](#13-appendices)

---

## 1. Executive Summary

### 1.1 Purpose

This document provides a comprehensive architectural specification for the AI Game Moderator SAAS platform. It defines the system architecture, component interactions, technology choices, and deployment strategies necessary to build a scalable, reliable, and secure game moderation platform powered by artificial intelligence.

### 1.2 Scope

The architecture covers:
- **MVP Phase:** Minecraft Java Edition chat moderation
- **Future Phases:** Multi-game support, in-game AI presence, behavior analysis

### 1.3 Target Audience

- Software Architects
- Senior Developers
- DevOps Engineers
- Technical Leadership
- Security Team

### 1.4 Key Architectural Goals

| Goal | Description | Priority |
|------|-------------|----------|
| **Modularity** | Plugin-based architecture supporting multiple games | High |
| **Scalability** | Handle 1000+ concurrent customers, millions of messages/day | High |
| **Reliability** | 99.9% uptime, graceful degradation | High |
| **Performance** | <2 second response time for 90% of requests | High |
| **Cost Efficiency** | Minimize LLM API costs through intelligent pre-filtering | Critical |
| **Security** | Secure authentication, data encryption, privacy compliance | Critical |
| **Maintainability** | Clean code, comprehensive docs, testable components | Medium |

---

## 2. System Overview

### 2.1 System Context

The AI Game Moderator operates as a distributed system with components running in two environments:

1. **Customer Environment:** Lightweight plugin installed on game servers
2. **Cloud Environment:** Centralized AI backend and web services

```mermaid
graph TB
    subgraph "Customer Environment"
        GameServer[Game Server<br/>Minecraft/etc]
        Plugin[AI Moderator Plugin<br/>Lightweight Agent]
        GameServer --> Plugin
    end

    subgraph "Cloud Environment (Our Infrastructure)"
        API[AI Backend Service<br/>FastAPI]
        DB[(PostgreSQL<br/>Database)]
        Dashboard[Web Dashboard]
        Claude[Claude API<br/>Anthropic]

        API --> DB
        API --> Claude
        Dashboard --> API
    end

    subgraph "External Services"
        Stripe[Stripe<br/>Billing]
        Monitoring[Sentry<br/>Monitoring]
    end

    Plugin -->|HTTPS| API
    Dashboard -.->|Used by| Customer[Server Owners]
    API --> Stripe
    API --> Monitoring

    style GameServer fill:#e1f5ff
    style Plugin fill:#fff4e1
    style API fill:#ffe1e1
    style Claude fill:#f0e1ff
    style DB fill:#e1ffe1
```

### 2.2 System Boundaries

**In Scope:**
- Chat message analysis and moderation
- Plugin for Bukkit-based Minecraft servers
- RESTful API backend
- Web dashboard for management
- Usage tracking and billing
- RAG-based knowledge system

**Out of Scope (MVP):**
- In-game AI character presence
- Voice chat moderation
- Cheat/exploit detection
- Games other than Minecraft
- Mobile applications

### 2.3 Key Use Cases

1. **Real-Time Chat Moderation**
   - Player sends chat message
   - Plugin captures message
   - AI analyzes for violations
   - Action executed (warn, mute, kick, etc.)
   - Result logged and displayed in dashboard

2. **Manual Review**
   - AI flags low-confidence decision
   - Server admin reviews in dashboard
   - Admin approves, rejects, or customizes action
   - System learns from feedback

3. **Configuration Management**
   - Server admin logs into dashboard
   - Updates automation level, rules, blocked words
   - Changes synchronized to plugin
   - New behavior takes effect immediately

4. **Usage Monitoring**
   - System tracks message analysis count
   - Dashboard shows usage vs tier limit
   - Alerts when approaching limit
   - Supports tier upgrades

---

## 3. Architectural Principles

### 3.1 Design Principles

| Principle | Description | Rationale |
|-----------|-------------|-----------|
| **Separation of Concerns** | Each component has a single, well-defined responsibility | Improves maintainability and testability |
| **Loose Coupling** | Components interact through well-defined interfaces | Enables independent development and deployment |
| **High Cohesion** | Related functionality grouped together | Reduces complexity and improves understanding |
| **Fail-Safe Defaults** | System defaults to safe behavior on errors | Prevents accidental bans or disruption |
| **Defense in Depth** | Multiple layers of security and validation | Protects against various attack vectors |
| **Idempotency** | Operations can be safely retried | Improves reliability in distributed system |
| **Statelessness** | API is stateless, state stored in database | Enables horizontal scaling |
| **Observability** | Comprehensive logging, metrics, tracing | Facilitates debugging and monitoring |

### 3.2 Technology Principles

1. **Prefer Managed Services:** Use cloud-managed databases and services where possible
2. **Open Standards:** Use standard protocols (HTTP, JSON, WebSocket) for interoperability
3. **Automation:** Automate builds, tests, deployments, and infrastructure
4. **Documentation as Code:** Keep documentation close to code, versioned together
5. **Security by Default:** Secure configurations and encrypted communications by default

### 3.3 Data Principles

1. **Data Minimization:** Collect only necessary data for moderation
2. **Data Retention:** Define and enforce retention policies
3. **Privacy First:** No PII collection beyond necessary player identifiers
4. **Data Sovereignty:** Customer data isolated, deletable on request

---

## 4. High-Level Architecture

### 4.1 System Architecture Diagram

```mermaid
C4Context
    title System Context Diagram - AI Game Moderator

    Person(serverOwner, "Server Owner", "Manages moderation settings")
    Person(player, "Game Player", "Plays on moderated server")

    System(aiMod, "AI Moderator Platform", "Provides AI-powered game moderation")

    System_Ext(gameServer, "Game Server", "Minecraft/other game server")
    System_Ext(claude, "Claude API", "AI moderation decisions")
    System_Ext(stripe, "Stripe", "Payment processing")

    Rel(player, gameServer, "Plays game, sends chat")
    Rel(gameServer, aiMod, "Sends chat for analysis", "HTTPS/JSON")
    Rel(aiMod, claude, "Requests AI analysis", "HTTPS")
    Rel(serverOwner, aiMod, "Configures moderation", "HTTPS")
    Rel(aiMod, stripe, "Processes billing", "HTTPS")
```

### 4.2 Component Overview

```mermaid
graph TB
    subgraph "Presentation Layer"
        WebUI[Web Dashboard<br/>React/HTML]
        Plugin[Game Server Plugin<br/>Java]
    end

    subgraph "Application Layer"
        API[API Gateway<br/>FastAPI]
        Auth[Authentication Service]
        ModEngine[Moderation Engine]
        PolicyEngine[Policy Engine]
        UsageTracker[Usage Tracking]
    end

    subgraph "AI Layer"
        PreFilter[Pre-Filter Engine]
        ClaudeClient[Claude API Client]
        RAG[RAG Knowledge Base]
        PromptEngine[Prompt Engineering]
    end

    subgraph "Data Layer"
        PostgreSQL[(PostgreSQL)]
        Redis[(Redis Cache)]
        VectorDB[(pgvector)]
    end

    subgraph "External"
        ClaudeAPI[Claude API]
        StripeAPI[Stripe API]
    end

    WebUI --> API
    Plugin --> API
    API --> Auth
    API --> ModEngine
    API --> UsageTracker

    ModEngine --> PreFilter
    ModEngine --> ClaudeClient
    ModEngine --> PolicyEngine

    ClaudeClient --> ClaudeAPI
    ClaudeClient --> PromptEngine
    ClaudeClient --> RAG

    RAG --> VectorDB
    PolicyEngine --> PostgreSQL
    UsageTracker --> PostgreSQL
    API --> Redis

    style WebUI fill:#e1f5ff
    style Plugin fill:#fff4e1
    style API fill:#ffe1e1
    style ClaudeAPI fill:#f0e1ff
```

### 4.3 Logical Architecture

The system follows a layered architecture:

1. **Presentation Layer**
   - Web Dashboard (customer-facing UI)
   - Game Server Plugin (lightweight client)

2. **Application Layer**
   - API Gateway (request routing, authentication)
   - Business Logic (moderation decisions, policy enforcement)
   - Integration Services (game-specific adapters)

3. **AI Layer**
   - Pre-filtering (rule-based detection)
   - LLM Integration (Claude API)
   - RAG System (knowledge retrieval)

4. **Data Layer**
   - Relational Database (structured data)
   - Vector Database (embeddings for RAG)
   - Cache (performance optimization)

5. **External Services Layer**
   - AI Provider (Anthropic Claude)
   - Payment Provider (Stripe)
   - Monitoring (Sentry)

---

## 5. Component Architecture

### 5.1 Game Server Plugin

**Responsibility:** Capture game events, communicate with backend, execute moderation actions

#### 5.1.1 Plugin Architecture

```mermaid
classDiagram
    class AiModeratorPlugin {
        +onEnable()
        +onDisable()
        -configManager: ConfigManager
        -apiClient: ApiClient
        -chatListener: ChatListener
    }

    class ChatListener {
        +onChat(ChatEvent)
        -preFilter: PreFilter
        -contextBuilder: ContextBuilder
        +executeAction(ModerationResponse)
    }

    class ApiClient {
        +moderate(ModerationRequest): ModerationResponse
        +validateApiKey(): boolean
        +getUsageStats(): UsageStats
        -httpClient: OkHttpClient
    }

    class PreFilter {
        +check(String message): FilterResult
        -spamPatterns: List~Pattern~
        -blockedWords: List~String~
    }

    class ConfigManager {
        +load()
        +reload()
        +getApiKey(): String
        +getAutomationLevel(): String
    }

    class ActionExecutor {
        +warn(Player)
        +mute(Player, Duration)
        +kick(Player, String reason)
        +ban(Player, Duration, String reason)
    }

    AiModeratorPlugin --> ChatListener
    AiModeratorPlugin --> ApiClient
    AiModeratorPlugin --> ConfigManager
    ChatListener --> PreFilter
    ChatListener --> ApiClient
    ChatListener --> ActionExecutor
```

#### 5.1.2 Plugin Components

| Component | Technology | Responsibility |
|-----------|-----------|----------------|
| **Main Plugin Class** | Java, Spigot API | Plugin lifecycle, initialization |
| **Chat Listener** | Bukkit Events | Capture chat messages, trigger analysis |
| **API Client** | OkHttp | HTTP communication with backend |
| **Pre-Filter** | Java Regex | Local rule-based filtering |
| **Config Manager** | YAML | Load and manage configuration |
| **Action Executor** | Spigot Commands | Execute moderation actions in-game |
| **Context Builder** | Custom | Gather player context (history, stats) |

#### 5.1.3 Plugin Data Flow

```mermaid
sequenceDiagram
    participant Player
    participant MinecraftServer
    participant Plugin
    participant PreFilter
    participant APIClient
    participant Backend
    participant ActionExecutor

    Player->>MinecraftServer: Types chat message
    MinecraftServer->>Plugin: AsyncPlayerChatEvent
    Plugin->>PreFilter: Check(message)

    alt Clear Violation (local)
        PreFilter-->>Plugin: Block(action)
        Plugin->>ActionExecutor: Execute(action)
        ActionExecutor->>MinecraftServer: /mute player
    else Needs AI Analysis
        PreFilter-->>Plugin: SendToAI()
        Plugin->>APIClient: moderate(request)
        APIClient->>Backend: POST /v1/moderate
        Backend-->>APIClient: ModerationResponse
        APIClient-->>Plugin: Response(action, reasoning)
        Plugin->>ActionExecutor: Execute(action)
        ActionExecutor->>MinecraftServer: /warn player
    end

    ActionExecutor->>Player: Action notification
```

---

### 5.2 Backend Service

**Responsibility:** AI-powered moderation decisions, data persistence, API exposure

#### 5.2.1 Backend Architecture

```mermaid
graph TB
    subgraph "API Layer"
        Gateway[API Gateway<br/>Rate Limiting, Auth]
        Routes[Route Handlers<br/>FastAPI]
    end

    subgraph "Service Layer"
        ModService[Moderation Service]
        CustomerService[Customer Service]
        UsageService[Usage Service]
        ConfigService[Config Service]
    end

    subgraph "AI Engine"
        PreFilter[Pre-Filter Engine]
        DecisionEngine[Decision Engine]
        ClaudeClient[Claude API Client]
        PromptBuilder[Prompt Builder]
        RAGRetriever[RAG Retriever]
    end

    subgraph "Policy Layer"
        PolicyEngine[Policy Engine]
        AutomationHandler[Automation Handler]
        EscalationRules[Escalation Rules]
    end

    subgraph "Data Access"
        CRUD[CRUD Operations]
        Caching[Cache Manager]
    end

    Gateway --> Routes
    Routes --> ModService
    Routes --> CustomerService
    Routes --> UsageService
    Routes --> ConfigService

    ModService --> PreFilter
    ModService --> DecisionEngine
    ModService --> PolicyEngine

    DecisionEngine --> ClaudeClient
    DecisionEngine --> PromptBuilder
    DecisionEngine --> RAGRetriever

    PolicyEngine --> AutomationHandler
    PolicyEngine --> EscalationRules

    ModService --> CRUD
    CustomerService --> CRUD
    UsageService --> CRUD

    CRUD --> Caching
```

#### 5.2.2 Backend Components

| Component | Technology | Responsibility |
|-----------|-----------|----------------|
| **API Gateway** | FastAPI, Starlette | Request routing, auth, rate limiting |
| **Moderation Service** | Python | Core moderation logic orchestration |
| **Decision Engine** | Python, Anthropic SDK | AI-powered decision making |
| **Pre-Filter Engine** | Python, Regex | Rule-based filtering (90-95% of messages) |
| **Policy Engine** | Python | Automation level enforcement, safety checks |
| **RAG Retriever** | pgvector, embeddings | Knowledge base retrieval for context |
| **Usage Service** | Python, SQLAlchemy | Track and enforce usage limits |
| **Customer Service** | Python, SQLAlchemy | Customer account management |
| **CRUD Layer** | SQLAlchemy | Database operations |
| **Cache Manager** | Redis | Performance optimization |

#### 5.2.3 Moderation Decision Flow

```mermaid
flowchart TD
    Start([Receive Moderation Request]) --> Auth{Valid API Key?}
    Auth -->|No| Reject[Return 401 Unauthorized]
    Auth -->|Yes| RateLimit{Within Rate Limit?}

    RateLimit -->|No| Throttle[Return 429 Too Many Requests]
    RateLimit -->|Yes| QuotaCheck{Within Usage Quota?}

    QuotaCheck -->|No| QuotaExceeded[Return 403 Quota Exceeded]
    QuotaCheck -->|Yes| PreFilter[Pre-Filter Check]

    PreFilter --> FilterDecision{Clear Violation?}
    FilterDecision -->|Yes| SkipAI[Skip LLM<br/>Use Rule-Based Action]
    FilterDecision -->|No| BuildContext[Build AI Context]

    BuildContext --> RetrieveRAG[Retrieve RAG Knowledge]
    RetrieveRAG --> BuildPrompt[Build Claude Prompt]
    BuildPrompt --> CallClaude[Call Claude API]
    CallClaude --> ParseResponse[Parse AI Response]

    SkipAI --> ApplyPolicy[Apply Policy Engine]
    ParseResponse --> ApplyPolicy

    ApplyPolicy --> CheckAutomation{Automation Level Check}
    CheckAutomation --> CheckConfidence{Confidence > Threshold?}

    CheckConfidence -->|No| QueueReview[Queue for Manual Review]
    CheckConfidence -->|Yes| FinalAction[Determine Final Action]

    QueueReview --> FinalAction
    FinalAction --> LogEvent[Log to Database]
    LogEvent --> TrackUsage[Track Usage Metrics]
    TrackUsage --> Response[Return Moderation Response]
    Response --> End([End])

    style PreFilter fill:#ffe1e1
    style CallClaude fill:#f0e1ff
    style ApplyPolicy fill:#fff4e1
    style LogEvent fill:#e1ffe1
```

---

### 5.3 Web Dashboard

**Responsibility:** Customer portal for configuration, logs, analytics

#### 5.3.1 Dashboard Architecture (MVP)

```mermaid
graph LR
    subgraph "Frontend (Simple HTML/JS)"
        Login[Login Page]
        Dashboard[Dashboard Page]
        Logs[Logs Viewer]
        Config[Configuration Editor]
        Review[Manual Review Queue]
    end

    subgraph "Backend API"
        API[API Endpoints]
    end

    Login -->|API Key Auth| API
    Dashboard -->|GET /usage| API
    Dashboard -->|GET /stats| API
    Logs -->|GET /logs| API
    Config -->|GET/PUT /config| API
    Review -->|GET/POST /review| API

    style Login fill:#e1f5ff
    style API fill:#ffe1e1
```

#### 5.3.2 Dashboard Pages

| Page | Functionality | Data Required |
|------|--------------|---------------|
| **Login** | API key authentication | API key validation |
| **Dashboard** | Usage stats, recent actions, quick stats | Usage metrics, recent logs |
| **Logs** | Searchable moderation log, filtering | Moderation logs, pagination |
| **Configuration** | Edit automation level, rules, settings | Customer config |
| **Manual Review** | Review low-confidence decisions | Pending review queue |

---

## 6. Data Architecture

### 6.1 Data Model

```mermaid
erDiagram
    CUSTOMERS ||--o{ API_KEYS : has
    CUSTOMERS ||--|| CUSTOMER_CONFIG : has
    CUSTOMERS ||--o{ USAGE_TRACKING : tracks
    CUSTOMERS ||--o{ MODERATION_LOGS : generates
    CUSTOMERS ||--o{ PLAYER_HISTORY : monitors
    CUSTOMERS ||--o{ ADMIN_USERS : manages

    CUSTOMERS {
        int id PK
        string email UK
        string tier
        int tier_limit_messages
        timestamp created_at
        string stripe_customer_id
        string status
    }

    API_KEYS {
        int id PK
        int customer_id FK
        string key_hash UK
        string key_prefix
        timestamp created_at
        timestamp last_used_at
        boolean active
    }

    CUSTOMER_CONFIG {
        int customer_id PK,FK
        string automation_level
        text server_rules
        jsonb custom_blocked_words
        jsonb notification_settings
        timestamp updated_at
    }

    USAGE_TRACKING {
        int id PK
        int customer_id FK
        string period
        int messages_analyzed
        int messages_filtered_pre_llm
        int llm_calls
        decimal total_cost_usd
    }

    MODERATION_LOGS {
        bigint id PK
        int customer_id FK
        string player_uuid
        string player_name
        text message
        timestamp timestamp
        string ai_category
        int ai_severity
        decimal ai_confidence
        text ai_reasoning
        string recommended_action
        string final_action
        boolean filtered_pre_llm
        decimal llm_cost_usd
        jsonb player_context
        boolean manual_review_required
    }

    PLAYER_HISTORY {
        int id PK
        int customer_id FK
        string player_uuid
        string player_name
        int total_messages
        int total_violations
        int warnings_count
        int mutes_count
        timestamp first_seen
        timestamp last_seen
    }
```

### 6.2 Data Flow

```mermaid
flowchart LR
    GameServer[Game Server] -->|Chat Event| Plugin[Plugin]
    Plugin -->|Moderation Request| API[Backend API]

    API -->|Read Config| ConfigDB[(customer_config)]
    API -->|Check Usage| UsageDB[(usage_tracking)]
    API -->|Retrieve Context| PlayerDB[(player_history)]

    API -->|AI Analysis| Claude[Claude API]
    Claude -->|Decision| API

    API -->|Log Event| LogsDB[(moderation_logs)]
    API -->|Update Usage| UsageDB
    API -->|Update History| PlayerDB

    API -->|Response| Plugin
    Plugin -->|Execute Action| GameServer

    Dashboard[Dashboard] -->|Query| API
    API -->|Logs/Stats| Dashboard
```

### 6.3 Data Retention

| Data Type | Retention Period | Rationale |
|-----------|-----------------|-----------|
| **Moderation Logs** | 90 days (configurable: 30-365) | Balance privacy and audit needs |
| **Usage Metrics** | 24 months | Billing and analytics |
| **Player History** | While customer active | Contextual moderation |
| **Customer Accounts** | Until deletion requested | Business operations |
| **API Keys** | Until revoked | Access control |

---

## 7. Integration Architecture

### 7.1 Integration Patterns

#### 7.1.1 Plugin-to-Backend Integration

**Pattern:** Synchronous Request-Response over HTTPS

```mermaid
sequenceDiagram
    participant Plugin
    participant Gateway
    participant Backend
    participant Database

    Plugin->>Gateway: POST /v1/moderate<br/>(API Key in header)
    Gateway->>Gateway: Validate API Key
    Gateway->>Gateway: Check Rate Limit
    Gateway->>Backend: Forward Request
    Backend->>Database: Read Customer Config
    Backend->>Backend: Process Moderation
    Backend->>Database: Write Log
    Backend-->>Gateway: Response
    Gateway-->>Plugin: JSON Response
```

**Characteristics:**
- Synchronous (plugin waits for response)
- Timeout: 5 seconds
- Retry: 3 attempts with exponential backoff
- Fallback: Local pre-filter action on failure

#### 7.1.2 Backend-to-Claude Integration

**Pattern:** Synchronous API Call with Circuit Breaker

```mermaid
graph LR
    Backend[Backend Service] -->|Request| CB{Circuit<br/>Breaker}
    CB -->|Closed| Claude[Claude API]
    Claude -->|Response| Backend
    CB -->|Open| Fallback[Fallback Logic]
    Fallback -->|Degraded Response| Backend
```

**Characteristics:**
- Circuit breaker pattern (fails fast if Claude is down)
- Timeout: 10 seconds
- Fallback: Conservative default action (e.g., queue for review)

#### 7.1.3 Dashboard-to-Backend Integration

**Pattern:** RESTful API with JWT Authentication (Future)

For MVP: Simple API key authentication

### 7.2 API Contracts

All API contracts defined using OpenAPI 3.0 specification.

**Key Endpoints:**
- `POST /v1/moderate` - Moderation request
- `GET /v1/usage` - Usage statistics
- `GET /v1/logs` - Moderation logs
- `GET /v1/config` - Customer configuration
- `PUT /v1/config` - Update configuration
- `GET /v1/review/pending` - Manual review queue
- `POST /v1/review/{id}/approve` - Approve review

### 7.3 External Integrations

| Service | Purpose | Protocol | Criticality |
|---------|---------|----------|-------------|
| **Claude API** | AI moderation decisions | HTTPS/REST | Critical |
| **Stripe** | Payment processing | HTTPS/REST | Critical |
| **Sentry** | Error monitoring | HTTPS | Important |
| **Email Service** | Notifications (future) | SMTP/API | Optional |

---

## 8. Deployment Architecture

### 8.1 MVP Deployment (Railway.app)

```mermaid
graph TB
    subgraph "Customer Environment"
        MC[Minecraft Server]
        Plugin[AI Mod Plugin JAR]
        MC --> Plugin
    end

    subgraph "Railway.app Platform"
        LB[Load Balancer]

        subgraph "Backend Service"
            API1[FastAPI Instance]
            API2[FastAPI Instance]
        end

        subgraph "Database"
            PG[(PostgreSQL 15)]
        end

        subgraph "Cache"
            Redis[(Redis)]
        end

        LB --> API1
        LB --> API2
        API1 --> PG
        API2 --> PG
        API1 --> Redis
        API2 --> Redis
    end

    subgraph "External Services"
        Claude[Claude API]
        Stripe[Stripe API]
        Sentry[Sentry]
    end

    Plugin -->|HTTPS| LB
    API1 --> Claude
    API2 --> Claude
    API1 --> Stripe
    API1 --> Sentry

    style MC fill:#e1f5ff
    style Plugin fill:#fff4e1
    style API1 fill:#ffe1e1
    style API2 fill:#ffe1e1
    style PG fill:#e1ffe1
```

### 8.2 Infrastructure Components

| Component | Technology | Specification | Purpose |
|-----------|-----------|---------------|---------|
| **Web Server** | Uvicorn (ASGI) | 2 instances, auto-scale | Serve FastAPI application |
| **Database** | PostgreSQL 15 | 1 GB RAM, 10 GB storage | Primary data store |
| **Cache** | Redis 7 | 512 MB | API response caching |
| **Load Balancer** | Railway built-in | Auto-configured | Traffic distribution |
| **CDN** | Railway edge network | Global | Static asset delivery |

### 8.3 Scaling Strategy

#### 8.3.1 Vertical Scaling

**When:** Up to 100 customers
**Approach:** Increase instance size (RAM, CPU)

| Customer Count | Backend Instances | Database Size | Estimated Cost |
|----------------|-------------------|---------------|----------------|
| 0-25 | 1 × small | 1 GB RAM | $15/mo |
| 25-100 | 2 × small | 2 GB RAM | $40/mo |
| 100-500 | 3 × medium | 4 GB RAM | $120/mo |

#### 8.3.2 Horizontal Scaling

**When:** Beyond 100 customers
**Approach:** Add more backend instances behind load balancer

```mermaid
graph TB
    LB[Load Balancer]

    subgraph "Backend Pool"
        API1[Instance 1]
        API2[Instance 2]
        API3[Instance 3]
        APIN[Instance N]
    end

    LB --> API1
    LB --> API2
    LB --> API3
    LB --> APIN

    API1 --> DB[(Database<br/>Read Replicas)]
    API2 --> DB
    API3 --> DB
    APIN --> DB
```

**Scaling Triggers:**
- CPU usage > 70% for 5 minutes
- Request latency p95 > 2 seconds
- Request queue depth > 100

### 8.4 Deployment Pipeline

```mermaid
flowchart LR
    Dev[Developer] -->|Push| Git[GitHub]
    Git -->|Webhook| CI[CI/CD Pipeline]

    CI --> Test[Run Tests]
    Test -->|Pass| Build[Build Docker Image]
    Build --> Tag[Tag Version]
    Tag --> Deploy{Deploy to?}

    Deploy -->|Auto| Staging[Staging Environment]
    Deploy -->|Manual| Prod[Production]

    Staging --> Validate[Validation Tests]
    Validate -->|Pass| Manual[Manual Approval]
    Manual --> Prod

    Prod --> Monitor[Monitor Metrics]
    Monitor --> Rollback{Issues?}
    Rollback -->|Yes| Previous[Rollback to Previous Version]
    Rollback -->|No| Success[Deployment Complete]
```

**Pipeline Stages:**
1. **Source:** Code committed to GitHub
2. **Build:** Docker image built
3. **Test:** Unit tests, integration tests
4. **Staging:** Deploy to staging environment
5. **Validation:** Smoke tests, health checks
6. **Production:** Deploy to production with blue-green strategy
7. **Monitor:** Watch metrics for 30 minutes

### 8.5 Environment Strategy

| Environment | Purpose | Data | URL |
|-------------|---------|------|-----|
| **Development** | Local development | Mock data | localhost:8000 |
| **Staging** | Pre-production testing | Anonymized production data | staging-api.aimodbot.com |
| **Production** | Live customer use | Real customer data | api.aimodbot.com |

---

## 9. Technology Stack

### 9.1 Technology Selection Matrix

| Layer | Component | Technology | Version | Justification |
|-------|-----------|-----------|---------|---------------|
| **Plugin** | Language | Java | 17 | Required by Minecraft Spigot 1.20.x |
| **Plugin** | Framework | Spigot API | 1.20.x | Most compatible Bukkit-based API |
| **Plugin** | HTTP Client | OkHttp | 4.x | Reliable, async support |
| **Plugin** | JSON | Gson | 2.10.x | Lightweight, simple |
| **Backend** | Language | Python | 3.11+ | Best AI/ML ecosystem |
| **Backend** | Framework | FastAPI | 0.110+ | Modern, async, auto-docs |
| **Backend** | Web Server | Uvicorn | Latest | ASGI server for FastAPI |
| **Backend** | ORM | SQLAlchemy | 2.0+ | Best Python ORM, async |
| **Backend** | Validation | Pydantic | 2.x | Type safety, validation |
| **Database** | RDBMS | PostgreSQL | 15+ | Reliable, feature-rich |
| **Database** | Vector Extension | pgvector | Latest | RAG embeddings storage |
| **Cache** | In-memory | Redis | 7.x | Performance, session storage |
| **AI** | LLM Provider | Anthropic Claude | 3.5 Haiku | Cost-effective, excellent reasoning |
| **AI** | SDK | Anthropic Python | Latest | Official SDK |
| **Payments** | Provider | Stripe | Latest | Industry standard |
| **Monitoring** | Error Tracking | Sentry | Latest | Best error tracking |
| **Frontend (MVP)** | Language | HTML/CSS/JS | - | Simple, no build needed |
| **Frontend (MVP)** | CSS | Tailwind CDN | 3.x | Fast styling |
| **Deployment** | Platform | Railway.app | - | Simple, affordable |
| **Deployment** | Containerization | Docker | Latest | Consistent environments |
| **Version Control** | System | Git | Latest | Industry standard |
| **CI/CD** | Platform | GitHub Actions | - | Integrated with GitHub |

### 9.2 Technology Dependencies

```mermaid
graph TB
    subgraph "Plugin Stack"
        Java17[Java 17 JDK]
        SpigotAPI[Spigot API 1.20.x]
        OkHttp[OkHttp 4.x]
        Gson[Gson 2.10]

        Java17 --> SpigotAPI
        SpigotAPI --> OkHttp
        OkHttp --> Gson
    end

    subgraph "Backend Stack"
        Python311[Python 3.11+]
        FastAPI[FastAPI 0.110+]
        SQLAlchemy[SQLAlchemy 2.0+]
        Pydantic[Pydantic 2.x]
        AnthropicSDK[Anthropic SDK]

        Python311 --> FastAPI
        FastAPI --> Pydantic
        FastAPI --> SQLAlchemy
        Python311 --> AnthropicSDK
    end

    subgraph "Infrastructure"
        PostgreSQL[PostgreSQL 15+]
        pgvector[pgvector extension]
        Redis[Redis 7.x]
        Docker[Docker]

        PostgreSQL --> pgvector
    end

    style Java17 fill:#e1f5ff
    style Python311 fill:#ffe1e1
    style PostgreSQL fill:#e1ffe1
```

### 9.3 Technology Trade-Offs

| Decision | Alternative Considered | Chosen | Rationale |
|----------|----------------------|--------|-----------|
| **Backend Language** | Node.js | Python | Superior AI/ML libraries, simpler async |
| **Backend Framework** | Django | FastAPI | Better performance, modern async, auto-docs |
| **Database** | MongoDB | PostgreSQL | ACID compliance, complex queries, pgvector |
| **LLM Provider** | OpenAI GPT-4 | Claude 3.5 | Better reasoning, safety, cost-effectiveness |
| **Hosting (MVP)** | AWS | Railway.app | Simpler, faster setup, lower initial cost |
| **Plugin Distribution** | Maven Central | Direct download | Simpler for MVP, can publish later |

---

## 10. Scalability & Performance

### 10.1 Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| **API Response Time (p50)** | < 1 second | 50th percentile |
| **API Response Time (p95)** | < 2 seconds | 95th percentile |
| **API Response Time (p99)** | < 5 seconds | 99th percentile |
| **System Availability** | 99.9% | Monthly uptime |
| **Database Query Time** | < 100ms | Average |
| **Pre-Filter Rate** | > 90% | Messages filtered locally |
| **Concurrent Customers** | 1000+ | Simultaneous active |
| **Messages per Day** | 10M+ | Peak capacity |

### 10.2 Scalability Dimensions

#### 10.2.1 Customer Scalability

**Challenge:** Support growing number of customers

**Solutions:**
- Stateless API (horizontal scaling)
- Connection pooling
- Multi-tenancy at application layer
- Database sharding (future, >10k customers)

#### 10.2.2 Data Scalability

**Challenge:** Growing moderation logs

**Solutions:**
- Partitioning: Partition `moderation_logs` by `customer_id` and `timestamp`
- Archival: Move old logs (>90 days) to cold storage
- Indexing: Carefully indexed queries
- Read replicas: For analytics queries

#### 10.2.3 Request Scalability

**Challenge:** High volume of moderation requests

**Solutions:**
- Pre-filtering (90-95% messages never hit Claude API)
- Caching: Cache identical/similar messages
- Batching: Batch similar requests (future optimization)
- Auto-scaling: Automatic instance scaling based on load

### 10.3 Performance Optimization Strategies

#### 10.3.1 Backend Optimizations

1. **Caching Strategy**
   ```python
   # Cache identical messages for 5 minutes
   cache_key = f"moderation:{sha256(message)}"
   if cached := redis.get(cache_key):
       return cached

   # Perform moderation
   result = moderate(message)
   redis.setex(cache_key, 300, result)
   return result
   ```

2. **Database Query Optimization**
   - Use indexes on high-cardinality columns
   - Avoid N+1 queries (use joins, eager loading)
   - Use database views for complex analytics

3. **Async Processing**
   - Non-critical tasks (usage tracking) run asynchronously
   - Background workers for heavy computations

#### 10.3.2 Plugin Optimizations

1. **Local Caching**
   - Cache player contexts locally
   - Cache recent AI responses

2. **Async API Calls**
   - Don't block main server thread
   - Use Minecraft async events

3. **Connection Pooling**
   - Reuse HTTP connections to backend

### 10.4 Load Testing

**Load Test Scenarios:**

| Scenario | Description | Load |
|----------|-------------|------|
| **Normal Load** | Typical usage | 100 req/sec |
| **Peak Load** | Busy hours | 500 req/sec |
| **Stress Test** | System limits | 2000 req/sec |
| **Spike Test** | Sudden traffic | 0 → 1000 req/sec in 1 min |

**Acceptance Criteria:**
- All scenarios: p95 < 2 seconds
- No errors under normal load
- < 1% errors under peak load
- Graceful degradation under stress

---

## 11. Security Architecture

### 11.1 Security Layers

```mermaid
graph TB
    subgraph "Network Security"
        HTTPS[HTTPS/TLS 1.3]
        Firewall[Firewall Rules]
        DDoS[DDoS Protection]
    end

    subgraph "Application Security"
        Auth[API Key Authentication]
        RateLimit[Rate Limiting]
        InputVal[Input Validation]
        CSRF[CSRF Protection]
    end

    subgraph "Data Security"
        Encryption[Encryption at Rest]
        Transit[Encryption in Transit]
        Hashing[Password Hashing]
        Isolation[Data Isolation]
    end

    subgraph "Infrastructure Security"
        IAM[IAM Policies]
        Secrets[Secrets Management]
        Audit[Audit Logging]
        Scanning[Vulnerability Scanning]
    end

    Internet[Internet] --> HTTPS
    HTTPS --> Firewall
    Firewall --> DDoS
    DDoS --> Auth
    Auth --> RateLimit
    RateLimit --> InputVal

    InputVal --> Encryption
    Encryption --> IAM
```

### 11.2 Authentication & Authorization

#### 11.2.1 API Key Authentication

**Format:** `sk_live_` + 48 random alphanumeric characters

**Storage:**
- API key hashed with bcrypt (cost factor 12)
- Only hash stored in database
- Plain key shown once at creation

**Transmission:**
- Always via HTTPS
- In `Authorization: Bearer {key}` header

**Rotation:**
- Customer can generate new keys
- Old keys can be revoked
- Support for multiple keys per customer

#### 11.2.2 Authorization Model

**Role-Based Access Control (Future):**

| Role | Permissions |
|------|-------------|
| **Owner** | Full access, billing, delete account |
| **Admin** | Configuration, manual reviews, logs |
| **Viewer** | Read-only access to logs and stats |

### 11.3 Data Security

#### 11.3.1 Encryption

**In Transit:**
- TLS 1.3 for all connections
- Certificate from Let's Encrypt
- HSTS headers enforced

**At Rest:**
- PostgreSQL encryption enabled
- API keys hashed (bcrypt)
- No sensitive PII stored

#### 11.3.2 Data Privacy

**Minimal Collection:**
- Player UUIDs (pseudonymous)
- Player names (can change)
- Chat messages (for moderation only)
- No IP addresses, emails (unless customer provides)

**Data Isolation:**
- Customer data separated by `customer_id`
- Row-level security (future)
- No cross-customer data access

### 11.4 Threat Model

| Threat | Impact | Mitigation |
|--------|--------|------------|
| **API Key Theft** | High | HTTPS only, short-lived tokens (future), key rotation |
| **DDoS Attack** | Medium | Rate limiting, CloudFlare (future), auto-scaling |
| **SQL Injection** | High | ORM usage, parameterized queries, input validation |
| **XSS** | Medium | Output escaping, CSP headers |
| **CSRF** | Low | SameSite cookies, CSRF tokens |
| **Data Breach** | High | Encryption, minimal data collection, access controls |
| **Insider Threat** | Medium | Audit logging, principle of least privilege, code review |

### 11.5 Security Best Practices

1. **Principle of Least Privilege:** Grant minimum necessary permissions
2. **Defense in Depth:** Multiple security layers
3. **Fail Securely:** Default to safe behavior on errors
4. **Keep Secrets Secret:** Never log API keys, use environment variables
5. **Regular Updates:** Keep dependencies updated
6. **Security Testing:** Automated security scans, penetration testing (future)

---

## 12. Disaster Recovery

### 12.1 Backup Strategy

| Data | Frequency | Retention | Location |
|------|-----------|-----------|----------|
| **Database** | Daily (automated) | 30 days | Railway backups |
| **Configuration** | On change | Version controlled | GitHub |
| **Logs** | Continuous | 90 days | Database + Sentry |
| **Code** | On commit | Indefinite | GitHub |

### 12.2 Recovery Objectives

**RTO (Recovery Time Objective):** 4 hours
**RPO (Recovery Point Objective):** 24 hours (daily backups)

### 12.3 Failure Scenarios

| Scenario | Impact | Recovery Strategy | Time |
|----------|--------|-------------------|------|
| **Backend Service Down** | High | Auto-restart, fallback to secondary instance | 5 min |
| **Database Corruption** | Critical | Restore from latest backup | 2 hours |
| **Claude API Outage** | High | Queue for review, use pre-filter fallback | Immediate |
| **Data Center Outage** | Critical | Migrate to different region (Railway handles) | 1 hour |
| **Accidental Data Deletion** | Medium | Restore from backup | 2 hours |

### 12.4 Disaster Recovery Plan

1. **Detection:** Monitoring alerts (Sentry, Railway)
2. **Assessment:** Determine severity and impact
3. **Communication:** Notify customers via status page
4. **Recovery:** Execute recovery procedure
5. **Verification:** Validate system integrity
6. **Post-Mortem:** Document incident, improve processes

---

## 13. Appendices

### 13.1 Glossary

| Term | Definition |
|------|------------|
| **MVP** | Minimum Viable Product - initial version with core features |
| **RAG** | Retrieval-Augmented Generation - AI technique using knowledge base |
| **LLM** | Large Language Model - AI model like Claude, GPT |
| **Pre-Filter** | Rule-based filtering before AI analysis |
| **Automation Level** | Configuration determining which actions AI can take automatically |
| **SAAS** | Software as a Service - subscription-based software delivery |
| **Spigot** | Minecraft server software based on Bukkit API |

### 13.2 References

1. **FastAPI Documentation:** https://fastapi.tiangolo.com/
2. **Spigot API JavaDocs:** https://hub.spigotmc.org/javadocs/spigot/
3. **Anthropic Claude API:** https://docs.anthropic.com/
4. **PostgreSQL Documentation:** https://www.postgresql.org/docs/
5. **Railway Documentation:** https://docs.railway.app/

### 13.3 Revision History

| Version | Date | Changes | Author |
|---------|------|---------|--------|
| 1.0.0 | 2025-10-24 | Initial comprehensive specification | Development Team |

---

**END OF DOCUMENT**

---

*This document is subject to change as the project evolves. All changes must be reviewed and approved by the technical architecture team.*
