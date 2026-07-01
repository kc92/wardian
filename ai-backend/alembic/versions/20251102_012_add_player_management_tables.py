"""Add player management tables for bans, notes, and tags

Revision ID: 20251102_012
Revises: 20251101_011
Create Date: 2025-11-02 12:00:00.000000

Adds comprehensive player management capabilities:
- bans table: Track player and IP bans with reasons, durations, expiry
- player_notes table: Admin annotations on player profiles
- player_tags table: Tag players (VIP, Staff, Suspicious, etc.)
- customer_config extensions: Rule customization and action configuration

This enables Phase 1 dashboard features:
- Manual ban/unban from dashboard
- Player notes and tagging
- Rule whitelist/blacklist
- Action enable/disable
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251102_012'
down_revision = '20251101_011'
branch_labels = None
depends_on = None


def upgrade():
    """Add player management tables and configuration extensions."""

    print("=" * 80)
    print("MIGRATION 012: Add Player Management Tables")
    print("=" * 80)

    # 1. Create bans table
    print("  Creating bans table...")
    op.create_table(
        'bans',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_uuid', sa.String(36), nullable=False),
        sa.Column('player_name', sa.String(16), nullable=True),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('server_id', sa.String(255), nullable=True, comment='NULL = all servers'),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('duration', sa.String(20), nullable=True, comment='1h, 1d, 7d, 30d, permanent'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True, comment='NULL = permanent'),
        sa.Column('banned_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('banned_by', sa.String(255), nullable=False, comment='Email of admin or "system"'),
        sa.Column('unbanned_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('unbanned_by', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('ban_type', sa.String(20), server_default='player', nullable=False, comment='player, ip, both'),
        sa.Column('ip_address', sa.String(45), nullable=True, comment='For IP bans'),
        sa.CheckConstraint("ban_type IN ('player', 'ip', 'both')", name='chk_ban_type'),
        sa.CheckConstraint("duration IN ('1h', '6h', '1d', '7d', '30d', 'permanent') OR duration IS NULL", name='chk_duration'),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    # Indexes for bans table
    op.create_index('idx_bans_player_lookup', 'bans', ['player_uuid', 'customer_id', 'is_active'])
    op.create_index('idx_bans_customer_active', 'bans', ['customer_id', 'is_active'])
    op.create_index('idx_bans_expires', 'bans', ['expires_at'], postgresql_where=sa.text('is_active = true AND expires_at IS NOT NULL'))
    print("  ✅ Created bans table with indexes")

    # 2. Create player_notes table
    print("  Creating player_notes table...")
    op.create_table(
        'player_notes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_uuid', sa.String(36), nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('created_by', sa.String(255), nullable=False, comment='Email of admin'),
        sa.Column('note', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    # Indexes for player_notes table
    op.create_index('idx_player_notes_lookup', 'player_notes', ['player_uuid', 'customer_id'])
    op.create_index('idx_player_notes_customer', 'player_notes', ['customer_id', 'created_at'])
    print("  ✅ Created player_notes table with indexes")

    # 3. Create player_tags table
    print("  Creating player_tags table...")
    op.create_table(
        'player_tags',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_uuid', sa.String(36), nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('tag', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('created_by', sa.String(255), nullable=True, comment='Email of admin'),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('player_uuid', 'customer_id', 'tag', name='uq_player_customer_tag')
    )

    # Indexes for player_tags table
    op.create_index('idx_player_tags_lookup', 'player_tags', ['player_uuid', 'customer_id'])
    op.create_index('idx_player_tags_customer', 'player_tags', ['customer_id', 'tag'])
    print("  ✅ Created player_tags table with indexes")

    # 4. Extend customer_config table for rule customization
    print("  Extending customer_config table...")
    op.add_column('customer_config',
        sa.Column('custom_allowed_words', postgresql.JSONB(), server_default='[]', nullable=False,
                 comment='Whitelist words that will never be flagged'))

    op.add_column('customer_config',
        sa.Column('custom_regex_patterns', postgresql.JSONB(), server_default='[]', nullable=False,
                 comment='Custom regex patterns for advanced users'))

    op.add_column('customer_config',
        sa.Column('category_thresholds', postgresql.JSONB(), server_default='{}', nullable=False,
                 comment='Per-category action thresholds: {"hate_speech": {"action": "ban", "confidence": 0.8}}'))

    op.add_column('customer_config',
        sa.Column('whitelisted_players', postgresql.JSONB(), server_default='[]', nullable=False,
                 comment='Player UUIDs that bypass certain rules'))

    # 5. Add action configuration columns
    op.add_column('customer_config',
        sa.Column('enabled_actions', postgresql.JSONB(),
                 server_default='{"warn": true, "mute": true, "kick": true, "ban": true}', nullable=False,
                 comment='Which actions are enabled'))

    op.add_column('customer_config',
        sa.Column('action_messages', postgresql.JSONB(), server_default='{}', nullable=False,
                 comment='Custom messages per action type'))

    # 6. Add Discord webhook configuration
    op.add_column('customer_config',
        sa.Column('discord_webhook_url', sa.String(500), nullable=True,
                 comment='Discord webhook URL for moderation alerts'))

    op.add_column('customer_config',
        sa.Column('webhook_events', postgresql.JSONB(),
                 server_default='["ban", "kick", "mute", "review_needed"]', nullable=False,
                 comment='Which events trigger webhooks'))

    print("  ✅ Extended customer_config with 8 new columns")

    print("=" * 80)
    print("  Player management tables successfully created")
    print("  New features enabled:")
    print("    - Manual ban/unban from dashboard")
    print("    - Player notes and tagging")
    print("    - Rule whitelist/blacklist")
    print("    - Action configuration")
    print("    - Discord webhooks")
    print("=" * 80)


def downgrade():
    """Remove player management tables and configuration extensions."""

    # Remove customer_config extensions (in reverse order)
    op.drop_column('customer_config', 'webhook_events')
    op.drop_column('customer_config', 'discord_webhook_url')
    op.drop_column('customer_config', 'action_messages')
    op.drop_column('customer_config', 'enabled_actions')
    op.drop_column('customer_config', 'whitelisted_players')
    op.drop_column('customer_config', 'category_thresholds')
    op.drop_column('customer_config', 'custom_regex_patterns')
    op.drop_column('customer_config', 'custom_allowed_words')

    # Drop tables (in reverse order of creation)
    op.drop_index('idx_player_tags_customer', table_name='player_tags')
    op.drop_index('idx_player_tags_lookup', table_name='player_tags')
    op.drop_table('player_tags')

    op.drop_index('idx_player_notes_customer', table_name='player_notes')
    op.drop_index('idx_player_notes_lookup', table_name='player_notes')
    op.drop_table('player_notes')

    op.drop_index('idx_bans_expires', table_name='bans')
    op.drop_index('idx_bans_customer_active', table_name='bans')
    op.drop_index('idx_bans_player_lookup', table_name='bans')
    op.drop_table('bans')
