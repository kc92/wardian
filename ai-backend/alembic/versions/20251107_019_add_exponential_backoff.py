"""Add exponential backoff for action retries

Revision ID: 20251107_019
Revises: 20251104_018
Create Date: 2025-11-07 12:00:00.000000

Adds next_retry_at column to pending_actions table to support
exponential backoff retry logic. This prevents retry storms and
provides better resource utilization.

Retry delays:
- 1st retry: 2 seconds
- 2nd retry: 4 seconds
- 3rd retry: 8 seconds
- With ±20% jitter to prevent thundering herd

This migration is FULLY IDEMPOTENT and can be re-run safely.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251107_019'
down_revision = '20251104_018'
branch_labels = None
depends_on = None


def upgrade():
    """Add next_retry_at column for exponential backoff."""

    print("=" * 80)
    print("MIGRATION 019: Add Exponential Backoff for Action Retries")
    print("=" * 80)

    # Add next_retry_at column
    print("\n  Adding next_retry_at column to pending_actions...")
    op.execute("""
        ALTER TABLE pending_actions
        ADD COLUMN IF NOT EXISTS next_retry_at TIMESTAMPTZ;
    """)
    print("  ✅ Added next_retry_at column")

    # Create index for efficient retry scheduling queries
    print("\n  Creating index on next_retry_at...")
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_pending_actions_next_retry
        ON pending_actions (next_retry_at)
        WHERE status = 'pending' AND next_retry_at IS NOT NULL;
    """)
    print("  ✅ Created ix_pending_actions_next_retry (partial index)")

    # Update existing pending actions with immediate retry
    print("\n  Updating existing pending actions...")
    op.execute("""
        UPDATE pending_actions
        SET next_retry_at = CURRENT_TIMESTAMP
        WHERE status = 'pending' AND next_retry_at IS NULL AND retry_count > 0;
    """)
    print("  ✅ Updated existing pending actions")

    print("\n" + "=" * 80)
    print("MIGRATION 019: ✅ Complete!")
    print("  • next_retry_at column added")
    print("  • Partial index created for retry scheduling")
    print("  • Exponential backoff ready to use")
    print("=" * 80)


def downgrade():
    """Remove next_retry_at column."""

    print("=" * 80)
    print("MIGRATION 019 DOWNGRADE: Removing Exponential Backoff")
    print("=" * 80)

    # Drop index
    print("  Dropping ix_pending_actions_next_retry...")
    op.execute("DROP INDEX IF EXISTS ix_pending_actions_next_retry")

    # Drop column
    print("  Dropping next_retry_at column...")
    op.execute("""
        ALTER TABLE pending_actions
        DROP COLUMN IF EXISTS next_retry_at;
    """)

    print("\n" + "=" * 80)
    print("MIGRATION 019 DOWNGRADE: ✅ Complete!")
    print("=" * 80)
