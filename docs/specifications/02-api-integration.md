# API & Integration Specification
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
| 1.0.0 | 2025-10-24 | Development Team | Initial comprehensive API specification |

### Reviewers

| Name | Role | Review Date | Status |
|------|------|-------------|--------|
| TBD | API Architect | TBD | Pending |
| TBD | Security Reviewer | TBD | Pending |

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [API Overview](#2-api-overview)
3. [Authentication & Authorization](#3-authentication--authorization)
4. [Core API Endpoints](#4-core-api-endpoints)
5. [Request/Response Formats](#5-requestresponse-formats)
6. [Error Handling](#6-error-handling)
7. [Rate Limiting & Quotas](#7-rate-limiting--quotas)
8. [Webhooks & Callbacks](#8-webhooks--callbacks)
9. [Plugin Integration](#9-plugin-integration)
10. [SDK & Client Libraries](#10-sdk--client-libraries)
11. [API Versioning](#11-api-versioning)
12. [Testing & Development](#12-testing--development)

---

## 1. Executive Summary

### 1.1 Purpose

This document provides comprehensive API and integration specifications for the AI Game Moderator platform. It defines all RESTful endpoints, authentication mechanisms, data formats, and integration patterns for developers building clients, plugins, and integrations.

### 1.2 API Principles

| Principle | Description |
|-----------|-------------|
| **RESTful** | Resource-oriented URLs, HTTP verbs for operations |
| **JSON** | All request/response bodies use JSON format |
| **Stateless** | Each request contains all necessary information |
| **Versioned** | API versions in URL path for backward compatibility |
| **Secure** | HTTPS only, API key authentication |
| **Documented** | Auto-generated OpenAPI 3.0 documentation |
| **Rate Limited** | Protects against abuse, ensures fair usage |

### 1.3 Base URLs

| Environment | URL | Purpose |
|-------------|-----|---------|
| **Production** | `https://api.aimodbot.com` | Live customer use |
| **Staging** | `https://staging-api.aimodbot.com` | Pre-production testing |
| **Development** | `http://localhost:8000` | Local development |

---

## 2. API Overview

### 2.1 API Architecture

```mermaid
graph TB
    Client[API Client<br/>Plugin/Dashboard/SDK]
    Gateway[API Gateway<br/>api.aimodbot.com]

    subgraph "API Layer"
        Auth[Authentication Middleware]
        RateLimit[Rate Limiting Middleware]
        Validation[Request Validation]
        Routes[Route Handlers]
    end

    subgraph "Business Logic"
        ModService[Moderation Service]
        ConfigService[Config Service]
        UsageService[Usage Service]
        ReviewService[Review Service]
    end

    subgraph "Data Layer"
        DB[(Database)]
        Cache[(Redis Cache)]
    end

    Client -->|HTTPS + API Key| Gateway
    Gateway --> Auth
    Auth --> RateLimit
    RateLimit --> Validation
    Validation --> Routes

    Routes --> ModService
    Routes --> ConfigService
    Routes --> UsageService
    Routes --> ReviewService

    ModService --> DB
    ConfigService --> DB
    UsageService --> DB
    ReviewService --> DB

    ModService --> Cache
    ConfigService --> Cache
```

### 2.2 API Categories

| Category | Description | Endpoints |
|----------|-------------|-----------|
| **Moderation** | Core moderation functionality | `/v1/moderate` |
| **Usage** | Usage tracking and limits | `/v1/usage`, `/v1/usage/history` |
| **Logs** | Access moderation logs | `/v1/logs`, `/v1/logs/{id}` |
| **Configuration** | Manage customer settings | `/v1/config`, `/v1/config/rules` |
| **Review** | Manual review queue | `/v1/review/pending`, `/v1/review/{id}` |
| **Account** | Customer account management | `/v1/account`, `/v1/account/keys` |

### 2.3 Supported HTTP Methods

| Method | Usage | Idempotent | Safe |
|--------|-------|------------|------|
| **GET** | Retrieve resources | ✅ Yes | ✅ Yes |
| **POST** | Create resources, actions | ❌ No | ❌ No |
| **PUT** | Update/replace resources | ✅ Yes | ❌ No |
| **PATCH** | Partial update | ❌ No | ❌ No |
| **DELETE** | Remove resources | ✅ Yes | ❌ No |

---

## 3. Authentication & Authorization

### 3.1 API Key Authentication

#### 3.1.1 API Key Format

```
sk_live_EXAMPLE_KEY_xxxxxxxxxxxxxxxxxxxxxxxx
├─┬─┘ └─────────────────┬──────────────────────────────┘
  │                      │
Prefix              48-character random ID
(environment)
```

**Prefixes:**
- `sk_live_` - Production keys
- `sk_test_` - Test/development keys

#### 3.1.2 Providing API Key

**Header (Recommended):**
```http
Authorization: Bearer sk_live_EXAMPLE_KEY_xxxxxxxxxxxxxxxxxxxxxxxx
```

**Alternative (Query Parameter - Not Recommended):**
```http
GET /v1/usage?api_key=sk_live_...
```

⚠️ **Security:** Always use header authentication. Query parameters may be logged.

#### 3.1.3 Key Management

**Creating Keys:**
```http
POST /v1/account/keys
Content-Type: application/json

{
  "name": "Production Server 1",
  "description": "Main Minecraft server"
}
```

**Response:**
```json
{
  "key": "sk_live_AbCd1234...",
  "key_id": "key_abc123",
  "name": "Production Server 1",
  "created_at": "2025-10-24T12:00:00Z",
  "status": "active"
}
```

⚠️ **Important:** The full key is shown only once at creation time.

**Listing Keys:**
```http
GET /v1/account/keys
```

**Revoking Keys:**
```http
DELETE /v1/account/keys/{key_id}
```

### 3.2 Error Responses

**Invalid API Key:**
```http
HTTP/1.1 401 Unauthorized
Content-Type: application/json

{
  "error": {
    "code": "invalid_api_key",
    "message": "The provided API key is invalid or has been revoked",
    "type": "authentication_error"
  }
}
```

**Missing API Key:**
```http
HTTP/1.1 401 Unauthorized
Content-Type: application/json

{
  "error": {
    "code": "missing_api_key",
    "message": "No API key provided. Include in Authorization header.",
    "type": "authentication_error"
  }
}
```

---

## 4. Core API Endpoints

### 4.1 Moderation Endpoint

#### POST /v1/moderate

Analyze a chat message and receive moderation decision.

**Request:**
```http
POST /v1/moderate HTTP/1.1
Host: api.aimodbot.com
Authorization: Bearer sk_live_...
Content-Type: application/json

{
  "message": "you're such a noob kys",
  "player": {
    "uuid": "550e8400-e29b-41d4-a716-446655440000",
    "name": "steve123",
    "time_on_server_minutes": 1440
  },
  "context": {
    "recent_messages": [
      {
        "message": "hey anyone wanna trade?",
        "timestamp": "2025-10-24T14:58:00Z"
      },
      {
        "message": "this game is so hard",
        "timestamp": "2025-10-24T14:59:00Z"
      }
    ],
    "violation_history": [
      {
        "type": "spam",
        "action": "warn",
        "timestamp": "2025-10-20T10:30:00Z"
      }
    ],
    "warnings_count": 1,
    "mutes_count": 0,
    "kicks_count": 0
  },
  "timestamp": "2025-10-24T15:00:00Z",
  "metadata": {
    "server_id": "minecraft-server-1",
    "server_version": "1.20.1"
  }
}
```

**Response (200 OK):**
```json
{
  "action": "warn",
  "category": "harassment_self_harm",
  "severity": 9,
  "confidence": 0.95,
  "reasoning": "Message contains 'kys' (kill yourself) which violates rules against encouraging self-harm. Context suggests frustration rather than serious threat, but requires warning.",
  "message_to_player": "⚠️ Warning: Encouraging self-harm violates server rules. Further violations may result in mute or ban.",
  "should_cancel_message": true,
  "metadata": {
    "filtered_pre_llm": false,
    "llm_model": "claude-3-5-haiku-20241022",
    "processing_time_ms": 847,
    "request_id": "req_abc123xyz"
  }
}
```

**Request Schema:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `message` | string | ✅ Yes | The chat message to analyze (max 500 chars) |
| `player.uuid` | string (UUID) | ✅ Yes | Player's unique identifier |
| `player.name` | string | ✅ Yes | Player's display name |
| `player.time_on_server_minutes` | integer | ⬜ No | Minutes player has been on server |
| `context.recent_messages` | array | ⬜ No | Last 5-10 messages from player |
| `context.violation_history` | array | ⬜ No | Past violations (last 30 days) |
| `context.warnings_count` | integer | ⬜ No | Total warnings received |
| `timestamp` | string (ISO 8601) | ✅ Yes | When message was sent |
| `metadata` | object | ⬜ No | Additional metadata |

**Response Schema:**

| Field | Type | Description |
|-------|------|-------------|
| `action` | enum | `none`, `warn`, `mute`, `kick`, `ban` |
| `category` | string | Violation category or `null` |
| `severity` | integer | 1-10 severity scale |
| `confidence` | float | 0.0-1.0 confidence score |
| `reasoning` | string | Human-readable explanation |
| `message_to_player` | string | Formatted message to send to player |
| `should_cancel_message` | boolean | Whether to block the message from chat |
| `metadata` | object | Processing metadata |

**Categories:**

| Category | Description |
|----------|-------------|
| `toxicity` | General toxic behavior, insults |
| `harassment` | Targeted harassment of player(s) |
| `hate_speech` | Racist, sexist, homophobic content |
| `self_harm` | Encouraging suicide or self-harm |
| `spam` | Repeated messages, flooding |
| `advertising` | Promoting other servers/products |
| `explicit` | Sexual or graphic content |
| `threat` | Threats of violence |

**Error Responses:**

```http
HTTP/1.1 400 Bad Request
{
  "error": {
    "code": "invalid_request",
    "message": "Missing required field: player.uuid",
    "type": "validation_error",
    "param": "player.uuid"
  }
}
```

```http
HTTP/1.1 403 Forbidden
{
  "error": {
    "code": "quota_exceeded",
    "message": "Monthly message quota exceeded. Upgrade your plan or wait for reset.",
    "type": "quota_error",
    "current_usage": 10000,
    "quota_limit": 10000,
    "resets_at": "2025-11-01T00:00:00Z"
  }
}
```

```http
HTTP/1.1 429 Too Many Requests
{
  "error": {
    "code": "rate_limit_exceeded",
    "message": "Too many requests. Please slow down.",
    "type": "rate_limit_error",
    "retry_after": 60
  }
}
```

---

### 4.2 Usage Endpoint

#### GET /v1/usage

Get current usage statistics for the authenticated customer.

**Request:**
```http
GET /v1/usage HTTP/1.1
Host: api.aimodbot.com
Authorization: Bearer sk_live_...
```

**Response (200 OK):**
```json
{
  "period": "2025-10",
  "tier": "starter",
  "tier_limit": 10000,
  "usage": {
    "messages_analyzed": 8547,
    "messages_remaining": 1453,
    "percentage_used": 85.47,
    "messages_filtered_pre_llm": 8103,
    "llm_calls": 444,
    "estimated_cost_usd": 1.23
  },
  "resets_at": "2025-11-01T00:00:00Z",
  "status": "active",
  "warnings": []
}
```

**With Warning (approaching limit):**
```json
{
  "period": "2025-10",
  "tier": "starter",
  "tier_limit": 10000,
  "usage": {
    "messages_analyzed": 9750,
    "messages_remaining": 250,
    "percentage_used": 97.5,
    "messages_filtered_pre_llm": 9263,
    "llm_calls": 487,
    "estimated_cost_usd": 2.45
  },
  "resets_at": "2025-11-01T00:00:00Z",
  "status": "warning",
  "warnings": [
    {
      "code": "approaching_limit",
      "message": "You've used 97.5% of your monthly quota. Consider upgrading to avoid service interruption.",
      "threshold": 0.9
    }
  ]
}
```

#### GET /v1/usage/history

Get historical usage data.

**Request:**
```http
GET /v1/usage/history?start_date=2025-08-01&end_date=2025-10-31 HTTP/1.1
```

**Response:**
```json
{
  "usage_history": [
    {
      "period": "2025-08",
      "messages_analyzed": 6234,
      "llm_calls": 312,
      "cost_usd": 0.87
    },
    {
      "period": "2025-09",
      "messages_analyzed": 7891,
      "llm_calls": 394,
      "cost_usd": 1.12
    },
    {
      "period": "2025-10",
      "messages_analyzed": 8547,
      "llm_calls": 444,
      "cost_usd": 1.23
    }
  ]
}
```

---

### 4.3 Logs Endpoint

#### GET /v1/logs

Retrieve moderation logs with filtering and pagination.

**Request:**
```http
GET /v1/logs?page=1&limit=50&action=warn&start_date=2025-10-24T00:00:00Z HTTP/1.1
```

**Query Parameters:**

| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `page` | integer | Page number (1-indexed) | 1 |
| `limit` | integer | Results per page (max 100) | 50 |
| `player_uuid` | string | Filter by player UUID | - |
| `player_name` | string | Filter by player name | - |
| `action` | enum | Filter by action taken | - |
| `category` | enum | Filter by violation category | - |
| `min_severity` | integer | Minimum severity (1-10) | - |
| `start_date` | ISO 8601 | Start of date range | - |
| `end_date` | ISO 8601 | End of date range | - |

**Response (200 OK):**
```json
{
  "logs": [
    {
      "id": 123456,
      "player": {
        "uuid": "550e8400-e29b-41d4-a716-446655440000",
        "name": "steve123"
      },
      "message": "you're such a noob kys",
      "timestamp": "2025-10-24T15:00:00Z",
      "analysis": {
        "category": "harassment_self_harm",
        "severity": 9,
        "confidence": 0.95,
        "reasoning": "Message contains 'kys' which violates rules..."
      },
      "action": "warn",
      "filtered_pre_llm": false,
      "manual_review_required": false
    },
    {
      "id": 123455,
      "player": {
        "uuid": "660e8400-e29b-41d4-a716-446655440001",
        "name": "griefer99"
      },
      "message": "spam spam spam spam spam",
      "timestamp": "2025-10-24T14:45:00Z",
      "analysis": {
        "category": "spam",
        "severity": 6,
        "confidence": 1.0,
        "reasoning": "Repeated message detected"
      },
      "action": "mute",
      "filtered_pre_llm": true,
      "manual_review_required": false
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 50,
    "total": 1247,
    "pages": 25,
    "has_next": true,
    "has_prev": false
  }
}
```

#### GET /v1/logs/{id}

Retrieve a specific log entry by ID.

**Response:**
```json
{
  "id": 123456,
  "player": {
    "uuid": "550e8400-e29b-41d4-a716-446655440000",
    "name": "steve123"
  },
  "message": "you're such a noob kys",
  "timestamp": "2025-10-24T15:00:00Z",
  "analysis": {
    "category": "harassment_self_harm",
    "severity": 9,
    "confidence": 0.95,
    "reasoning": "Message contains 'kys' (kill yourself) which violates rules against encouraging self-harm. Context suggests frustration rather than serious threat, but requires warning."
  },
  "action": "warn",
  "context": {
    "recent_messages": [...],
    "violation_history": [...]
  },
  "filtered_pre_llm": false,
  "manual_review_required": false,
  "llm_cost_usd": 0.0003,
  "processing_time_ms": 847
}
```

---

### 4.4 Configuration Endpoint

#### GET /v1/config

Retrieve current customer configuration.

**Response:**
```json
{
  "automation_level": "auto_warn",
  "server_rules": "- No harassment or bullying\n- No hate speech\n- Keep chat family-friendly\n- No spam or excessive caps",
  "custom_blocked_words": ["discord.gg", "ipgrabber"],
  "notification_settings": {
    "notify_admins_on_action": true,
    "notify_admins_on_review": true,
    "daily_summary_email": false
  },
  "confidence_threshold": 0.7,
  "escalation_enabled": true
}
```

#### PUT /v1/config

Update customer configuration.

**Request:**
```http
PUT /v1/config HTTP/1.1
Content-Type: application/json

{
  "automation_level": "auto_mute",
  "server_rules": "Updated rules...",
  "custom_blocked_words": ["newword1", "newword2"],
  "confidence_threshold": 0.75
}
```

**Response (200 OK):**
```json
{
  "message": "Configuration updated successfully",
  "updated_fields": ["automation_level", "confidence_threshold"]
}
```

#### PATCH /v1/config

Partially update configuration (update only specified fields).

---

### 4.5 Review Queue Endpoint

#### GET /v1/review/pending

Get pending manual review items.

**Response:**
```json
{
  "pending_reviews": [
    {
      "id": "review_abc123",
      "log_id": 123450,
      "player": {
        "uuid": "770e8400-e29b-41d4-a716-446655440002",
        "name": "player42"
      },
      "message": "i hate this server",
      "ai_recommendation": {
        "action": "warn",
        "category": "toxicity",
        "severity": 5,
        "confidence": 0.62,
        "reasoning": "Message expresses negativity but may not warrant action. Low confidence - manual review recommended."
      },
      "created_at": "2025-10-24T14:30:00Z",
      "reason": "low_confidence"
    }
  ],
  "total_pending": 3
}
```

#### POST /v1/review/{id}/approve

Approve AI recommendation.

**Request:**
```http
POST /v1/review/review_abc123/approve HTTP/1.1
Content-Type: application/json

{
  "comments": "Approved - clear violation"
}
```

**Response:**
```json
{
  "message": "Review approved. Action executed.",
  "action_taken": "warn",
  "player_uuid": "770e8400-e29b-41d4-a716-446655440002"
}
```

#### POST /v1/review/{id}/reject

Reject AI recommendation (no action).

#### POST /v1/review/{id}/customize

Customize action before execution.

**Request:**
```json
{
  "action": "mute",
  "duration_minutes": 30,
  "custom_message": "Custom warning message",
  "comments": "Escalating to mute based on history"
}
```

---

### 4.6 Account Management

#### GET /v1/account

Get account information.

**Response:**
```json
{
  "customer_id": 42,
  "email": "admin@example.com",
  "tier": "starter",
  "status": "active",
  "created_at": "2025-08-15T10:00:00Z",
  "subscription": {
    "stripe_subscription_id": "sub_abc123",
    "current_period_start": "2025-10-01T00:00:00Z",
    "current_period_end": "2025-11-01T00:00:00Z",
    "cancel_at_period_end": false
  }
}
```

#### PATCH /v1/account

Update account details.

---

## 5. Request/Response Formats

### 5.1 Standard Request Headers

```http
POST /v1/moderate HTTP/1.1
Host: api.aimodbot.com
Authorization: Bearer sk_live_...
Content-Type: application/json
User-Agent: AIModeratorPlugin/1.0.0 (Minecraft/1.20.1)
X-Request-ID: req_abc123xyz  (optional, for tracing)
```

### 5.2 Standard Response Headers

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req_abc123xyz
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1698249600
```

### 5.3 Pagination Format

All list endpoints support pagination:

**Request:**
```
GET /v1/logs?page=2&limit=25
```

**Response:**
```json
{
  "logs": [...],
  "pagination": {
    "page": 2,
    "limit": 25,
    "total": 1247,
    "pages": 50,
    "has_next": true,
    "has_prev": true,
    "next_url": "/v1/logs?page=3&limit=25",
    "prev_url": "/v1/logs?page=1&limit=25"
  }
}
```

### 5.4 Timestamps

All timestamps use ISO 8601 format with UTC timezone:

```json
{
  "timestamp": "2025-10-24T15:00:00Z"
}
```

---

## 6. Error Handling

### 6.1 Error Response Format

```json
{
  "error": {
    "code": "error_code",
    "message": "Human-readable error message",
    "type": "error_type",
    "param": "field_name",  // Optional: which parameter caused error
    "request_id": "req_abc123xyz"
  }
}
```

### 6.2 HTTP Status Codes

| Code | Meaning | Usage |
|------|---------|-------|
| **200** | OK | Successful request |
| **201** | Created | Resource created successfully |
| **204** | No Content | Successful request, no response body |
| **400** | Bad Request | Invalid request format or parameters |
| **401** | Unauthorized | Missing or invalid API key |
| **403** | Forbidden | Valid auth but insufficient permissions/quota |
| **404** | Not Found | Resource doesn't exist |
| **429** | Too Many Requests | Rate limit exceeded |
| **500** | Internal Server Error | Server-side error |
| **503** | Service Unavailable | Temporary downtime |

### 6.3 Error Codes

| Code | Description | Action |
|------|-------------|--------|
| `invalid_api_key` | API key is invalid or revoked | Check API key |
| `missing_api_key` | No API key provided | Provide API key in header |
| `invalid_request` | Malformed request | Check request format |
| `validation_error` | Request failed validation | Fix specified parameter |
| `quota_exceeded` | Monthly usage limit reached | Upgrade tier or wait |
| `rate_limit_exceeded` | Too many requests | Slow down, retry after delay |
| `resource_not_found` | Requested resource doesn't exist | Check resource ID |
| `server_error` | Internal server error | Retry, contact support |
| `service_unavailable` | Service temporarily down | Retry after delay |

### 6.4 Retry Logic

**Recommended retry strategy for 5xx errors and 429:**

```python
def make_request_with_retry(url, max_retries=3):
    for attempt in range(max_retries):
        response = requests.post(url, ...)

        if response.status_code == 200:
            return response.json()

        if response.status_code == 429:
            retry_after = int(response.headers.get('Retry-After', 60))
            time.sleep(retry_after)
            continue

        if response.status_code >= 500:
            backoff = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
            time.sleep(backoff)
            continue

        # Client error, don't retry
        raise APIError(response)

    raise MaxRetriesExceeded()
```

---

## 7. Rate Limiting & Quotas

### 7.1 Rate Limiting

**Per-API-Key Limits:**

| Tier | Requests per Minute | Requests per Hour | Burst |
|------|---------------------|-------------------|-------|
| **Starter** | 100 | 5000 | 120 |
| **Growth** | 300 | 15000 | 360 |
| **Enterprise** | 1000 | 50000 | 1200 |

**Rate Limit Headers:**

```http
X-RateLimit-Limit: 100          # Max requests per minute
X-RateLimit-Remaining: 87       # Remaining requests
X-RateLimit-Reset: 1698249600   # Unix timestamp when limit resets
```

**Rate Limit Exceeded Response:**

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 60
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1698249600

{
  "error": {
    "code": "rate_limit_exceeded",
    "message": "You have exceeded the rate limit. Please retry after 60 seconds.",
    "type": "rate_limit_error",
    "retry_after": 60
  }
}
```

### 7.2 Usage Quotas

**Monthly Message Analysis Quotas:**

| Tier | Messages/Month | Overage |
|------|----------------|---------|
| **Starter** | 10,000 | $0.015/message |
| **Growth** | 50,000 | $0.012/message |
| **Enterprise** | 200,000+ | Custom pricing |

**Quota Enforcement:**

- Soft limit: Warning at 80% usage
- Hard limit: 403 Forbidden at 100% usage
- Overage: Optional, configurable per customer

**Quota Exceeded Response:**

```http
HTTP/1.1 403 Forbidden

{
  "error": {
    "code": "quota_exceeded",
    "message": "Monthly message quota exceeded. Upgrade your plan or wait for reset on 2025-11-01.",
    "type": "quota_error",
    "current_usage": 10000,
    "quota_limit": 10000,
    "resets_at": "2025-11-01T00:00:00Z"
  }
}
```

---

## 8. Webhooks & Callbacks

### 8.1 Webhook Events (Future Feature)

Webhooks allow you to receive real-time notifications of events.

**Supported Events:**
- `moderation.action_taken` - Moderation action executed
- `moderation.review_required` - Manual review needed
- `usage.quota_warning` - Approaching usage limit
- `usage.quota_exceeded` - Quota exceeded
- `config.updated` - Configuration changed

**Webhook Payload:**

```json
{
  "event": "moderation.action_taken",
  "timestamp": "2025-10-24T15:00:00Z",
  "data": {
    "log_id": 123456,
    "player_uuid": "550e8400-e29b-41d4-a716-446655440000",
    "action": "warn",
    "severity": 9
  }
}
```

**Configuration:**

```http
POST /v1/webhooks
{
  "url": "https://your-server.com/webhooks/aimod",
  "events": ["moderation.action_taken", "moderation.review_required"],
  "secret": "your_webhook_secret"
}
```

---

## 9. Plugin Integration

### 9.1 Plugin Integration Flow

```mermaid
sequenceDiagram
    participant MC as Minecraft Server
    participant Plugin as AI Mod Plugin
    participant API as Backend API

    MC->>Plugin: Server starts
    Plugin->>Plugin: Load config (API key)
    Plugin->>API: Validate API key
    API-->>Plugin: Valid + customer info

    loop Every chat message
        MC->>Plugin: AsyncPlayerChatEvent
        Plugin->>Plugin: Pre-filter check
        alt Needs AI analysis
            Plugin->>API: POST /v1/moderate
            API-->>Plugin: Moderation response
            Plugin->>MC: Execute action (warn/mute/kick)
        end
    end

    Plugin->>API: GET /v1/config (every 5 min)
    API-->>Plugin: Latest configuration
```

### 9.2 Plugin Configuration

**config.yml:**
```yaml
api:
  key: "sk_live_..."
  url: "https://api.aimodbot.com"
  timeout_seconds: 5
  retry_attempts: 3

cache:
  enabled: true
  ttl_seconds: 300

fallback:
  on_api_error: "allow"  # or "block"
```

### 9.3 Error Handling in Plugin

**API Unavailable:**
- Fallback to local pre-filter rules
- Log error, continue game operation
- Alert admins

**Timeout:**
- Default to configurable safe behavior
- Retry with exponential backoff

**Invalid Response:**
- Log error with request ID
- Default to "no action" or "review"

---

## 10. SDK & Client Libraries

### 10.1 Official SDKs (Future)

**Planned SDKs:**
- Python SDK
- Java SDK (for plugins)
- JavaScript/TypeScript SDK (for web)

**Example (Python SDK):**

```python
from aimod import AIModerator

client = AIModerator(api_key="sk_live_...")

# Moderate a message
response = client.moderate(
    message="toxic message",
    player={"uuid": "...", "name": "steve123"},
    context={...}
)

if response.action == "warn":
    print(f"Warning: {response.message_to_player}")

# Get usage
usage = client.get_usage()
print(f"Used {usage.messages_analyzed} of {usage.tier_limit}")
```

### 10.2 Code Examples

**cURL:**
```bash
curl https://api.aimodbot.com/v1/moderate \
  -H "Authorization: Bearer sk_live_..." \
  -H "Content-Type: application/json" \
  -d '{
    "message": "test message",
    "player": {"uuid": "...", "name": "player1"},
    "timestamp": "2025-10-24T15:00:00Z"
  }'
```

**Python (requests):**
```python
import requests

response = requests.post(
    "https://api.aimodbot.com/v1/moderate",
    headers={
        "Authorization": "Bearer sk_live_...",
        "Content-Type": "application/json"
    },
    json={
        "message": "test message",
        "player": {"uuid": "...", "name": "player1"},
        "timestamp": "2025-10-24T15:00:00Z"
    }
)

data = response.json()
```

**Java (OkHttp):**
```java
OkHttpClient client = new OkHttpClient();

String json = "{\"message\":\"test message\",\"player\":{...}}";

RequestBody body = RequestBody.create(json, MediaType.JSON);

Request request = new Request.Builder()
    .url("https://api.aimodbot.com/v1/moderate")
    .addHeader("Authorization", "Bearer sk_live_...")
    .post(body)
    .build();

Response response = client.newCall(request).execute();
String responseBody = response.body().string();
```

---

## 11. API Versioning

### 11.1 Versioning Strategy

**URL Path Versioning:**
```
https://api.aimodbot.com/v1/moderate
                          ^^
                       version
```

**Version Support Policy:**
- Current version: `v1`
- Support duration: Minimum 12 months after deprecation notice
- Breaking changes: Require new version
- Non-breaking changes: Added to current version

### 11.2 Deprecation Process

1. **Announcement:** 6 months notice via email, dashboard, changelog
2. **Warning Headers:** `Deprecation: true` header on deprecated endpoints
3. **Sunset Date:** `Sunset: Sat, 01 Nov 2026 00:00:00 GMT` header
4. **Migration Guide:** Provided in documentation
5. **Shutdown:** Endpoint returns 410 Gone after sunset

**Example Deprecation Header:**
```http
Deprecation: true
Sunset: Sat, 01 Nov 2026 00:00:00 GMT
Link: <https://docs.aimodbot.com/migration-v2>; rel="deprecation"
```

---

## 12. Testing & Development

### 12.1 Test Environment

**Test API Keys:**
```
sk_test_abc123... (always valid)
```

**Test Mode Behavior:**
- No charges
- No usage quota enforcement
- Mock AI responses (configurable)
- Isolated test data

### 12.2 Interactive API Documentation

**OpenAPI/Swagger UI:**
```
https://api.aimodbot.com/docs
```

Features:
- Interactive endpoint testing
- Request/response examples
- Schema documentation
- Try API directly from browser

### 12.3 Postman Collection

Download pre-configured Postman collection:
```
https://docs.aimodbot.com/postman/ai-moderator.json
```

---

## Appendices

### A. Complete Endpoint Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/moderate` | Analyze chat message |
| GET | `/v1/usage` | Get current usage |
| GET | `/v1/usage/history` | Get usage history |
| GET | `/v1/logs` | List moderation logs |
| GET | `/v1/logs/{id}` | Get specific log |
| GET | `/v1/config` | Get configuration |
| PUT | `/v1/config` | Update configuration |
| PATCH | `/v1/config` | Partial update |
| GET | `/v1/review/pending` | List pending reviews |
| POST | `/v1/review/{id}/approve` | Approve review |
| POST | `/v1/review/{id}/reject` | Reject review |
| POST | `/v1/review/{id}/customize` | Custom action |
| GET | `/v1/account` | Get account info |
| GET | `/v1/account/keys` | List API keys |
| POST | `/v1/account/keys` | Create API key |
| DELETE | `/v1/account/keys/{id}` | Revoke API key |

### B. OpenAPI Specification

Full OpenAPI 3.0 specification available at:
```
https://api.aimodbot.com/openapi.json
```

---

**END OF DOCUMENT**

---

*This API specification is subject to change. All changes will be communicated via changelog and deprecation notices.*
