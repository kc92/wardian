"""Cleanup remaining NULL values created after migration 008

Revision ID: 20251029_009
Revises: 20251029_008
Create Date: 2025-10-29 22:00:00.000000

Bug: Players created between migration 008 and the crud.py fix still have NULL counters.
This migration cleans up any remaining NULLs.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251029_009'
down_revision = '20251029_008'
branch_labels = None
depends_on = None


def upgrade():
    """Update any remaining NULL counter values."""

    print("=" * 80)
    print("MIGRATION 009: Cleanup remaining NULLs")
    print("=" * 80)

    conn = op.get_bind()

    # Update any NULL counter values
    conn.execute(sa.text("""
        UPDATE player_history
        SET
            warnings_count = COALESCE(warnings_count, 0),
            mutes_count = COALESCE(mutes_count, 0),
            kicks_count = COALESCE(kicks_count, 0),
            bans_count = COALESCE(bans_count, 0)
        WHERE
            warnings_count IS NULL OR
            mutes_count IS NULL OR
            kicks_count IS NULL OR
            bans_count IS NULL
    """))

    result = conn.execute(sa.text("SELECT COUNT(*) FROM player_history"))
    count = result.fetchone()[0]

    print(f"  ✅ Cleaned up {count} player_history records")
    print("=" * 80)


def downgrade():
    pass
