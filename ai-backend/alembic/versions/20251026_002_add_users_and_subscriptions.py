"""Add users and subscriptions tables for SaaS authentication

Revision ID: 20251026_002
Revises: 20251026_001
Create Date: 2025-10-26 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '20251026_002'
down_revision = '20251026_001'
branch_labels = None
depends_on = None


def upgrade():
    """
    Add users and subscriptions tables for SaaS functionality.

    Tables added:
    1. users - User accounts with email/password authentication
    2. subscriptions - Subscription tier and Stripe integration
    3. usage_tracking - Message quota tracking per billing period
    4. Update api_keys to reference users
    """

    # Create subscription_status enum
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE subscription_status AS ENUM ('trial', 'active', 'suspended', 'canceled');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Create subscription_tier enum
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE subscription_tier AS ENUM ('starter', 'growth', 'professional');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('verified', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('verification_token', sa.String(length=255), nullable=True),
        sa.Column('verification_token_expires', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reset_token', sa.String(length=255), nullable=True),
        sa.Column('reset_token_expires', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )

    # Create indexes for users table
    op.create_index('idx_users_email', 'users', ['email'], unique=True)
    op.create_index('idx_users_verification_token', 'users', ['verification_token'], unique=False)
    op.create_index('idx_users_reset_token', 'users', ['reset_token'], unique=False)

    # Create subscriptions table
    op.create_table(
        'subscriptions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('stripe_customer_id', sa.String(length=255), nullable=True),
        sa.Column('stripe_subscription_id', sa.String(length=255), nullable=True),
        sa.Column('tier', postgresql.ENUM('starter', 'growth', 'professional', name='subscription_tier', create_type=False), nullable=False),
        sa.Column('status', postgresql.ENUM('trial', 'active', 'suspended', 'canceled', name='subscription_status', create_type=False), nullable=False, server_default='trial'),
        sa.Column('current_period_start', sa.DateTime(timezone=True), nullable=True),
        sa.Column('current_period_end', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cancel_at_period_end', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('user_id')  # One subscription per user
    )

    # Create indexes for subscriptions table
    op.create_index('idx_subscriptions_user_id', 'subscriptions', ['user_id'], unique=True)
    op.create_index('idx_subscriptions_stripe_customer_id', 'subscriptions', ['stripe_customer_id'], unique=False)
    op.create_index('idx_subscriptions_stripe_subscription_id', 'subscriptions', ['stripe_subscription_id'], unique=False)
    op.create_index('idx_subscriptions_status', 'subscriptions', ['status'], unique=False)

    # Create user_usage_tracking table
    op.create_table(
        'user_usage_tracking',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('subscription_id', sa.Integer(), nullable=False),
        sa.Column('period_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('period_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('messages_processed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['subscription_id'], ['subscriptions.id'], ondelete='CASCADE')
    )

    # Create indexes for user_usage_tracking table
    op.create_index('idx_user_usage_tracking_user_id', 'user_usage_tracking', ['user_id'], unique=False)
    op.create_index('idx_user_usage_tracking_subscription_id', 'user_usage_tracking', ['subscription_id'], unique=False)
    op.create_index('idx_user_usage_tracking_period', 'user_usage_tracking', ['period_start', 'period_end'], unique=False)

    # Add user_id to api_keys table
    op.add_column('api_keys', sa.Column('user_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_api_keys_user_id', 'api_keys', 'users', ['user_id'], ['id'], ondelete='CASCADE')
    op.create_index('idx_api_keys_user_id', 'api_keys', ['user_id'], unique=False)


def downgrade():
    """Remove users and subscriptions tables."""

    # Drop api_keys foreign key and column
    op.drop_index('idx_api_keys_user_id', table_name='api_keys')
    op.drop_constraint('fk_api_keys_user_id', 'api_keys', type_='foreignkey')
    op.drop_column('api_keys', 'user_id')

    # Drop user_usage_tracking table and indexes
    op.drop_index('idx_user_usage_tracking_period', table_name='user_usage_tracking')
    op.drop_index('idx_user_usage_tracking_subscription_id', table_name='user_usage_tracking')
    op.drop_index('idx_user_usage_tracking_user_id', table_name='user_usage_tracking')
    op.drop_table('user_usage_tracking')

    # Drop subscriptions table and indexes
    op.drop_index('idx_subscriptions_status', table_name='subscriptions')
    op.drop_index('idx_subscriptions_stripe_subscription_id', table_name='subscriptions')
    op.drop_index('idx_subscriptions_stripe_customer_id', table_name='subscriptions')
    op.drop_index('idx_subscriptions_user_id', table_name='subscriptions')
    op.drop_table('subscriptions')

    # Drop users table and indexes
    op.drop_index('idx_users_reset_token', table_name='users')
    op.drop_index('idx_users_verification_token', table_name='users')
    op.drop_index('idx_users_email', table_name='users')
    op.drop_table('users')

    # Drop enums
    op.execute("DROP TYPE IF EXISTS subscription_tier;")
    op.execute("DROP TYPE IF EXISTS subscription_status;")
