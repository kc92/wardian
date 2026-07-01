"""Add performance indexes for frequently queried columns

Revision ID: 20251103_016
Revises: 20251103_014
Create Date: 2025-11-03 11:00:00.000000

Adds performance indexes on frequently queried columns to improve
query performance as data grows:
1. moderation_logs.timestamp - for date range filtering
2. moderation_logs.manual_review_status - for review queue queries
3. player_history.total_violations - for player escalation logic
4. api_keys.last_used_at - for usage analytics

This migration is FULLY IDEMPOTENT and can be re-run safely.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251103_016_add_performance_indexes'
down_revision = '20251103_014'
branch_labels = None
depends_on = None


def upgrade():
    """Add performance indexes."""

    print("=" * 80)
    print("MIGRATION 016: Add Performance Indexes")
    print("=" * 80)

    # 1. Index on moderation_logs.timestamp (for date range queries)
    print("\n  Creating index on moderation_logs.timestamp...")
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_moderation_logs_timestamp
        ON moderation_logs (timestamp DESC);
    """)
    print("  ✅ Created ix_moderation_logs_timestamp")

    # 2. Index on moderation_logs.manual_review_status (for review queue)
    print("\n  Creating index on moderation_logs.manual_review_status...")
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_moderation_logs_review_status
        ON moderation_logs (manual_review_status)
        WHERE manual_review_status IN ('pending', 'in_progress');
    """)
    print("  ✅ Created ix_moderation_logs_review_status (partial index)")

    # 3. Index on player_history.total_violations (for escalation logic)
    print("\n  Creating index on player_history.total_violations...")
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_player_history_violations
        ON player_history (total_violations DESC);
    """)
    print("  ✅ Created ix_player_history_violations")

    # 4. Index on api_keys.last_used_at (for usage analytics)
    print("\n  Creating index on api_keys.last_used_at...")
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_api_keys_last_used
        ON api_keys (last_used_at DESC NULLS LAST)
        WHERE is_active = true;
    """)
    print("  ✅ Created ix_api_keys_last_used (partial index)")

    # 5. Composite index on moderation_logs for common queries
    print("\n  Creating composite index on moderation_logs...")
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_moderation_logs_customer_timestamp
        ON moderation_logs (customer_id, timestamp DESC);
    """)
    print("  ✅ Created ix_moderation_logs_customer_timestamp")

    # 6. Composite index on moderation_logs for server-filtered queries
    print("\n  Creating composite index on moderation_logs (server + timestamp)...")
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_moderation_logs_server_timestamp
        ON moderation_logs (server_fk_id, timestamp DESC)
        WHERE server_fk_id IS NOT NULL;
    """)
    print("  ✅ Created ix_moderation_logs_server_timestamp (partial index)")

    print("\n" + "=" * 80)
    print("MIGRATION 016: ✅ Complete!")
    print("  • 6 performance indexes created")
    print("  • Partial indexes for optimal performance")
    print("  • Query performance significantly improved")
    print("=" * 80)


def downgrade():
    """Remove performance indexes."""

    print("=" * 80)
    print("MIGRATION 016 DOWNGRADE: Removing Performance Indexes")
    print("=" * 80)

    # Drop all indexes
    print("  Dropping ix_moderation_logs_timestamp...")
    op.execute("DROP INDEX IF EXISTS ix_moderation_logs_timestamp")

    print("  Dropping ix_moderation_logs_review_status...")
    op.execute("DROP INDEX IF EXISTS ix_moderation_logs_review_status")

    print("  Dropping ix_player_history_violations...")
    op.execute("DROP INDEX IF EXISTS ix_player_history_violations")

    print("  Dropping ix_api_keys_last_used...")
    op.execute("DROP INDEX IF EXISTS ix_api_keys_last_used")

    print("  Dropping ix_moderation_logs_customer_timestamp...")
    op.execute("DROP INDEX IF EXISTS ix_moderation_logs_customer_timestamp")

    print("  Dropping ix_moderation_logs_server_timestamp...")
    op.execute("DROP INDEX IF EXISTS ix_moderation_logs_server_timestamp")

    print("\n" + "=" * 80)
    print("MIGRATION 016 DOWNGRADE: ✅ Complete!")
    print("=" * 80)
