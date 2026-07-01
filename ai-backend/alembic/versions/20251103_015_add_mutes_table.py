"""Add mutes table for mute tracking

Revision ID: 20251103_015
Revises: 20251103_016
Create Date: 2025-11-03 12:00:00.000000

Adds mutes table for tracking active and historical player mutes:
- Temporary mutes with expiration
- Permanent mutes (NULL expiration)
- Per-server and global mutes
- Complete audit trail (who, when, why)
- Soft delete for history preservation

This migration is FULLY IDEMPOTENT and can be re-run safely.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251103_015'
down_revision = '20251103_016_add_performance_indexes'
branch_labels = None
depends_on = None


def upgrade():
    """Add mutes table."""

    print("=" * 80)
    print("MIGRATION 015: Add Mutes Table")
    print("=" * 80)

    # Create mutes table (idempotent)
    print("\n  Creating mutes table...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_name = 'mutes'
            ) THEN
                CREATE TABLE mutes (
                    id SERIAL PRIMARY KEY,
                    customer_id INTEGER NOT NULL,
                    server_id VARCHAR(255),
                    player_uuid VARCHAR(255) NOT NULL,
                    player_name VARCHAR(255) NOT NULL,
                    reason TEXT NOT NULL,
                    issued_by VARCHAR(255) NOT NULL DEFAULT 'system',
                    issued_at TIMESTAMP NOT NULL DEFAULT NOW(),
                    expires_at TIMESTAMP,
                    is_active BOOLEAN NOT NULL DEFAULT true,
                    unmuted_at TIMESTAMP,
                    unmuted_by VARCHAR(255),
                    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),

                    CONSTRAINT fk_mutes_customer
                        FOREIGN KEY (customer_id)
                        REFERENCES customers(id)
                        ON DELETE CASCADE
                );

                RAISE NOTICE 'Created mutes table';
            ELSE
                RAISE NOTICE 'mutes table already exists, skipping';
            END IF;
        END $$;
    """)
    print("  ✅ Created mutes table")

    # Create indexes (idempotent)
    print("\n  Creating indexes on mutes table...")

    # Index for checking if player is muted
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_mutes_player_active
        ON mutes (customer_id, player_uuid, is_active)
        WHERE is_active = true;
    """)
    print("  ✅ Created ix_mutes_player_active (partial index)")

    # Index for server-specific mutes
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_mutes_server_active
        ON mutes (customer_id, server_id, is_active)
        WHERE is_active = true AND server_id IS NOT NULL;
    """)
    print("  ✅ Created ix_mutes_server_active (partial index)")

    # Index for expiration cleanup queries
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_mutes_expires_at
        ON mutes (expires_at)
        WHERE is_active = true AND expires_at IS NOT NULL;
    """)
    print("  ✅ Created ix_mutes_expires_at (partial index)")

    # Index for customer mute history
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_mutes_customer_issued
        ON mutes (customer_id, issued_at DESC);
    """)
    print("  ✅ Created ix_mutes_customer_issued")

    print("\n" + "=" * 80)
    print("MIGRATION 015: ✅ Complete!")
    print("  • mutes table created")
    print("  • 4 performance indexes added")
    print("  • Ready for mute tracking implementation")
    print("=" * 80)


def downgrade():
    """Remove mutes table."""

    print("=" * 80)
    print("MIGRATION 015 DOWNGRADE: Removing Mutes Table")
    print("=" * 80)

    # Drop indexes first
    print("  Dropping mutes indexes...")
    op.execute("DROP INDEX IF EXISTS ix_mutes_player_active")
    op.execute("DROP INDEX IF EXISTS ix_mutes_server_active")
    op.execute("DROP INDEX IF EXISTS ix_mutes_expires_at")
    op.execute("DROP INDEX IF EXISTS ix_mutes_customer_issued")

    # Drop table
    print("  Dropping mutes table...")
    op.execute("DROP TABLE IF EXISTS mutes CASCADE")

    print("\n" + "=" * 80)
    print("MIGRATION 015 DOWNGRADE: ✅ Complete!")
    print("=" * 80)
