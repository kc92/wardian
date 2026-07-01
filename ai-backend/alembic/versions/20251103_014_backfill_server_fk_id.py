"""Backfill server_fk_id for existing data

Revision ID: 20251103_014
Revises: 20251102_013
Create Date: 2025-11-03 10:00:00.000000

Backfills server_fk_id relationships for existing moderation_logs,
player_history, and manual_reviews by:
1. Creating default servers for users who have API keys but no servers
2. Linking existing logs to user's first (or only) server
3. Ensuring all historical data is properly associated with servers

This migration is FULLY IDEMPOTENT and can be re-run safely.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251103_014'
down_revision = '20251102_013'
branch_labels = None
depends_on = None


def upgrade():
    """Backfill server_fk_id for existing data."""

    print("=" * 80)
    print("MIGRATION 014: Backfill server_fk_id for Existing Data")
    print("=" * 80)

    # Step 1: Create default servers for all users who have API keys but no servers
    print("\n  Step 1: Creating default servers for users without servers...")
    op.execute("""
        -- Create a default server for each user who has API keys but no servers
        INSERT INTO servers (user_id, name, game_type, status, created_at, updated_at)
        SELECT DISTINCT
            u.id as user_id,
            'Default Server' as name,
            'minecraft'::game_type as game_type,
            'unknown'::server_status as status,
            NOW() as created_at,
            NOW() as updated_at
        FROM users u
        WHERE EXISTS (
            -- User has at least one API key
            SELECT 1 FROM api_keys ak WHERE ak.user_id = u.id AND ak.is_active = true
        )
        AND NOT EXISTS (
            -- User doesn't have any servers yet
            SELECT 1 FROM servers s WHERE s.user_id = u.id
        )
        ON CONFLICT DO NOTHING;
    """)

    # Count how many were created
    result = op.get_bind().execute(sa.text("""
        SELECT COUNT(*) FROM servers WHERE name = 'Default Server'
    """))
    default_count = result.scalar()
    print(f"  ✅ Created/found {default_count} default servers")

    # Step 2: Update moderation_logs to link to user's first server
    print("\n  Step 2: Updating moderation_logs.server_fk_id...")
    op.execute("""
        -- Link moderation logs to user's first server via customer → user → server
        WITH user_first_server AS (
            -- Get each user's first (oldest) server
            SELECT DISTINCT ON (u.id)
                u.id as user_id,
                s.id as server_id
            FROM users u
            JOIN servers s ON s.user_id = u.id
            ORDER BY u.id, s.created_at, s.id
        ),
        customer_user_mapping AS (
            -- Map customers to users via api_keys
            SELECT DISTINCT
                c.id as customer_id,
                ak.user_id
            FROM customers c
            JOIN api_keys ak ON (
                ak.customer_id = c.id
                AND ak.user_id IS NOT NULL
                AND ak.is_active = true
            )
        )
        UPDATE moderation_logs ml
        SET server_fk_id = ufs.server_id
        FROM customer_user_mapping cum
        JOIN user_first_server ufs ON ufs.user_id = cum.user_id
        WHERE ml.customer_id = cum.customer_id
          AND ml.server_fk_id IS NULL;
    """)

    # Count how many were updated
    result = op.get_bind().execute(sa.text("""
        SELECT COUNT(*) FROM moderation_logs WHERE server_fk_id IS NOT NULL
    """))
    logs_count = result.scalar()
    print(f"  ✅ Updated {logs_count} moderation_logs with server_fk_id")

    # Step 3: Update player_history to link to user's first server
    print("\n  Step 3: Updating player_history.server_fk_id...")
    op.execute("""
        -- Link player history to user's first server
        WITH user_first_server AS (
            SELECT DISTINCT ON (u.id)
                u.id as user_id,
                s.id as server_id
            FROM users u
            JOIN servers s ON s.user_id = u.id
            ORDER BY u.id, s.created_at, s.id
        ),
        customer_user_mapping AS (
            SELECT DISTINCT
                c.id as customer_id,
                ak.user_id
            FROM customers c
            JOIN api_keys ak ON (
                ak.customer_id = c.id
                AND ak.user_id IS NOT NULL
                AND ak.is_active = true
            )
        )
        UPDATE player_history ph
        SET server_fk_id = ufs.server_id
        FROM customer_user_mapping cum
        JOIN user_first_server ufs ON ufs.user_id = cum.user_id
        WHERE ph.customer_id = cum.customer_id
          AND ph.server_fk_id IS NULL;
    """)

    # Count how many were updated
    result = op.get_bind().execute(sa.text("""
        SELECT COUNT(*) FROM player_history WHERE server_fk_id IS NOT NULL
    """))
    players_count = result.scalar()
    print(f"  ✅ Updated {players_count} player_history records with server_fk_id")

    # Step 4: Update manual_reviews to link to user's first server
    print("\n  Step 4: Updating manual_reviews.server_fk_id...")
    op.execute("""
        -- Link manual reviews to user's first server
        WITH user_first_server AS (
            SELECT DISTINCT ON (u.id)
                u.id as user_id,
                s.id as server_id
            FROM users u
            JOIN servers s ON s.user_id = u.id
            ORDER BY u.id, s.created_at, s.id
        ),
        customer_user_mapping AS (
            SELECT DISTINCT
                c.id as customer_id,
                ak.user_id
            FROM customers c
            JOIN api_keys ak ON (
                ak.customer_id = c.id
                AND ak.user_id IS NOT NULL
                AND ak.is_active = true
            )
        )
        UPDATE manual_reviews mr
        SET server_fk_id = ufs.server_id
        FROM moderation_logs ml
        JOIN customer_user_mapping cum ON cum.customer_id = ml.customer_id
        JOIN user_first_server ufs ON ufs.user_id = cum.user_id
        WHERE mr.moderation_log_id = ml.id
          AND mr.server_fk_id IS NULL;
    """)

    # Count how many were updated
    result = op.get_bind().execute(sa.text("""
        SELECT COUNT(*) FROM manual_reviews WHERE server_fk_id IS NOT NULL
    """))
    reviews_count = result.scalar()
    print(f"  ✅ Updated {reviews_count} manual_reviews with server_fk_id")

    print("\n" + "=" * 80)
    print("MIGRATION 014: ✅ Complete!")
    print(f"  • Default servers created: {default_count}")
    print(f"  • Moderation logs linked: {logs_count}")
    print(f"  • Player histories linked: {players_count}")
    print(f"  • Manual reviews linked: {reviews_count}")
    print("=" * 80)


def downgrade():
    """Reverse the backfill by setting server_fk_id to NULL."""

    print("=" * 80)
    print("MIGRATION 014 DOWNGRADE: Clearing server_fk_id backfill")
    print("=" * 80)

    # Clear server_fk_id from all tables (but don't delete default servers)
    print("  Clearing moderation_logs.server_fk_id...")
    op.execute("UPDATE moderation_logs SET server_fk_id = NULL")

    print("  Clearing player_history.server_fk_id...")
    op.execute("UPDATE player_history SET server_fk_id = NULL")

    print("  Clearing manual_reviews.server_fk_id...")
    op.execute("UPDATE manual_reviews SET server_fk_id = NULL")

    print("\n  Note: Default servers NOT deleted (delete manually if needed)")
    print("=" * 80)
