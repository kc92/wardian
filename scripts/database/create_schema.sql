-- AI Game Moderator Database Schema
-- Version: 1.0.0
-- Created: 2025-10-24
-- Database: PostgreSQL 15+

-- ============================================================================
-- EXTENSIONS
-- ============================================================================

-- Enable required PostgreSQL extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";      -- UUID generation
CREATE EXTENSION IF NOT EXISTS "pgcrypto";       -- Cryptographic functions
CREATE EXTENSION IF NOT EXISTS "pg_trgm";        -- Trigram indexing for fuzzy search
CREATE EXTENSION IF NOT EXISTS "vector";         -- pgvector for RAG embeddings

-- Set timezone to UTC
SET TIMEZONE = 'UTC';

-- ============================================================================
-- CUSTOM TYPES
-- ============================================================================

-- Customer status enumeration
CREATE TYPE customer_status AS ENUM ('active', 'suspended', 'canceled', 'trial');

-- Customer tier enumeration
CREATE TYPE customer_tier AS ENUM ('starter', 'growth', 'enterprise');

-- Automation level enumeration
CREATE TYPE automation_level AS ENUM ('alert_only', 'auto_warn', 'auto_mute', 'auto_kick', 'full_auto');

-- Moderation action enumeration
CREATE TYPE moderation_action AS ENUM ('none', 'warn', 'mute', 'kick', 'ban');

-- Review status enumeration
CREATE TYPE review_status AS ENUM ('pending', 'in_progress', 'completed', 'dismissed');

-- Admin role enumeration
CREATE TYPE admin_role AS ENUM ('owner', 'admin', 'moderator', 'viewer');

-- ============================================================================
-- TABLE: customers
-- Purpose: Store customer account information
-- ============================================================================

CREATE TABLE customers (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Account Info
    email VARCHAR(255) UNIQUE NOT NULL,

    -- Subscription Info
    tier customer_tier NOT NULL DEFAULT 'starter',
    tier_limit_messages INTEGER NOT NULL DEFAULT 10000,
    status customer_status NOT NULL DEFAULT 'trial',

    -- Stripe Integration
    stripe_customer_id VARCHAR(255),
    stripe_subscription_id VARCHAR(255),

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_customers_email ON customers(email);
CREATE INDEX idx_customers_stripe ON customers(stripe_customer_id);
CREATE INDEX idx_customers_status ON customers(status);

-- Comments
COMMENT ON TABLE customers IS 'Customer accounts (server owners/organizations)';
COMMENT ON COLUMN customers.email IS 'Customer email address, used for login and notifications';
COMMENT ON COLUMN customers.tier IS 'Subscription tier determining feature access and limits';
COMMENT ON COLUMN customers.tier_limit_messages IS 'Monthly message analysis limit based on tier';

-- ============================================================================
-- TABLE: api_keys
-- Purpose: Store hashed API keys for authentication
-- ============================================================================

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
    is_active BOOLEAN NOT NULL DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMP,
    expires_at TIMESTAMP                    -- Optional expiration
);

-- Indexes
CREATE INDEX idx_api_keys_customer ON api_keys(customer_id);
CREATE INDEX idx_api_keys_hash ON api_keys(key_hash);
CREATE INDEX idx_api_keys_active ON api_keys(is_active, customer_id);

-- Comments
COMMENT ON TABLE api_keys IS 'API authentication keys for customers';
COMMENT ON COLUMN api_keys.key_hash IS 'bcrypt hash of the full API key (never store plaintext)';
COMMENT ON COLUMN api_keys.key_prefix IS 'First few characters of key for identification';
COMMENT ON COLUMN api_keys.is_active IS 'Soft delete flag - inactive keys cannot authenticate';

-- ============================================================================
-- TABLE: customer_config
-- Purpose: Store per-customer moderation configuration
-- ============================================================================

CREATE TABLE customer_config (
    -- Primary Key (also FK)
    customer_id INTEGER PRIMARY KEY REFERENCES customers(id) ON DELETE CASCADE,

    -- Automation Settings
    automation_level automation_level NOT NULL DEFAULT 'auto_warn',

    -- Server Rules
    server_rules TEXT NOT NULL DEFAULT '- No harassment
- No hate speech
- Keep chat friendly',

    -- Custom Filters (JSONB for flexibility)
    custom_blocked_words JSONB NOT NULL DEFAULT '[]',

    -- Notification Settings (JSONB)
    notification_settings JSONB NOT NULL DEFAULT '{"notify_admins_on_action": true, "notify_admins_on_review": true, "daily_summary_email": false}',

    -- AI Settings
    confidence_threshold DECIMAL(3, 2) NOT NULL DEFAULT 0.70
        CHECK (confidence_threshold BETWEEN 0.0 AND 1.0),

    -- Pre-filter Configuration (JSONB)
    pre_filter_config JSONB NOT NULL DEFAULT '{"enabled": true, "block_urls": true, "block_spam": true, "max_caps_percentage": 70}',

    -- Escalation
    escalation_enabled BOOLEAN NOT NULL DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Comments
COMMENT ON TABLE customer_config IS 'Per-customer moderation configuration and settings';
COMMENT ON COLUMN customer_config.automation_level IS 'Level of automated moderation actions';
COMMENT ON COLUMN customer_config.server_rules IS 'Custom server rules displayed to AI for context';
COMMENT ON COLUMN customer_config.custom_blocked_words IS 'JSON array of custom blocked words/phrases';
COMMENT ON COLUMN customer_config.confidence_threshold IS 'Minimum AI confidence (0.0-1.0) to trigger automated action';

-- ============================================================================
-- TABLE: usage_tracking
-- Purpose: Track monthly usage per customer
-- ============================================================================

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
    CHECK (total_cost_usd >= 0)
);

-- Indexes
CREATE INDEX idx_usage_customer_period ON usage_tracking(customer_id, period DESC);
CREATE INDEX idx_usage_period ON usage_tracking(period);

-- Comments
COMMENT ON TABLE usage_tracking IS 'Monthly usage metrics per customer for billing and analytics';
COMMENT ON COLUMN usage_tracking.period IS 'YYYY-MM format representing the billing period';
COMMENT ON COLUMN usage_tracking.messages_filtered_pre_llm IS 'Messages caught by pre-filters (no LLM cost)';

-- ============================================================================
-- TABLE: moderation_logs
-- Purpose: Store all moderation events (high volume table)
-- ============================================================================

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
    ai_severity INTEGER CHECK (ai_severity IS NULL OR ai_severity BETWEEN 1 AND 10),
    ai_confidence DECIMAL(3, 2) CHECK (ai_confidence IS NULL OR ai_confidence BETWEEN 0.0 AND 1.0),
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
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_logs_customer_timestamp ON moderation_logs(customer_id, timestamp DESC);
CREATE INDEX idx_logs_player ON moderation_logs(player_uuid, customer_id);
CREATE INDEX idx_logs_action ON moderation_logs(final_action, customer_id);
CREATE INDEX idx_logs_manual_review ON moderation_logs(manual_review_required, manual_review_status)
    WHERE manual_review_required = true;
CREATE INDEX idx_logs_timestamp ON moderation_logs(timestamp DESC);

-- Comments
COMMENT ON TABLE moderation_logs IS 'All moderation events - high volume table, consider partitioning in production';
COMMENT ON COLUMN moderation_logs.filtered_pre_llm IS 'True if caught by pre-filter (no LLM analysis performed)';
COMMENT ON COLUMN moderation_logs.player_context IS 'JSON object with recent messages, violation history, etc.';

-- ============================================================================
-- TABLE: player_history
-- Purpose: Aggregated player statistics for context
-- ============================================================================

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
    CHECK (total_violations >= 0)
);

-- Indexes
CREATE INDEX idx_player_history_lookup ON player_history(customer_id, player_uuid);
CREATE INDEX idx_player_history_name ON player_history(customer_id, player_name);

-- Comments
COMMENT ON TABLE player_history IS 'Aggregated player statistics for providing context to AI';
COMMENT ON COLUMN player_history.player_uuid IS 'Minecraft player UUID - unique identifier';

-- ============================================================================
-- TABLE: admin_users
-- Purpose: Dashboard users for customer accounts
-- ============================================================================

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
    role admin_role NOT NULL DEFAULT 'admin',

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_login_at TIMESTAMP,

    -- Constraints
    UNIQUE (customer_id, email)
);

-- Indexes
CREATE INDEX idx_admin_users_customer ON admin_users(customer_id);
CREATE INDEX idx_admin_users_email ON admin_users(email);

-- Comments
COMMENT ON TABLE admin_users IS 'Dashboard users with access to customer account';
COMMENT ON COLUMN admin_users.role IS 'owner=full access, admin=config+reviews, moderator=reviews only, viewer=read-only';

-- ============================================================================
-- TABLE: manual_reviews
-- Purpose: Queue for low-confidence moderation decisions
-- ============================================================================

CREATE TABLE manual_reviews (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Foreign Keys
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    log_id BIGINT NOT NULL REFERENCES moderation_logs(id) ON DELETE CASCADE,

    -- Review Status
    status review_status NOT NULL DEFAULT 'pending',

    -- Assignment
    assigned_to VARCHAR(255),  -- email of admin_user

    -- Review Data
    review_comments TEXT,
    custom_action VARCHAR(20),  -- If admin chose different action

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    reviewed_at TIMESTAMP
);

-- Indexes
CREATE INDEX idx_manual_reviews_customer ON manual_reviews(customer_id);
CREATE INDEX idx_manual_reviews_status ON manual_reviews(status, customer_id);
CREATE INDEX idx_manual_reviews_log ON manual_reviews(log_id);

-- Comments
COMMENT ON TABLE manual_reviews IS 'Queue for moderation decisions requiring human review';
COMMENT ON COLUMN manual_reviews.custom_action IS 'Action taken by reviewer if different from AI recommendation';

-- ============================================================================
-- TABLE: rag_embeddings
-- Purpose: Store vector embeddings for RAG knowledge base
-- ============================================================================

CREATE TABLE rag_embeddings (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- Content Identification
    content_type VARCHAR(50) NOT NULL,  -- 'guideline', 'scenario', 'rule', 'game_knowledge'
    content_id VARCHAR(100),             -- External ID (e.g., 'scenario_123')

    -- Content
    content_text TEXT NOT NULL,          -- Original text

    -- Vector Embedding (1536 dimensions for text-embedding-3-small)
    embedding vector(1536),

    -- Metadata
    metadata JSONB,                      -- Flexible metadata storage

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT true,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_rag_content_type ON rag_embeddings(content_type, is_active);
CREATE INDEX idx_rag_embedding_vector ON rag_embeddings USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);  -- IVFFlat index for fast vector search

-- Comments
COMMENT ON TABLE rag_embeddings IS 'Vector embeddings for RAG (Retrieval Augmented Generation) knowledge base';
COMMENT ON COLUMN rag_embeddings.embedding IS '1536-dimensional vector from OpenAI text-embedding-3-small';

-- ============================================================================
-- TRIGGERS
-- ============================================================================

-- Function to auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to tables with updated_at column
CREATE TRIGGER trg_customers_updated_at
    BEFORE UPDATE ON customers
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_customer_config_updated_at
    BEFORE UPDATE ON customer_config
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_usage_tracking_updated_at
    BEFORE UPDATE ON usage_tracking
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_player_history_updated_at
    BEFORE UPDATE ON player_history
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_rag_embeddings_updated_at
    BEFORE UPDATE ON rag_embeddings
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- DEFAULT DATA
-- ============================================================================

-- Create default customer config for new customers
CREATE OR REPLACE FUNCTION create_default_customer_config()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO customer_config (customer_id)
    VALUES (NEW.id);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_create_default_config
    AFTER INSERT ON customers
    FOR EACH ROW
    EXECUTE FUNCTION create_default_customer_config();

-- ============================================================================
-- GRANT PERMISSIONS
-- ============================================================================

-- Grant permissions to aimod user (application role)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO aimod;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO aimod;

-- ============================================================================
-- END OF SCHEMA
-- ============================================================================
