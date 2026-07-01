"""Idempotent schema fix - handles partial application safely

Revision ID: 20251029_007
Revises: 20251027_005
Create Date: 2025-10-29 02:15:00.000000

This migration safely fixes remaining schema issues using raw SQL with existence checks.
Safe to run even if previous migration partially applied.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251029_007'
down_revision = '20251027_005'
branch_labels = None
depends_on = None


def upgrade():
    """Idempotent schema fixes using raw SQL."""

    print("=" * 80)
    print("MIGRATION 007: Idempotent Schema Fix")
    print("=" * 80)

    # Get database connection
    conn = op.get_bind()

    # ============================================================================
    # Part 1: Fix player_history table (idempotent)
    # ============================================================================

    print("\n[1/3] Checking player_history table...")

    # Check if violations_count column exists (old name)
    result = conn.execute(sa.text("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = 'player_history'
        AND column_name = 'violations_count'
    """))
    has_violations_count = result.fetchone() is not None

    if has_violations_count:
        print("  - Renaming violations_count -> total_violations")
        conn.execute(sa.text("""
            ALTER TABLE player_history
            RENAME COLUMN violations_count TO total_violations
        """))
        print("  ✅ Column renamed")
    else:
        print("  - total_violations column already exists (skip rename)")

    # Check if risk_score column exists
    result = conn.execute(sa.text("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = 'player_history'
        AND column_name = 'risk_score'
    """))
    has_risk_score = result.fetchone() is not None

    if has_risk_score:
        print("  - Dropping risk_score column")
        conn.execute(sa.text("ALTER TABLE player_history DROP COLUMN risk_score"))
        print("  ✅ Column dropped")
    else:
        print("  - risk_score column already removed (skip)")

    # Drop risk_score index if exists
    result = conn.execute(sa.text("""
        SELECT indexname
        FROM pg_indexes
        WHERE tablename = 'player_history'
        AND indexname = 'idx_player_history_risk'
    """))
    has_risk_index = result.fetchone() is not None

    if has_risk_index:
        print("  - Dropping idx_player_history_risk index")
        conn.execute(sa.text("DROP INDEX IF EXISTS idx_player_history_risk"))
        print("  ✅ Index dropped")
    else:
        print("  - Risk index already removed (skip)")

    print("  ✅ player_history table verified")

    # ============================================================================
    # Part 2: Create usage_tracking table (idempotent)
    # ============================================================================

    print("\n[2/3] Checking usage_tracking table...")

    # Check if usage_tracking table exists
    result = conn.execute(sa.text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_name = 'usage_tracking'
    """))
    has_usage_tracking = result.fetchone() is not None

    if not has_usage_tracking:
        print("  - Creating usage_tracking table")
        conn.execute(sa.text("""
            CREATE TABLE usage_tracking (
                id SERIAL PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                period VARCHAR(7) NOT NULL,
                messages_analyzed INTEGER NOT NULL DEFAULT 0,
                messages_filtered_pre_llm INTEGER NOT NULL DEFAULT 0,
                llm_calls INTEGER NOT NULL DEFAULT 0,
                total_cost_usd NUMERIC(10, 4) NOT NULL DEFAULT 0.0000,
                created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
                updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),

                CONSTRAINT fk_usage_customer FOREIGN KEY (customer_id)
                    REFERENCES customers (id) ON DELETE CASCADE,
                CONSTRAINT chk_messages_analyzed_non_negative CHECK (messages_analyzed >= 0),
                CONSTRAINT chk_llm_calls_non_negative CHECK (llm_calls >= 0),
                CONSTRAINT chk_cost_non_negative CHECK (total_cost_usd >= 0),
                CONSTRAINT uq_usage_customer_period UNIQUE (customer_id, period)
            )
        """))
        print("  ✅ Table created")

        # Create indexes
        print("  - Creating indexes")
        conn.execute(sa.text("""
            CREATE INDEX idx_usage_customer_period ON usage_tracking (customer_id, period)
        """))
        conn.execute(sa.text("""
            CREATE INDEX idx_usage_period ON usage_tracking (period)
        """))
        print("  ✅ Indexes created")

    else:
        print("  - usage_tracking table already exists (skip creation)")

    # ============================================================================
    # Part 3: Seed usage_tracking for existing customers (idempotent)
    # ============================================================================

    print("\n[3/3] Seeding usage_tracking for existing customers...")

    conn.execute(sa.text("""
        INSERT INTO usage_tracking (customer_id, period, messages_analyzed, messages_filtered_pre_llm, llm_calls, total_cost_usd)
        SELECT
            id,
            to_char(CURRENT_DATE, 'YYYY-MM'),
            0,
            0,
            0,
            0.0000
        FROM customers
        WHERE id NOT IN (
            SELECT customer_id
            FROM usage_tracking
            WHERE period = to_char(CURRENT_DATE, 'YYYY-MM')
        )
    """))

    print("  ✅ Seeded usage tracking")

    print("\n" + "=" * 80)
    print("✅ MIGRATION 007 COMPLETED SUCCESSFULLY")
    print("=" * 80)


def downgrade():
    """This migration is designed to be idempotent, downgrade not fully supported."""
    print("Downgrade not recommended - migration 007 is designed to fix broken state")
    pass
