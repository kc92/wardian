"""add audit_logs table for comprehensive audit trail

Revision ID: 20251124_025
Revises: 20251117_001
Create Date: 2025-11-24

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251124_025'
down_revision = '20251117_001'
branch_labels = None
depends_on = None


def upgrade():
    # Create audit_logs table
    op.create_table('audit_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('timestamp', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),

        # Actor (who performed the action)
        sa.Column('actor_id', sa.Integer(), nullable=True),
        sa.Column('actor_email', sa.String(length=255), nullable=True),
        sa.Column('actor_type', sa.String(length=50), nullable=False),  # user, system, api_key, plugin

        # Target (what was affected)
        sa.Column('target_type', sa.String(length=50), nullable=True),  # player, server, config, api_key
        sa.Column('target_id', sa.String(length=255), nullable=True),
        sa.Column('target_name', sa.String(length=255), nullable=True),

        # Action details
        sa.Column('action', sa.String(length=100), nullable=False),  # ban, mute, config_change, login
        sa.Column('category', sa.String(length=50), nullable=False),  # moderation, authentication, config
        sa.Column('description', sa.Text(), nullable=True),

        # Context
        sa.Column('server_id', sa.Integer(), nullable=True),
        sa.Column('customer_id', sa.String(length=50), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('user_agent', sa.String(length=500), nullable=True),

        # Change tracking (JSON)
        sa.Column('old_value', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('new_value', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),

        # Success tracking
        sa.Column('success', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('error_message', sa.Text(), nullable=True),

        # Foreign keys
        sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['server_id'], ['servers.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes for efficient querying
    op.create_index('ix_audit_logs_timestamp', 'audit_logs', ['timestamp'])
    op.create_index('ix_audit_logs_action', 'audit_logs', ['action'])
    op.create_index('ix_audit_logs_category', 'audit_logs', ['category'])
    op.create_index('ix_audit_logs_customer_id', 'audit_logs', ['customer_id'])
    op.create_index('ix_audit_logs_actor_id', 'audit_logs', ['actor_id'])
    op.create_index('ix_audit_logs_target_type_id', 'audit_logs', ['target_type', 'target_id'])

    # Composite index for common queries
    op.create_index('ix_audit_logs_customer_timestamp', 'audit_logs', ['customer_id', 'timestamp'])
    op.create_index('ix_audit_logs_actor_timestamp', 'audit_logs', ['actor_id', 'timestamp'])


def downgrade():
    # Drop indexes
    op.drop_index('ix_audit_logs_actor_timestamp', table_name='audit_logs')
    op.drop_index('ix_audit_logs_customer_timestamp', table_name='audit_logs')
    op.drop_index('ix_audit_logs_target_type_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_actor_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_customer_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_category', table_name='audit_logs')
    op.drop_index('ix_audit_logs_action', table_name='audit_logs')
    op.drop_index('ix_audit_logs_timestamp', table_name='audit_logs')

    # Drop table
    op.drop_table('audit_logs')
