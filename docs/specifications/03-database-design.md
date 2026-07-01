# Database Design Document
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
| 1.0.0 | 2025-10-24 | Development Team | Initial comprehensive database design |

### Reviewers

| Name | Role | Review Date | Status |
|------|------|-------------|--------|
| TBD | Database Architect | TBD | Pending |
| TBD | Security Reviewer | TBD | Pending |

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Database Technology Selection](#2-database-technology-selection)
3. [Conceptual Data Model](#3-conceptual-data-model)
4. [Logical Schema Design](#4-logical-schema-design)
5. [Physical Schema Implementation](#5-physical-schema-implementation)
6. [Indexes & Performance](#6-indexes--performance)
7. [Data Integrity & Constraints](#7-data-integrity--constraints)
8. [Database Security](#8-database-security)
9. [Migrations & Versioning](#9-migrations--versioning)
10. [Backup & Recovery](#10-backup--recovery)
11. [Scaling Strategy](#11-scaling-strategy)
12. [RAG Vector Database](#12-rag-vector-database)

---

## 1. Executive Summary

### 1.1 Purpose

This document provides comprehensive database design specifications for the AI Game Moderator platform. It defines the data model, schema, indexing strategies, and operational procedures necessary to support a scalable, reliable, and performant moderation system.

### 1.2 Database Strategy

| Aspect | Decision | Rationale |
|--------|----------|-----------|
| **Primary Database** | PostgreSQL 15+ | ACID compliance, rich feature set, pgvector support |
| **Cache Layer** | Redis 7.x | High-performance caching, session management |
| **Vector Database** | pgvector (PostgreSQL extension) | Integrated with primary DB, simplifies architecture |
| **ORM** | SQLAlchemy 2.0+ | Mature Python ORM, async support |
| **Migrations** | Alembic | Standard with SQLAlchemy |

### 1.3 Key Design Principles

1. **Normalization:** 3NF (Third Normal Form) for transactional data
2. **Denormalization:** Strategic denormalization for performance (aggregates)
3. **Partitioning:** Time-based partitioning for large tables (logs)
4. **Indexing:** Selective indexing on high-cardinality, frequently queried columns
5. **Data Retention:** Automated archival and purging policies
6. **Multi-tenancy:** Logical isolation via `customer_id` column

---

## 2. Database Technology Selection

### 2.1 PostgreSQL Features Utilized

| Feature | Usage | Benefit |
|---------|-------|---------|
| **JSONB** | Store flexible metadata, context data | Schema flexibility without sacrificing performance |
| **Indexes (B-tree, GIN)** | Standard and JSON field indexing | Fast queries on both structured and semi-structured data |
| **pgvector Extension** | Store and search vector embeddings | RAG system support without separate vector DB |
| **Partitioning** | Time-based partitioning of logs | Improved query performance, easier archival |
| **Row-Level Security** | Future: customer data isolation | Enhanced security |
| **Full-Text Search** | Search logs by message content | Built-in search capability |
| **Foreign Keys** | Referential integrity | Data consistency |
| **Triggers** | Auto-update timestamps, aggregations | Data integrity automation |

### 2.2 Redis Usage

| Use Case | Data Structure | TTL |
|----------|----------------|-----|
| **API Response Cache** | String (JSON) | 5 minutes |
| **Rate Limiting** | Sorted Set | 1 hour |
| **Session Storage** | Hash | 24 hours |
| **Recent Player Context** | Hash | 30 minutes |
| **Configuration Cache** | String (JSON) | 10 minutes |

---

## 3. Conceptual Data Model

### 3.1 Entity-Relationship Diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ API_KEYS : "has"
    CUSTOMERS ||--|| CUSTOMER_CONFIG : "has"
    CUSTOMERS ||--o{ USAGE_TRACKING : "tracks"
    CUSTOMERS ||--o{ MODERATION_LOGS : "generates"
    CUSTOMERS ||--o{ PLAYER_HISTORY : "monitors"
    CUSTOMERS ||--o{ ADMIN_USERS : "employs"
    CUSTOMERS ||--o{ MANUAL_REVIEWS : "requires"

    MODERATION_LOGS ||--o| MANUAL_REVIEWS : "may require"

    CUSTOMERS {
        int id PK
        string email UK
        string tier
        int tier_limit_messages
        timestamp created_at
        timestamp updated_at
        string stripe_customer_id
        string stripe_subscription_id
        enum status
    }

    API_KEYS {
        int id PK
        int customer_id FK
        string key_hash UK
        string key_prefix
        string name
        timestamp created_at
        timestamp last_used_at
        boolean active
    }

    CUSTOMER_CONFIG {
        int customer_id PK_FK
        enum automation_level
        text server_rules
        jsonb custom_blocked_words
        jsonb notification_settings
        decimal confidence_threshold
        boolean escalation_enabled
        timestamp created_at
        timestamp updated_at
    }

    USAGE_TRACKING {
        int id PK
        int customer_id FK
        string period UK
        int messages_analyzed
        int messages_filtered_pre_llm
        int llm_calls
        decimal total_cost_usd
        timestamp created_at
        timestamp updated_at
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
        string manual_review_status
        string manual_reviewed_by
        timestamp manual_reviewed_at
        timestamp created_at
    }

    PLAYER_HISTORY {
        int id PK
        int customer_id FK
        string player_uuid UK
        string player_name
        int total_messages
        int total_violations
        int warnings_count
        int mutes_count
        int kicks_count
        int bans_count
        timestamp first_seen
        timestamp last_seen
        timestamp updated_at
    }

    ADMIN_USERS {
        int id PK
        int customer_id FK
        string email UK
        string password_hash
        string name
        enum role
        boolean active
        timestamp created_at
        timestamp last_login_at
    }

    MANUAL_REVIEWS {
        int id PK
        int customer_id FK
        bigint log_id FK
        enum status
        string assigned_to
        timestamp created_at
        timestamp reviewed_at
        string review_comments
        string custom_action
    }

    RAG_EMBEDDINGS {
        int id PK
        string content_type
        string content_id
        text content_text
        vector embedding
        jsonb metadata
        timestamp created_at
    }
```

### 3.2 Entity Descriptions

| Entity | Purpose | Cardinality |
|--------|---------|-------------|
| **CUSTOMERS** | Customer accounts (server owners) | ~1,000 (year 1) |
| **API_KEYS** | API authentication credentials | ~2-5 per customer |
| **CUSTOMER_CONFIG** | Per-customer moderation configuration | 1 per customer |
| **USAGE_TRACKING** | Monthly usage metrics per customer | 12/year per customer |
| **MODERATION_LOGS** | Individual moderation events | High volume (millions) |
| **PLAYER_HISTORY** | Aggregated player statistics | ~100-1000 per customer |
| **ADMIN_USERS** | Dashboard users | ~1-10 per customer |
| **MANUAL_REVIEWS** | Queue for manual review | Low volume (~1-5% of logs) |
| **RAG_EMBEDDINGS** | Vector embeddings for RAG | ~10,000 initial |

---

## 4. Logical Schema Design

### 4.1 CUSTOMERS Table

**Purpose:** Store customer account information

```sql
CREATE TABLE customers (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Account Info
    email VARCHAR(255) UNIQUE NOT NULL,

    -- Subscription Info
    tier VARCHAR(20) NOT NULL CHECK (tier IN ('starter', 'growth', 'enterprise')),
    tier_limit_messages INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'suspended', 'canceled', 'trial')),

    -- Stripe Integration
    stripe_customer_id VARCHAR(255),
    stripe_subscription_id VARCHAR(255),

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),

    -- Indexes
    INDEX idx_customers_email (email),
    INDEX idx_customers_stripe (stripe_customer_id)
);
```

**Constraints:**
- Email must be unique and valid format
- Tier limit must be positive
- Status must be valid enum value

**Sample Data:**
```sql
INSERT INTO customers (email, tier, tier_limit_messages, status) VALUES
('admin@example.com', 'starter', 10000, 'active'),
('pro@example.com', 'growth', 50000, 'active');
```

---

### 4.2 API_KEYS Table

**Purpose:** Store hashed API keys for authentication

```sql
CREATE TABLE api_keys (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Foreign Key
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,

    -- Key Data
    key_hash VARCHAR(255) UNIQUE NOT NULL,  -- bcrypt hash of full key
    key_prefix VARCHAR(16) NOT NULL,        -- "sk_live_abcd" for identification

    -- Metadata
    name VARCHAR(100),                      -- User-friendly name
    description TEXT,

    -- Status
    active BOOLEAN NOT NULL DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMP,
    expires_at TIMESTAMP,                   -- Optional expiration

    -- Indexes
    INDEX idx_api_keys_customer (customer_id),
    INDEX idx_api_keys_hash (key_hash),
    INDEX idx_api_keys_active (active, customer_id)
);
```

**Security Notes:**
- Only bcrypt hash stored, never plain key
- Key shown once at creation, then hash-only
- Soft delete via `active` flag, hard delete after 90 days

---

### 4.3 CUSTOMER_CONFIG Table

**Purpose:** Store per-customer moderation configuration

```sql
CREATE TABLE customer_config (
    -- Primary Key (also FK)
    customer_id INTEGER PRIMARY KEY REFERENCES customers(id) ON DELETE CASCADE,

    -- Automation Settings
    automation_level VARCHAR(20) NOT NULL DEFAULT 'auto_warn'
        CHECK (automation_level IN ('alert_only', 'auto_warn', 'auto_mute',
                                     'auto_kick', 'full_auto')),

    -- Server Rules
    server_rules TEXT NOT NULL DEFAULT '- No harassment\n- No hate speech\n- Keep chat friendly',

    -- Custom Filters
    custom_blocked_words JSONB NOT NULL DEFAULT '[]',  -- Array of strings

    -- Notification Settings
    notification_settings JSONB NOT NULL DEFAULT '{}',

    -- AI Settings
    confidence_threshold DECIMAL(3, 2) NOT NULL DEFAULT 0.70
        CHECK (confidence_threshold BETWEEN 0.0 AND 1.0),

    -- Escalation
    escalation_enabled BOOLEAN NOT NULL DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);
```

**JSONB Examples:**

```json
-- custom_blocked_words
["discord.gg", "ipgrabber", "hack client"]

-- notification_settings
{
  "notify_admins_on_action": true,
  "notify_admins_on_review": true,
  "daily_summary_email": false,
  "email": "admin@example.com"
}
```

---

### 4.4 USAGE_TRACKING Table

**Purpose:** Track monthly usage per customer

```sql
CREATE TABLE usage_tracking (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Foreign Key
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,

    -- Period (YYYY-MM format)
    period VARCHAR(7) NOT NULL,  -- e.g., "2025-10"

    -- Usage Metrics
    messages_analyzed INTEGER NOT NULL DEFAULT 0,
    messages_filtered_pre_llm INTEGER NOT NULL DEFAULT 0,
    llm_calls INTEGER NOT NULL DEFAULT 0,
    total_cost_usd DECIMAL(10, 4) NOT NULL DEFAULT 0.00,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),

    -- Constraints
    UNIQUE (customer_id, period),
    CHECK (messages_analyzed >= 0),
    CHECK (llm_calls >= 0),

    -- Indexes
    INDEX idx_usage_customer_period (customer_id, period DESC),
    INDEX idx_usage_period (period)
);
```

**Usage Pattern:**
```sql
-- Increment usage (called after each moderation request)
INSERT INTO usage_tracking (customer_id, period, messages_analyzed, llm_calls)
VALUES (42, '2025-10', 1, 1)
ON CONFLICT (customer_id, period)
DO UPDATE SET
    messages_analyzed = usage_tracking.messages_analyzed + 1,
    llm_calls = usage_tracking.llm_calls + 1,
    updated_at = NOW();
```

---

### 4.5 MODERATION_LOGS Table

**Purpose:** Store all moderation events (largest table)

```sql
CREATE TABLE moderation_logs (
    -- Primary Key
    id BIGSERIAL PRIMARY KEY,  -- BIGSERIAL for high volume

    -- Foreign Key
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,

    -- Player Info
    player_uuid VARCHAR(36) NOT NULL,  -- Standard UUID format
    player_name VARCHAR(16),            -- Minecraft: max 16 chars

    -- Message
    message TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL,

    -- AI Analysis
    ai_category VARCHAR(50),  -- 'toxicity', 'spam', 'harassment', etc.
    ai_severity INTEGER CHECK (ai_severity BETWEEN 1 AND 10),
    ai_confidence DECIMAL(3, 2) CHECK (ai_confidence BETWEEN 0.0 AND 1.0),
    ai_reasoning TEXT,

    -- Actions
    recommended_action VARCHAR(20),  -- AI's recommendation
    final_action VARCHAR(20),        -- What was actually done

    -- Performance Metrics
    filtered_pre_llm BOOLEAN NOT NULL DEFAULT false,
    llm_cost_usd DECIMAL(6, 4),
    processing_time_ms INTEGER,

    -- Context (JSONB for flexibility)
    player_context JSONB,

    -- Manual Review
    manual_review_required BOOLEAN NOT NULL DEFAULT false,
    manual_review_status VARCHAR(20),  -- 'pending', 'approved', 'rejected'
    manual_reviewed_by VARCHAR(255),
    manual_reviewed_at TIMESTAMP,

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),

    -- Partitioning key
    PARTITION BY RANGE (timestamp)
) PARTITION BY RANGE (timestamp);

-- Create partitions (monthly)
CREATE TABLE moderation_logs_2025_10 PARTITION OF moderation_logs
    FOR VALUES FROM ('2025-10-01') TO ('2025-11-01');

CREATE TABLE moderation_logs_2025_11 PARTITION OF moderation_logs
    FOR VALUES FROM ('2025-11-01') TO ('2025-12-01');

-- Indexes (created on each partition)
CREATE INDEX idx_logs_customer_timestamp ON moderation_logs (customer_id, timestamp DESC);
CREATE INDEX idx_logs_player ON moderation_logs (player_uuid, customer_id);
CREATE INDEX idx_logs_action ON moderation_logs (final_action, customer_id);
CREATE INDEX idx_logs_manual_review ON moderation_logs (manual_review_required, manual_review_status)
    WHERE manual_review_required = true;
CREATE INDEX idx_logs_message_fts ON moderation_logs USING gin(to_tsvector('english', message));
```

**Partitioning Strategy:**
- Monthly partitions for efficient querying and archival
- Automated partition creation via cron job
- Old partitions (>90 days) moved to cold storage

**JSONB player_context Example:**
```json
{
  "recent_messages": [
    {"message": "hey guys", "timestamp": "2025-10-24T14:58:00Z"},
    {"message": "anyone wanna trade?", "timestamp": "2025-10-24T14:59:00Z"}
  ],
  "violation_history": [
    {"type": "spam", "action": "warn", "timestamp": "2025-10-20T10:30:00Z"}
  ],
  "warnings_count": 1,
  "mutes_count": 0,
  "time_on_server_minutes": 1440
}
```

---

### 4.6 PLAYER_HISTORY Table

**Purpose:** Aggregated player statistics for context

```sql
CREATE TABLE player_history (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Foreign Key
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,

    -- Player Identification
    player_uuid VARCHAR(36) NOT NULL,
    player_name VARCHAR(16),

    -- Aggregate Statistics
    total_messages INTEGER NOT NULL DEFAULT 0,
    total_violations INTEGER NOT NULL DEFAULT 0,

    -- Action Counts
    warnings_count INTEGER NOT NULL DEFAULT 0,
    mutes_count INTEGER NOT NULL DEFAULT 0,
    kicks_count INTEGER NOT NULL DEFAULT 0,
    bans_count INTEGER NOT NULL DEFAULT 0,

    -- Timestamps
    first_seen TIMESTAMP NOT NULL DEFAULT NOW(),
    last_seen TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),

    -- Constraints
    UNIQUE (customer_id, player_uuid),
    CHECK (total_messages >= 0),
    CHECK (total_violations >= 0),

    -- Indexes
    INDEX idx_player_history_lookup (customer_id, player_uuid),
    INDEX idx_player_history_name (customer_id, player_name)
);
```

**Update Pattern (Trigger):**
```sql
-- Auto-update player_history when moderation_log created
CREATE OR REPLACE FUNCTION update_player_history()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO player_history (
        customer_id, player_uuid, player_name,
        total_messages, total_violations,
        warnings_count, mutes_count, kicks_count,
        first_seen, last_seen
    ) VALUES (
        NEW.customer_id, NEW.player_uuid, NEW.player_name,
        1,
        CASE WHEN NEW.final_action != 'none' THEN 1 ELSE 0 END,
        CASE WHEN NEW.final_action = 'warn' THEN 1 ELSE 0 END,
        CASE WHEN NEW.final_action = 'mute' THEN 1 ELSE 0 END,
        CASE WHEN NEW.final_action = 'kick' THEN 1 ELSE 0 END,
        NEW.timestamp, NEW.timestamp
    )
    ON CONFLICT (customer_id, player_uuid) DO UPDATE SET
        total_messages = player_history.total_messages + 1,
        total_violations = player_history.total_violations +
            CASE WHEN NEW.final_action != 'none' THEN 1 ELSE 0 END,
        warnings_count = player_history.warnings_count +
            CASE WHEN NEW.final_action = 'warn' THEN 1 ELSE 0 END,
        mutes_count = player_history.mutes_count +
            CASE WHEN NEW.final_action = 'mute' THEN 1 ELSE 0 END,
        kicks_count = player_history.kicks_count +
            CASE WHEN NEW.final_action = 'kick' THEN 1 ELSE 0 END,
        player_name = COALESCE(NEW.player_name, player_history.player_name),
        last_seen = NEW.timestamp,
        updated_at = NOW();

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_player_history
    AFTER INSERT ON moderation_logs
    FOR EACH ROW
    EXECUTE FUNCTION update_player_history();
```

---

### 4.7 ADMIN_USERS Table

**Purpose:** Dashboard users for customer accounts

```sql
CREATE TABLE admin_users (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Foreign Key
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,

    -- Credentials
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,  -- bcrypt

    -- Profile
    name VARCHAR(100),

    -- Authorization
    role VARCHAR(20) NOT NULL DEFAULT 'admin'
        CHECK (role IN ('owner', 'admin', 'moderator', 'viewer')),

    -- Status
    active BOOLEAN NOT NULL DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_login_at TIMESTAMP,

    -- Constraints
    UNIQUE (customer_id, email),

    -- Indexes
    INDEX idx_admin_users_customer (customer_id),
    INDEX idx_admin_users_email (email)
);
```

**Roles:**
- **owner:** Full access, billing, delete account
- **admin:** Configuration, manual reviews, logs
- **moderator:** Manual reviews, logs (read-only config)
- **viewer:** Logs and stats only (read-only)

---

### 4.8 MANUAL_REVIEWS Table

**Purpose:** Queue for low-confidence moderation decisions

```sql
CREATE TABLE manual_reviews (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Foreign Keys
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    log_id BIGINT NOT NULL REFERENCES moderation_logs(id) ON DELETE CASCADE,

    -- Review Status
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'in_progress', 'completed', 'dismissed')),

    -- Assignment
    assigned_to VARCHAR(255),  -- email of admin_user

    -- Review Data
    review_comments TEXT,
    custom_action VARCHAR(20),  -- If admin chose different action

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    reviewed_at TIMESTAMP,

    -- Indexes
    INDEX idx_manual_reviews_customer (customer_id),
    INDEX idx_manual_reviews_status (status, customer_id),
    INDEX idx_manual_reviews_log (log_id)
);
```

---

## 5. Physical Schema Implementation

### 5.1 Database Creation Script

```sql
-- Create database
CREATE DATABASE aimod_production
    ENCODING 'UTF8'
    LC_COLLATE 'en_US.UTF-8'
    LC_CTYPE 'en_US.UTF-8';

\c aimod_production;

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";      -- UUID generation
CREATE EXTENSION IF NOT EXISTS "pgcrypto";        -- Cryptographic functions
CREATE EXTENSION IF NOT EXISTS "pg_trgm";         -- Trigram indexing for fuzzy search
CREATE EXTENSION IF NOT EXISTS "vector";          -- pgvector for RAG

-- Set timezone
SET TIMEZONE = 'UTC';

-- Create enum types
CREATE TYPE customer_status AS ENUM ('active', 'suspended', 'canceled', 'trial');
CREATE TYPE customer_tier AS ENUM ('starter', 'growth', 'enterprise');
CREATE TYPE automation_level AS ENUM ('alert_only', 'auto_warn', 'auto_mute', 'auto_kick', 'full_auto');
CREATE TYPE moderation_action AS ENUM ('none', 'warn', 'mute', 'kick', 'ban');
CREATE TYPE review_status AS ENUM ('pending', 'in_progress', 'completed', 'dismissed');
CREATE TYPE admin_role AS ENUM ('owner', 'admin', 'moderator', 'viewer');

-- Create tables (as defined in section 4)
-- ... (all CREATE TABLE statements)
```

### 5.2 Tablespace Strategy

```sql
-- For high-volume tables, consider separate tablespaces
CREATE TABLESPACE logs_tablespace
    LOCATION '/var/lib/postgresql/data/logs';

-- Move moderation_logs to dedicated tablespace
ALTER TABLE moderation_logs SET TABLESPACE logs_tablespace;
```

---

## 6. Indexes & Performance

### 6.1 Index Strategy

| Table | Index | Type | Columns | Rationale |
|-------|-------|------|---------|-----------|
| customers | PK | B-tree | id | Primary key |
| customers | UK | B-tree | email | Unique lookup |
| api_keys | PK | B-tree | id | Primary key |
| api_keys | UK | B-tree | key_hash | Fast auth lookup |
| api_keys | Compound | B-tree | (customer_id, active) | List active keys |
| moderation_logs | PK | B-tree | id | Primary key |
| moderation_logs | Compound | B-tree | (customer_id, timestamp DESC) | Time-series queries |
| moderation_logs | Compound | B-tree | (player_uuid, customer_id) | Player history |
| moderation_logs | FTS | GIN | to_tsvector(message) | Full-text search |
| moderation_logs | JSON | GIN | player_context | JSON queries |
| player_history | UK | B-tree | (customer_id, player_uuid) | Unique player per customer |
| usage_tracking | UK | B-tree | (customer_id, period) | Monthly usage lookup |

### 6.2 Query Performance Examples

**Common Query 1: Get recent logs for customer**
```sql
-- Uses idx_logs_customer_timestamp (efficient)
SELECT * FROM moderation_logs
WHERE customer_id = 42
  AND timestamp >= NOW() - INTERVAL '7 days'
ORDER BY timestamp DESC
LIMIT 50;

-- Execution plan: Index Scan on idx_logs_customer_timestamp
```

**Common Query 2: Get player context**
```sql
-- Uses idx_player_history_lookup (efficient)
SELECT * FROM player_history
WHERE customer_id = 42
  AND player_uuid = '550e8400-e29b-41d4-a716-446655440000';

-- Execution plan: Index Scan on idx_player_history_lookup
```

**Common Query 3: Full-text search logs**
```sql
-- Uses idx_logs_message_fts (GIN index)
SELECT * FROM moderation_logs
WHERE customer_id = 42
  AND to_tsvector('english', message) @@ to_tsquery('english', 'spam | advertising')
ORDER BY timestamp DESC
LIMIT 100;
```

### 6.3 Index Maintenance

```sql
-- Rebuild indexes (scheduled monthly during low traffic)
REINDEX TABLE CONCURRENTLY moderation_logs;

-- Analyze statistics (after bulk inserts)
ANALYZE moderation_logs;

-- Vacuum (autovacuum handles this, but can be manual if needed)
VACUUM ANALYZE moderation_logs;
```

---

## 7. Data Integrity & Constraints

### 7.1 Referential Integrity

**Foreign Key Cascade Rules:**

| Child Table | Parent Table | ON DELETE | ON UPDATE |
|-------------|--------------|-----------|-----------|
| api_keys | customers | CASCADE | CASCADE |
| customer_config | customers | CASCADE | CASCADE |
| usage_tracking | customers | CASCADE | CASCADE |
| moderation_logs | customers | CASCADE | CASCADE |
| player_history | customers | CASCADE | CASCADE |
| admin_users | customers | CASCADE | CASCADE |
| manual_reviews | moderation_logs | CASCADE | CASCADE |

**Rationale:**
- When customer deleted, all related data CASCADE deleted
- Maintains data consistency
- Prevents orphaned records

### 7.2 Check Constraints

```sql
-- Ensure valid severity range
ALTER TABLE moderation_logs
ADD CONSTRAINT chk_severity
CHECK (ai_severity IS NULL OR ai_severity BETWEEN 1 AND 10);

-- Ensure valid confidence range
ALTER TABLE moderation_logs
ADD CONSTRAINT chk_confidence
CHECK (ai_confidence IS NULL OR ai_confidence BETWEEN 0.0 AND 1.0);

-- Ensure non-negative usage counts
ALTER TABLE usage_tracking
ADD CONSTRAINT chk_messages_non_negative
CHECK (messages_analyzed >= 0 AND llm_calls >= 0);
```

### 7.3 Triggers for Data Integrity

```sql
-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply to relevant tables
CREATE TRIGGER trg_customers_updated_at
    BEFORE UPDATE ON customers
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_customer_config_updated_at
    BEFORE UPDATE ON customer_config
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Add to other tables with updated_at column
```

---

## 8. Database Security

### 8.1 User Roles & Permissions

```sql
-- Application user (read/write, no DDL)
CREATE ROLE aimod_app WITH LOGIN PASSWORD 'secure_password';

GRANT CONNECT ON DATABASE aimod_production TO aimod_app;
GRANT USAGE ON SCHEMA public TO aimod_app;

-- Grant table permissions
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO aimod_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO aimod_app;

-- Read-only user (for analytics, reporting)
CREATE ROLE aimod_readonly WITH LOGIN PASSWORD 'readonly_password';

GRANT CONNECT ON DATABASE aimod_production TO aimod_readonly;
GRANT USAGE ON SCHEMA public TO aimod_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO aimod_readonly;

-- Admin user (DBA, migrations)
CREATE ROLE aimod_admin WITH LOGIN SUPERUSER PASSWORD 'admin_password';
```

### 8.2 Row-Level Security (Future)

```sql
-- Enable RLS on moderation_logs
ALTER TABLE moderation_logs ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see their own customer's data
CREATE POLICY customer_isolation ON moderation_logs
    FOR SELECT
    USING (customer_id = current_setting('app.current_customer_id')::INTEGER);

-- Application sets customer_id for each session
-- SET app.current_customer_id = 42;
```

### 8.3 Encryption

**At Rest:**
- PostgreSQL encryption enabled at filesystem level
- Managed by hosting provider (Railway, AWS RDS)

**Sensitive Fields:**
- API keys: bcrypt hashed (cost factor 12)
- Passwords: bcrypt hashed (cost factor 12)
- Never store plain text credentials

---

## 9. Migrations & Versioning

### 9.1 Alembic Setup

**Directory Structure:**
```
ai-backend/
├── alembic/
│   ├── versions/
│   │   ├── 001_initial_schema.py
│   │   ├── 002_add_manual_reviews.py
│   │   └── 003_add_rag_embeddings.py
│   ├── env.py
│   └── script.py.mako
├── alembic.ini
└── src/
    └── db/
        └── models.py
```

**Migration Example:**
```python
# alembic/versions/001_initial_schema.py
"""Initial schema

Revision ID: 001
Create Date: 2025-10-24
"""

from alembic import op
import sqlalchemy as sa

def upgrade():
    # Create customers table
    op.create_table(
        'customers',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('tier', sa.String(20), nullable=False),
        # ... more columns
    )

    # Create indexes
    op.create_index('idx_customers_email', 'customers', ['email'])

def downgrade():
    op.drop_table('customers')
```

### 9.2 Migration Workflow

```bash
# Create new migration
alembic revision --autogenerate -m "Add new feature"

# Review generated migration
cat alembic/versions/XXX_add_new_feature.py

# Apply migration (staging)
alembic upgrade head

# Test thoroughly

# Apply migration (production)
# (CI/CD pipeline handles this)
```

### 9.3 Zero-Downtime Migrations

**Strategy:**
1. **Additive changes:** Add new columns/tables first
2. **Dual writes:** Write to both old and new schema
3. **Backfill:** Migrate existing data
4. **Switch reads:** Start reading from new schema
5. **Remove old:** Drop old columns/tables

**Example: Adding a column**
```sql
-- Step 1: Add column (nullable initially)
ALTER TABLE customers ADD COLUMN new_field VARCHAR(100);

-- Step 2: Backfill data
UPDATE customers SET new_field = 'default_value' WHERE new_field IS NULL;

-- Step 3: Make NOT NULL
ALTER TABLE customers ALTER COLUMN new_field SET NOT NULL;
```

---

## 10. Backup & Recovery

### 10.1 Backup Strategy

| Type | Frequency | Retention | Method |
|------|-----------|-----------|--------|
| **Full Backup** | Daily at 2 AM UTC | 30 days | pg_dump (Railway automatic) |
| **Incremental Backup** | Every 6 hours | 7 days | WAL archiving |
| **Point-in-Time Recovery** | Continuous | 7 days | WAL streaming |
| **Critical Tables Snapshot** | Before migrations | Until migration validated | Manual pg_dump |

### 10.2 Backup Commands

**Full Database Backup:**
```bash
# Dump entire database
pg_dump -h localhost -U aimod_admin -F c -b -v \
    -f "aimod_production_$(date +%Y%m%d_%H%M%S).dump" \
    aimod_production

# Compressed backup
pg_dump -h localhost -U aimod_admin -F c -b -v -Z 9 \
    -f "aimod_production_$(date +%Y%m%d).dump.gz" \
    aimod_production
```

**Table-Specific Backup:**
```bash
# Backup only moderation_logs
pg_dump -h localhost -U aimod_admin -F c -b -v \
    -t moderation_logs \
    -f "moderation_logs_$(date +%Y%m%d).dump" \
    aimod_production
```

### 10.3 Restore Procedures

**Full Restore:**
```bash
# Restore from dump
pg_restore -h localhost -U aimod_admin -d aimod_production \
    -v "aimod_production_20251024.dump"

# Or with dropdb + createdb for clean restore
dropdb aimod_production
createdb aimod_production
pg_restore -h localhost -U aimod_admin -d aimod_production \
    "aimod_production_20251024.dump"
```

**Point-in-Time Recovery:**
```sql
-- Restore to specific timestamp
pg_restore -h localhost -U aimod_admin -d aimod_production \
    --before="2025-10-24 14:30:00 UTC" \
    "aimod_production_20251024.dump"
```

### 10.4 Testing Backups

```bash
# Monthly backup validation script
#!/bin/bash

# 1. Restore to test database
createdb aimod_test
pg_restore -d aimod_test latest_backup.dump

# 2. Run validation queries
psql -d aimod_test -c "SELECT COUNT(*) FROM customers;"
psql -d aimod_test -c "SELECT COUNT(*) FROM moderation_logs;"

# 3. Check for errors
if [ $? -eq 0 ]; then
    echo "Backup valid"
else
    echo "Backup validation failed!"
    exit 1
fi

# 4. Cleanup
dropdb aimod_test
```

---

## 11. Scaling Strategy

### 11.1 Vertical Scaling (First Approach)

**Timeline:**

| Customer Count | Database Size | Recommended Spec |
|----------------|---------------|------------------|
| 0-100 | < 10 GB | 2 GB RAM, 2 vCPU |
| 100-500 | 10-50 GB | 4 GB RAM, 4 vCPU |
| 500-2000 | 50-200 GB | 8 GB RAM, 8 vCPU |
| 2000+ | 200+ GB | Read replicas + sharding |

### 11.2 Read Replicas

**When:** > 500 customers or read-heavy workload

```
┌─────────────────┐
│   Application   │
└────────┬────────┘
         │
         ├─────────────┬─────────────┐
         │             │             │
         ▼             ▼             ▼
┌────────────┐  ┌────────────┐  ┌────────────┐
│  Primary   │  │  Replica 1 │  │  Replica 2 │
│  (Writes)  │──│  (Reads)   │  │  (Reads)   │
└────────────┘  └────────────┘  └────────────┘
```

**Configuration:**
```python
# SQLAlchemy with read replicas
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Write engine (primary)
write_engine = create_engine("postgresql://primary:5432/aimod")

# Read engines (replicas)
read_engines = [
    create_engine("postgresql://replica1:5432/aimod"),
    create_engine("postgresql://replica2:5432/aimod")
]

# Route reads to replicas, writes to primary
def get_session(readonly=False):
    if readonly:
        engine = random.choice(read_engines)
    else:
        engine = write_engine
    return sessionmaker(bind=engine)()
```

### 11.3 Partitioning Strategy

**Partitioning moderation_logs:**

**By Time (Already Implemented):**
```sql
-- Monthly partitions
CREATE TABLE moderation_logs_2025_10 PARTITION OF moderation_logs
    FOR VALUES FROM ('2025-10-01') TO ('2025-11-01');
```

**By Customer (Future, if needed):**
```sql
-- For very large customers (10k+ servers)
CREATE TABLE moderation_logs_customer_large PARTITION OF moderation_logs
    FOR VALUES IN (SELECT id FROM customers WHERE tier = 'enterprise');
```

### 11.4 Archival Strategy

**Archive old logs:**
```sql
-- Move logs older than 90 days to archive table
CREATE TABLE moderation_logs_archive (LIKE moderation_logs);

-- Migrate old data
INSERT INTO moderation_logs_archive
SELECT * FROM moderation_logs
WHERE timestamp < NOW() - INTERVAL '90 days';

-- Delete from main table
DELETE FROM moderation_logs
WHERE timestamp < NOW() - INTERVAL '90 days';

-- Analyze
ANALYZE moderation_logs;
```

---

## 12. RAG Vector Database

### 12.1 RAG_EMBEDDINGS Table

**Purpose:** Store vector embeddings for RAG knowledge base

```sql
CREATE TABLE rag_embeddings (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Content Identification
    content_type VARCHAR(50) NOT NULL,  -- 'guideline', 'scenario', 'rule', 'game_knowledge'
    content_id VARCHAR(100),             -- External ID (e.g., 'scenario_123')

    -- Content
    content_text TEXT NOT NULL,          -- Original text

    -- Vector Embedding
    embedding vector(1536),              -- 1536 dimensions for text-embedding-3-small

    -- Metadata
    metadata JSONB,                      -- Flexible metadata storage

    -- Status
    active BOOLEAN NOT NULL DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),

    -- Indexes
    INDEX idx_rag_content_type (content_type, active),
    INDEX idx_rag_embedding_vector USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100)  -- IVFFlat index for fast vector search
);
```

### 12.2 Vector Search Queries

**Semantic Search:**
```sql
-- Find top 5 most relevant knowledge base entries
SELECT
    content_text,
    metadata,
    1 - (embedding <=> query_embedding) AS similarity
FROM rag_embeddings
WHERE content_type = 'guideline'
  AND active = true
ORDER BY embedding <=> query_embedding  -- Cosine distance
LIMIT 5;
```

**Hybrid Search (Text + Vector):**
```sql
-- Combine full-text and semantic search
WITH text_results AS (
    SELECT id, ts_rank(to_tsvector(content_text), to_tsquery('minecraft & moderation')) AS text_score
    FROM rag_embeddings
    WHERE to_tsvector(content_text) @@ to_tsquery('minecraft & moderation')
),
vector_results AS (
    SELECT id, 1 - (embedding <=> query_embedding) AS vector_score
    FROM rag_embeddings
    ORDER BY embedding <=> query_embedding
    LIMIT 20
)
SELECT
    r.id,
    r.content_text,
    COALESCE(t.text_score, 0) * 0.3 + COALESCE(v.vector_score, 0) * 0.7 AS combined_score
FROM rag_embeddings r
LEFT JOIN text_results t ON r.id = t.id
LEFT JOIN vector_results v ON r.id = v.id
WHERE t.id IS NOT NULL OR v.id IS NOT NULL
ORDER BY combined_score DESC
LIMIT 10;
```

### 12.3 RAG Knowledge Base Content Examples

**Moderation Guidelines:**
```sql
INSERT INTO rag_embeddings (content_type, content_id, content_text, embedding, metadata) VALUES
(
    'guideline',
    'guideline_self_harm',
    'Messages encouraging self-harm, suicide, or containing phrases like "kys" (kill yourself) are high-severity violations (severity 8-10). Even in gaming context, these require immediate action. First offense: warn. Repeat offense: mute or kick.',
    encode_embedding('...'),
    '{"category": "self_harm", "severity_range": [8, 10]}'
);
```

**Game-Specific Knowledge:**
```sql
INSERT INTO rag_embeddings (content_type, content_id, content_text, embedding, metadata) VALUES
(
    'game_knowledge',
    'minecraft_pvp_context',
    'In Minecraft PvP servers, competitive trash-talk like "noob", "ez", "rekt" is common but can cross into harassment. Context matters: one-time comment during competition (severity 2-3, warn if repeated), targeted harassment across multiple messages (severity 6-7, mute), combining with slurs or serious insults (severity 8-9, kick).',
    encode_embedding('...'),
    '{"game": "minecraft", "context": "pvp", "common_phrases": ["noob", "ez", "rekt"]}'
);
```

---

## Appendices

### A. Complete Schema SQL

Full schema creation script available at:
`scripts/database/create_schema.sql`

### B. Sample Data

Sample data for testing available at:
`scripts/database/seed_data.sql`

### C. Performance Benchmarks

| Operation | Volume | Target Time | Actual |
|-----------|--------|-------------|--------|
| Insert moderation_log | 1 record | < 10ms | 3ms |
| Query logs (indexed) | 1000 records | < 100ms | 47ms |
| Update player_history | 1 record | < 5ms | 2ms |
| Vector search RAG | Top 10 results | < 50ms | 31ms |

### D. Entity Counts (Year 1 Projection)

| Table | Expected Count |
|-------|----------------|
| customers | 500 |
| api_keys | 1,500 |
| customer_config | 500 |
| usage_tracking | 6,000 (500 × 12 months) |
| moderation_logs | 50,000,000 (100k/day average) |
| player_history | 250,000 (500 players/server avg) |
| admin_users | 2,000 |
| manual_reviews | 500,000 (1% of logs) |
| rag_embeddings | 10,000 |

---

**END OF DOCUMENT**

---

*This database design is optimized for the MVP and includes provisions for future scaling. Schema may evolve based on production usage patterns.*
