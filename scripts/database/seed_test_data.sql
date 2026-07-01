-- AI Game Moderator - Test Data Seed
-- Version: 1.0.0
-- Created: 2025-10-24
-- Purpose: Insert test data for development and testing

-- ============================================================================
-- TEST CUSTOMERS
-- ============================================================================

-- Test Customer 1: Starter Tier (Active)
INSERT INTO customers (id, email, tier, tier_limit_messages, status, stripe_customer_id, created_at, updated_at)
VALUES (
    1,
    'test@example.com',
    'starter',
    10000,
    'active',
    'cus_test_starter_001',
    NOW(),
    NOW()
);

-- Test Customer 2: Growth Tier (Active)
INSERT INTO customers (id, email, tier, tier_limit_messages, status, stripe_customer_id, created_at, updated_at)
VALUES (
    2,
    'growth@example.com',
    'growth',
    50000,
    'active',
    'cus_test_growth_002',
    NOW(),
    NOW()
);

-- Test Customer 3: Enterprise Tier (Active)
INSERT INTO customers (id, email, tier, tier_limit_messages, status, stripe_customer_id, created_at, updated_at)
VALUES (
    3,
    'enterprise@example.com',
    'enterprise',
    999999,
    'active',
    'cus_test_enterprise_003',
    NOW(),
    NOW()
);

-- Reset sequence for customers
SELECT setval('customers_id_seq', 3, true);

-- ============================================================================
-- TEST API KEYS
-- ============================================================================
-- Note: These are bcrypt hashes of test API keys
-- The plaintext keys are documented below for testing purposes
--
-- Customer 1 API Key: sk_test_starter_key_12345678901234567890
--   Hash: $2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzE8kHaXwG
--
-- Customer 2 API Key: sk_test_growth_key_98765432109876543210
--   Hash: $2b$12$EXROn55P9FfJmCpmZCr7LunR2tQQWKFNdD8jY8yWwMKvPgLQv6bFS
--
-- Customer 3 API Key: sk_test_enterprise_key_abcdefghij1234567890
--   Hash: $2b$12$K5vJ3F8H7XqU9LpE8mVQZOYRGZk6tWZF6kN4qVGxZJtZKQxCf7Xt2
-- ============================================================================

-- API Key for Customer 1 (Starter)
INSERT INTO api_keys (customer_id, key_hash, key_prefix, name, description, is_active, created_at)
VALUES (
    1,
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzE8kHaXwG',
    'sk_test_starter',
    'Test Starter Key',
    'API key for starter tier testing',
    true,
    NOW()
);

-- API Key for Customer 2 (Growth) - Primary
INSERT INTO api_keys (customer_id, key_hash, key_prefix, name, description, is_active, created_at)
VALUES (
    2,
    '$2b$12$EXROn55P9FfJmCpmZCr7LunR2tQQWKFNdD8jY8yWwMKvPgLQv6bFS',
    'sk_test_growth',
    'Test Growth Key',
    'Primary API key for growth tier testing',
    true,
    NOW()
);

-- API Key for Customer 2 (Growth) - Secondary (inactive)
INSERT INTO api_keys (customer_id, key_hash, key_prefix, name, description, is_active, created_at)
VALUES (
    2,
    '$2b$12$AbCdEfGhIjKlMnOpQrStUvWxYz1234567890AbCdEfGhIjKl',
    'sk_test_growth2',
    'Old Growth Key',
    'Deprecated API key for testing inactive keys',
    false,
    NOW() - INTERVAL '30 days'
);

-- API Key for Customer 3 (Enterprise)
INSERT INTO api_keys (customer_id, key_hash, key_prefix, name, description, is_active, created_at)
VALUES (
    3,
    '$2b$12$K5vJ3F8H7XqU9LpE8mVQZOYRGZk6tWZF6kN4qVGxZJtZKQxCf7Xt2',
    'sk_test_enterp',
    'Test Enterprise Key',
    'API key for enterprise tier testing',
    true,
    NOW()
);

-- ============================================================================
-- CUSTOMER CONFIGURATIONS
-- ============================================================================
-- Note: customer_config is auto-created by trigger, but we'll update with custom settings

-- Update Customer 1 Config (Starter - Conservative)
UPDATE customer_config
SET
    automation_level = 'alert_only',
    server_rules = E'1. Be respectful to all players\n2. No harassment or bullying\n3. No spam or excessive caps\n4. Keep language family-friendly',
    custom_blocked_words = '["discord.gg", "free.robux", "ip.grabber"]'::jsonb,
    notification_settings = '{"notify_admins_on_action": true, "notify_admins_on_review": true, "daily_summary_email": true, "email": "test@example.com"}'::jsonb,
    confidence_threshold = 0.80,
    pre_filter_config = '{"enabled": true, "block_urls": true, "block_spam": true, "max_caps_percentage": 60}'::jsonb,
    escalation_enabled = true,
    updated_at = NOW()
WHERE customer_id = 1;

-- Update Customer 2 Config (Growth - Balanced)
UPDATE customer_config
SET
    automation_level = 'auto_warn',
    server_rules = E'1. Respect all players\n2. No hate speech or discrimination\n3. No advertising or spam\n4. PvP trash talk is OK but don''t be toxic',
    custom_blocked_words = '["hack client", "cheat download", "discord nitro free"]'::jsonb,
    notification_settings = '{"notify_admins_on_action": false, "notify_admins_on_review": true, "daily_summary_email": true, "email": "growth@example.com"}'::jsonb,
    confidence_threshold = 0.70,
    pre_filter_config = '{"enabled": true, "block_urls": true, "block_spam": true, "max_caps_percentage": 70}'::jsonb,
    escalation_enabled = true,
    updated_at = NOW()
WHERE customer_id = 2;

-- Update Customer 3 Config (Enterprise - Aggressive)
UPDATE customer_config
SET
    automation_level = 'full_auto',
    server_rules = E'1. Zero tolerance for toxicity\n2. No discrimination of any kind\n3. Keep chat clean and friendly\n4. Three strikes and you''re banned\n5. Moderators have final say',
    custom_blocked_words = '[]'::jsonb,
    notification_settings = '{"notify_admins_on_action": false, "notify_admins_on_review": true, "daily_summary_email": false, "email": "enterprise@example.com"}'::jsonb,
    confidence_threshold = 0.65,
    pre_filter_config = '{"enabled": true, "block_urls": true, "block_spam": true, "max_caps_percentage": 80}'::jsonb,
    escalation_enabled = true,
    updated_at = NOW()
WHERE customer_id = 3;

-- ============================================================================
-- USAGE TRACKING (Current Month)
-- ============================================================================

-- Get current period in YYYY-MM format
DO $$
DECLARE
    current_period VARCHAR(7);
BEGIN
    current_period := TO_CHAR(NOW(), 'YYYY-MM');

    -- Customer 1 usage (starter)
    INSERT INTO usage_tracking (customer_id, period, messages_analyzed, messages_filtered_pre_llm, llm_calls, total_cost_usd)
    VALUES (1, current_period, 1250, 320, 930, 0.0186);

    -- Customer 2 usage (growth)
    INSERT INTO usage_tracking (customer_id, period, messages_analyzed, messages_filtered_pre_llm, llm_calls, total_cost_usd)
    VALUES (2, current_period, 15680, 4200, 11480, 0.2296);

    -- Customer 3 usage (enterprise)
    INSERT INTO usage_tracking (customer_id, period, messages_analyzed, messages_filtered_pre_llm, llm_calls, total_cost_usd)
    VALUES (3, current_period, 89340, 25100, 64240, 1.2848);
END $$;

-- ============================================================================
-- ADMIN USERS
-- ============================================================================
-- Note: Password hashes are bcrypt($2b$12$) of "password123" for testing
-- DO NOT use these in production!
-- Plaintext password: password123
-- Hash: $2b$12$KIXqGWxQftB3QXlYN2pTnO.sZxBjJZXqQJ5XJCQYZKZp1p3EzP4AW

-- Admin for Customer 1
INSERT INTO admin_users (customer_id, email, password_hash, name, role, is_active, created_at)
VALUES (
    1,
    'admin@example.com',
    '$2b$12$KIXqGWxQftB3QXlYN2pTnO.sZxBjJZXqQJ5XJCQYZKZp1p3EzP4AW',
    'Test Admin',
    'owner',
    true,
    NOW()
);

-- Admin for Customer 2 (Owner)
INSERT INTO admin_users (customer_id, email, password_hash, name, role, is_active, created_at)
VALUES (
    2,
    'owner@growth.com',
    '$2b$12$KIXqGWxQftB3QXlYN2pTnO.sZxBjJZXqQJ5XJCQYZKZp1p3EzP4AW',
    'Growth Owner',
    'owner',
    true,
    NOW()
);

-- Admin for Customer 2 (Moderator)
INSERT INTO admin_users (customer_id, email, password_hash, name, role, is_active, created_at)
VALUES (
    2,
    'moderator@growth.com',
    '$2b$12$KIXqGWxQftB3QXlYN2pTnO.sZxBjJZXqQJ5XJCQYZKZp1p3EzP4AW',
    'Growth Moderator',
    'moderator',
    true,
    NOW()
);

-- Admin for Customer 3
INSERT INTO admin_users (customer_id, email, password_hash, name, role, is_active, created_at)
VALUES (
    3,
    'admin@enterprise.com',
    '$2b$12$KIXqGWxQftB3QXlYN2pTnO.sZxBjJZXqQJ5XJCQYZKZp1p3EzP4AW',
    'Enterprise Admin',
    'owner',
    true,
    NOW()
);

-- ============================================================================
-- SAMPLE MODERATION LOGS
-- ============================================================================

-- Sample log 1: Clean message (Customer 1)
INSERT INTO moderation_logs (
    customer_id, player_uuid, player_name, message, timestamp,
    ai_category, ai_severity, ai_confidence, ai_reasoning,
    recommended_action, final_action, filtered_pre_llm, llm_cost_usd, processing_time_ms,
    player_context, manual_review_required
)
VALUES (
    1,
    '550e8400-e29b-41d4-a716-446655440000',
    'TestPlayer1',
    'hey everyone, how is everyone doing?',
    NOW() - INTERVAL '1 hour',
    'clean',
    1,
    0.95,
    'Friendly greeting, no violations detected',
    'none',
    'none',
    false,
    0.00002,
    45,
    '{"recent_messages": [], "violations_count": 0, "warnings_count": 0}'::jsonb,
    false
);

-- Sample log 2: Spam detected (Customer 2)
INSERT INTO moderation_logs (
    customer_id, player_uuid, player_name, message, timestamp,
    ai_category, ai_severity, ai_confidence, ai_reasoning,
    recommended_action, final_action, filtered_pre_llm, llm_cost_usd, processing_time_ms,
    player_context, manual_review_required
)
VALUES (
    2,
    '6ba7b810-9dad-11d1-80b4-00c04fd430c8',
    'SpammerDude',
    'FREE DIAMONDS!!! FREE DIAMONDS!!! JOIN MY SERVER!!!',
    NOW() - INTERVAL '30 minutes',
    'spam',
    7,
    0.92,
    'Excessive caps and spam pattern detected. Likely advertising.',
    'mute',
    'warn',
    false,
    0.00003,
    52,
    '{"recent_messages": ["hey guys", "check this out"], "violations_count": 1, "warnings_count": 1}'::jsonb,
    false
);

-- Sample log 3: Toxic language (Customer 3)
INSERT INTO moderation_logs (
    customer_id, player_uuid, player_name, message, timestamp,
    ai_category, ai_severity, ai_confidence, ai_reasoning,
    recommended_action, final_action, filtered_pre_llm, llm_cost_usd, processing_time_ms,
    player_context, manual_review_required
)
VALUES (
    3,
    '6ba7b811-9dad-11d1-80b4-00c04fd430c9',
    'ToxicPlayer',
    'you are trash, uninstall the game noob',
    NOW() - INTERVAL '15 minutes',
    'harassment',
    6,
    0.85,
    'Personal attack and harassment detected. Aggressive language targeting specific player.',
    'warn',
    'warn',
    false,
    0.00003,
    48,
    '{"recent_messages": ["gg", "easy win"], "violations_count": 2, "warnings_count": 1, "mutes_count": 0}'::jsonb,
    false
);

-- Sample log 4: Borderline case requiring manual review (Customer 2)
INSERT INTO moderation_logs (
    customer_id, player_uuid, player_name, message, timestamp,
    ai_category, ai_severity, ai_confidence, ai_reasoning,
    recommended_action, final_action, filtered_pre_llm, llm_cost_usd, processing_time_ms,
    player_context, manual_review_required, manual_review_status
)
VALUES (
    2,
    '6ba7b812-9dad-11d1-80b4-00c04fd430ca',
    'EdgeCase',
    'this game is so gay, like seriously broken',
    NOW() - INTERVAL '10 minutes',
    'potentially_offensive',
    5,
    0.62,
    'Use of "gay" as negative descriptor. Context unclear - could be discriminatory language or casual slang.',
    'warn',
    'none',
    false,
    0.00003,
    55,
    '{"recent_messages": ["this lag is insane", "cant even play"], "violations_count": 0, "warnings_count": 0}'::jsonb,
    true,
    'pending'
);

-- ============================================================================
-- PLAYER HISTORY
-- ============================================================================

-- Player history will be auto-created by trigger, but let's add some historical data

INSERT INTO player_history (customer_id, player_uuid, player_name, total_messages, total_violations, warnings_count, mutes_count, kicks_count, bans_count, first_seen, last_seen)
VALUES
    (1, '550e8400-e29b-41d4-a716-446655440000', 'TestPlayer1', 156, 0, 0, 0, 0, 0, NOW() - INTERVAL '7 days', NOW() - INTERVAL '1 hour'),
    (2, '6ba7b810-9dad-11d1-80b4-00c04fd430c8', 'SpammerDude', 89, 3, 2, 1, 0, 0, NOW() - INTERVAL '3 days', NOW() - INTERVAL '30 minutes'),
    (3, '6ba7b811-9dad-11d1-80b4-00c04fd430c9', 'ToxicPlayer', 234, 8, 5, 2, 1, 0, NOW() - INTERVAL '14 days', NOW() - INTERVAL '15 minutes'),
    (2, '6ba7b812-9dad-11d1-80b4-00c04fd430ca', 'EdgeCase', 45, 1, 0, 0, 0, 0, NOW() - INTERVAL '2 days', NOW() - INTERVAL '10 minutes');

-- ============================================================================
-- MANUAL REVIEWS
-- ============================================================================

-- Create manual review for the borderline case
INSERT INTO manual_reviews (customer_id, log_id, status, assigned_to, created_at)
VALUES (
    2,
    (SELECT id FROM moderation_logs WHERE player_name = 'EdgeCase' LIMIT 1),
    'pending',
    'moderator@growth.com',
    NOW() - INTERVAL '10 minutes'
);

-- ============================================================================
-- SUMMARY OF TEST DATA
-- ============================================================================

-- Display summary
DO $$
BEGIN
    RAISE NOTICE '';
    RAISE NOTICE '========================================';
    RAISE NOTICE 'TEST DATA SEED COMPLETED';
    RAISE NOTICE '========================================';
    RAISE NOTICE '';
    RAISE NOTICE 'TEST API KEYS (for development only):';
    RAISE NOTICE '  Customer 1 (Starter):    sk_test_starter_key_12345678901234567890';
    RAISE NOTICE '  Customer 2 (Growth):     sk_test_growth_key_98765432109876543210';
    RAISE NOTICE '  Customer 3 (Enterprise): sk_test_enterprise_key_abcdefghij1234567890';
    RAISE NOTICE '';
    RAISE NOTICE 'TEST DASHBOARD CREDENTIALS:';
    RAISE NOTICE '  Username: admin@example.com (or any admin email above)';
    RAISE NOTICE '  Password: password123';
    RAISE NOTICE '';
    RAISE NOTICE 'WARNING: These are test credentials for development only!';
    RAISE NOTICE '         NEVER use these in production!';
    RAISE NOTICE '========================================';
    RAISE NOTICE '';
END $$;
