"""Add pending_actions table and action polling system

Revision ID: 20251103_017
Revises: 20251103_015
Create Date: 2025-11-03 16:00:00.000000

Adds pending_actions table for plugin action execution polling:
- Stores moderation actions (ban, kick, mute, etc.) waiting for plugin execution
- Supports multi-server architecture with server_fk_id
- Includes state machine: pending → claimed → executing → completed/failed
- Auto-retry logic with configurable max_retries
- Complete audit trail with action_execution_log table
- Priority-based action ordering
- Offline player handling support

This migration is FULLY IDEMPOTENT and can be re-run safely.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251103_017'
down_revision = '20251103_015'
branch_labels = None
depends_on = None


def upgrade():
    """Add pending_actions table and action polling system."""

    print("=" * 80)
    print("MIGRATION 017: Add Pending Actions Table")
    print("=" * 80)

    # Create pending_actions table (idempotent)
    print("\n  Creating pending_actions table...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_name = 'pending_actions'
            ) THEN
                CREATE TABLE pending_actions (
                    -- Primary Key
                    id BIGSERIAL PRIMARY KEY,

                    -- Ownership & Scope
                    customer_id INTEGER NOT NULL,
                    user_id INTEGER,
                    server_fk_id INTEGER,

                    -- Action Details
                    action_type VARCHAR(20) NOT NULL,
                    player_uuid VARCHAR(36) NOT NULL,
                    player_name VARCHAR(255),
                    reason TEXT NOT NULL,
                    duration VARCHAR(20),
                    expires_at TIMESTAMPTZ,
                    action_params JSONB DEFAULT '{}',

                    -- Lifecycle State Machine
                    status VARCHAR(20) NOT NULL DEFAULT 'pending',
                    claimed_by VARCHAR(255),
                    claimed_at TIMESTAMPTZ,
                    executed_at TIMESTAMPTZ,
                    acknowledged_at TIMESTAMPTZ,

                    -- Error Handling
                    retry_count INTEGER NOT NULL DEFAULT 0,
                    max_retries INTEGER NOT NULL DEFAULT 3,
                    last_error TEXT,

                    -- Metadata
                    created_by VARCHAR(255) NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    priority INTEGER NOT NULL DEFAULT 5,
                    source_type VARCHAR(50) NOT NULL DEFAULT 'manual_review',
                    source_id BIGINT,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

                    -- Constraints
                    CONSTRAINT fk_pending_actions_customer
                        FOREIGN KEY (customer_id)
                        REFERENCES customers(id)
                        ON DELETE CASCADE,

                    CONSTRAINT fk_pending_actions_user
                        FOREIGN KEY (user_id)
                        REFERENCES users(id)
                        ON DELETE CASCADE,

                    CONSTRAINT fk_pending_actions_server
                        FOREIGN KEY (server_fk_id)
                        REFERENCES servers(id)
                        ON DELETE CASCADE,

                    CONSTRAINT chk_action_type
                        CHECK (action_type IN ('ban', 'unban', 'kick', 'mute', 'unmute', 'warn')),

                    CONSTRAINT chk_status
                        CHECK (status IN ('pending', 'claimed', 'executing', 'completed', 'failed', 'expired'))
                );

                RAISE NOTICE 'Created pending_actions table';
            ELSE
                RAISE NOTICE 'pending_actions table already exists, skipping';
            END IF;
        END $$;
    """)
    print("  ✅ Created pending_actions table")

    # Create indexes on pending_actions (idempotent)
    print("\n  Creating indexes on pending_actions table...")

    # Primary polling index (partial index for performance)
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_pending_actions_polling
        ON pending_actions (status, customer_id, server_fk_id, priority DESC, created_at ASC)
        WHERE status IN ('pending', 'claimed');
    """)
    print("  ✅ Created idx_pending_actions_polling (partial index)")

    # Player lookup index
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_pending_actions_player
        ON pending_actions (player_uuid, customer_id, status);
    """)
    print("  ✅ Created idx_pending_actions_player")

    # Expiry cleanup index
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_pending_actions_expiry
        ON pending_actions (status, created_at)
        WHERE status = 'pending';
    """)
    print("  ✅ Created idx_pending_actions_expiry (partial index)")

    # Source tracking index
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_pending_actions_source
        ON pending_actions (source_type, source_id);
    """)
    print("  ✅ Created idx_pending_actions_source")

    # Customer status index
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_pending_actions_customer_status
        ON pending_actions (customer_id, status, created_at DESC);
    """)
    print("  ✅ Created idx_pending_actions_customer_status")

    # Create action_execution_log table (idempotent)
    print("\n  Creating action_execution_log table...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_name = 'action_execution_log'
            ) THEN
                CREATE TABLE action_execution_log (
                    id BIGSERIAL PRIMARY KEY,
                    action_id BIGINT NOT NULL,

                    -- Execution Details
                    status VARCHAR(20) NOT NULL,
                    server_identifier VARCHAR(255),

                    -- Timing
                    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    completed_at TIMESTAMPTZ,
                    duration_ms INTEGER,

                    -- Results
                    success BOOLEAN,
                    error_message TEXT,
                    error_code VARCHAR(50),
                    execution_context JSONB,

                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

                    CONSTRAINT fk_action_execution_log_action
                        FOREIGN KEY (action_id)
                        REFERENCES pending_actions(id)
                        ON DELETE CASCADE
                );

                RAISE NOTICE 'Created action_execution_log table';
            ELSE
                RAISE NOTICE 'action_execution_log table already exists, skipping';
            END IF;
        END $$;
    """)
    print("  ✅ Created action_execution_log table")

    # Create indexes on action_execution_log (idempotent)
    print("\n  Creating indexes on action_execution_log table...")

    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_action_execution_log_action
        ON action_execution_log (action_id, created_at DESC);
    """)
    print("  ✅ Created idx_action_execution_log_action")

    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_action_execution_log_server
        ON action_execution_log (server_identifier, created_at DESC);
    """)
    print("  ✅ Created idx_action_execution_log_server")

    print("\n" + "=" * 80)
    print("MIGRATION 017: ✅ Complete!")
    print("  • pending_actions table created")
    print("  • action_execution_log table created")
    print("  • 5 performance indexes on pending_actions")
    print("  • 2 performance indexes on action_execution_log")
    print("  • Ready for action polling implementation")
    print("=" * 80)


def downgrade():
    """Remove pending_actions tables."""

    print("=" * 80)
    print("MIGRATION 017 DOWNGRADE: Removing Pending Actions Tables")
    print("=" * 80)

    # Drop action_execution_log table and indexes
    print("  Dropping action_execution_log indexes...")
    op.execute("DROP INDEX IF EXISTS idx_action_execution_log_action")
    op.execute("DROP INDEX IF EXISTS idx_action_execution_log_server")

    print("  Dropping action_execution_log table...")
    op.execute("DROP TABLE IF EXISTS action_execution_log CASCADE")

    # Drop pending_actions table and indexes
    print("  Dropping pending_actions indexes...")
    op.execute("DROP INDEX IF EXISTS idx_pending_actions_polling")
    op.execute("DROP INDEX IF EXISTS idx_pending_actions_player")
    op.execute("DROP INDEX IF EXISTS idx_pending_actions_expiry")
    op.execute("DROP INDEX IF EXISTS idx_pending_actions_source")
    op.execute("DROP INDEX IF EXISTS idx_pending_actions_customer_status")

    print("  Dropping pending_actions table...")
    op.execute("DROP TABLE IF EXISTS pending_actions CASCADE")

    print("\n" + "=" * 80)
    print("MIGRATION 017 DOWNGRADE: ✅ Complete!")
    print("=" * 80)
