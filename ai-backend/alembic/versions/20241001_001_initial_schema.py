"""Initial schema creation

Revision ID: 20241001_001
Revises:
Create Date: 2024-10-01

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision = '20241001_001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Create initial database schema."""

    # Create custom enum types (idempotent - skip if already exist)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE customerstatus AS ENUM ('active', 'suspended', 'canceled', 'trial');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE customertier AS ENUM ('starter', 'growth', 'enterprise');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE automationlevel AS ENUM ('alert_only', 'auto_warn', 'auto_mute', 'auto_kick', 'full_auto');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE moderationaction AS ENUM ('none', 'warn', 'mute', 'kick', 'ban');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE reviewstatus AS ENUM ('pending', 'in_progress', 'completed', 'dismissed');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE adminrole AS ENUM ('owner', 'admin', 'moderator', 'viewer');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Create pgvector extension (idempotent - skip if already exists)
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    # Create customers table
    op.create_table(
        'customers',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('server_name', sa.String(length=255), nullable=False),
        sa.Column('status', postgresql.ENUM('active', 'suspended', 'canceled', 'trial', name='customerstatus', create_type=False), nullable=False),
        sa.Column('tier', postgresql.ENUM('starter', 'growth', 'enterprise', name='customertier', create_type=False), nullable=False),
        sa.Column('automation_level', postgresql.ENUM('alert_only', 'auto_warn', 'auto_mute', 'auto_kick', 'full_auto', name='automationlevel', create_type=False), nullable=False),
        sa.Column('monthly_request_limit', sa.Integer(), nullable=False),
        sa.Column('monthly_requests_used', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('custom_rules', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('webhook_url', sa.String(length=500), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_customers_email', 'customers', ['email'], unique=True)
    op.create_index('idx_customers_status', 'customers', ['status'])

    # Create api_keys table
    op.create_table(
        'api_keys',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('key_hash', sa.String(length=255), nullable=False),
        sa.Column('key_prefix', sa.String(length=16), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_used_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_api_keys_customer', 'api_keys', ['customer_id'])
    op.create_index('idx_api_keys_prefix', 'api_keys', ['key_prefix'])

    # Create moderation_logs table
    op.create_table(
        'moderation_logs',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('api_key_id', sa.Integer(), nullable=False),
        sa.Column('player_uuid', sa.String(length=36), nullable=False),
        sa.Column('player_name', sa.String(length=16), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('server_id', sa.String(length=100), nullable=False),
        sa.Column('action_taken', postgresql.ENUM('none', 'warn', 'mute', 'kick', 'ban', name='moderationaction', create_type=False), nullable=False),
        sa.Column('confidence_score', sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column('violation_categories', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('reasoning', sa.Text(), nullable=True),
        sa.Column('flagged_for_review', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('response_time_ms', sa.Integer(), nullable=True),
        sa.Column('model_used', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['api_key_id'], ['api_keys.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_moderation_logs_customer_time', 'moderation_logs', ['customer_id', 'created_at'])
    op.create_index('idx_moderation_logs_player', 'moderation_logs', ['player_uuid', 'created_at'])
    op.create_index('idx_moderation_logs_action', 'moderation_logs', ['action_taken'])
    op.create_index('idx_moderation_logs_flagged', 'moderation_logs', ['flagged_for_review'], postgresql_where=sa.text('flagged_for_review = true'))

    # Create player_history table
    op.create_table(
        'player_history',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('player_uuid', sa.String(length=36), nullable=False),
        sa.Column('player_name', sa.String(length=16), nullable=False),
        sa.Column('total_messages', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('violations_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('warnings_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('mutes_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('kicks_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('bans_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('risk_score', sa.Numeric(precision=5, scale=4), nullable=False, server_default='0'),
        sa.Column('first_seen', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('last_seen', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('customer_id', 'player_uuid', name='uq_customer_player')
    )
    op.create_index('idx_player_history_lookup', 'player_history', ['customer_id', 'player_uuid'], unique=True)
    op.create_index('idx_player_history_risk', 'player_history', ['risk_score'])

    # Create manual_reviews table
    op.create_table(
        'manual_reviews',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('moderation_log_id', sa.BigInteger(), nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('status', postgresql.ENUM('pending', 'in_progress', 'completed', 'dismissed', name='reviewstatus', create_type=False), nullable=False),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('assigned_to', sa.Integer(), nullable=True),
        sa.Column('reviewer_notes', sa.Text(), nullable=True),
        sa.Column('override_action', postgresql.ENUM('none', 'warn', 'mute', 'kick', 'ban', name='moderationaction', create_type=False), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['moderation_log_id'], ['moderation_logs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_manual_reviews_status', 'manual_reviews', ['status', 'priority'])
    op.create_index('idx_manual_reviews_customer', 'manual_reviews', ['customer_id', 'status'])

    # Create knowledge_base table
    op.create_table(
        'knowledge_base',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('source_file', sa.String(length=500), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=False),
        sa.Column('embedding', Vector(1536), nullable=True),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_knowledge_base_category', 'knowledge_base', ['category'])

    # Create dashboard_users table
    op.create_table(
        'dashboard_users',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=False),
        sa.Column('role', postgresql.ENUM('owner', 'admin', 'moderator', 'viewer', name='adminrole', create_type=False), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_login', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_dashboard_users_email', 'dashboard_users', ['email'], unique=True)
    op.create_index('idx_dashboard_users_customer', 'dashboard_users', ['customer_id'])


def downgrade():
    """Drop all tables and types."""
    op.drop_table('dashboard_users')
    op.drop_table('knowledge_base')
    op.drop_table('manual_reviews')
    op.drop_table('player_history')
    op.drop_table('moderation_logs')
    op.drop_table('api_keys')
    op.drop_table('customers')

    op.execute("DROP TYPE IF EXISTS adminrole")
    op.execute("DROP TYPE IF EXISTS reviewstatus")
    op.execute("DROP TYPE IF EXISTS moderationaction")
    op.execute("DROP TYPE IF EXISTS automationlevel")
    op.execute("DROP TYPE IF EXISTS customertier")
    op.execute("DROP TYPE IF EXISTS customerstatus")
