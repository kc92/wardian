"""Add Pro tier and server tracking

Revision ID: 20251026_003
Revises: 20251026_002
Create Date: 2025-10-26

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20251026_003'
down_revision = '20251026_002'
branch_labels = None
depends_on = None


def upgrade():
    # Add 'pro' to subscription_tier enum
    op.execute("""
        DO $$ BEGIN
            ALTER TYPE subscription_tier ADD VALUE IF NOT EXISTS 'pro';
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Add server tracking columns to subscriptions table
    op.add_column('subscriptions', sa.Column('server_count', sa.Integer(), nullable=False, server_default='1'))
    op.add_column('subscriptions', sa.Column('extra_servers_charge', sa.Numeric(10, 2), nullable=False, server_default='0.00'))
    op.add_column('subscriptions', sa.Column('overage_messages', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('subscriptions', sa.Column('overage_charge', sa.Numeric(10, 2), nullable=False, server_default='0.00'))

    # Add server_id to api_keys for tracking which server is using which key
    op.add_column('api_keys', sa.Column('server_id', sa.String(255), nullable=True))
    op.add_column('api_keys', sa.Column('server_name', sa.String(255), nullable=True))

    # Add index for faster server lookups
    op.create_index('idx_api_keys_server_id', 'api_keys', ['server_id'])


def downgrade():
    # Remove indexes
    op.drop_index('idx_api_keys_server_id', table_name='api_keys')

    # Remove columns from api_keys
    op.drop_column('api_keys', 'server_name')
    op.drop_column('api_keys', 'server_id')

    # Remove columns from subscriptions
    op.drop_column('subscriptions', 'overage_charge')
    op.drop_column('subscriptions', 'overage_messages')
    op.drop_column('subscriptions', 'extra_servers_charge')
    op.drop_column('subscriptions', 'server_count')

    # Note: Cannot easily remove enum value in PostgreSQL
    # Would require recreating the enum type
