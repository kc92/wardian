"""add waitlist table

Revision ID: 20251117_001
Revises: 20251103_016_add_performance_indexes
Create Date: 2025-11-17

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251117_001'
down_revision = '20251108_024'
branch_labels = None
depends_on = None


def upgrade():
    # Create enum types for platform and community size (idempotent)
    op.execute("DO $$ BEGIN CREATE TYPE platformtype AS ENUM ('minecraft', 'discord', 'rust', 'fivem', 'gmod', 'zomboid', 'multiple'); EXCEPTION WHEN duplicate_object THEN null; END $$;")
    op.execute("DO $$ BEGIN CREATE TYPE communitysize AS ENUM ('small', 'medium', 'large', 'xlarge'); EXCEPTION WHEN duplicate_object THEN null; END $$;")

    # Create waitlist_entries table
    op.create_table('waitlist_entries',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('community_name', sa.String(length=255), nullable=False),
        sa.Column('platform', postgresql.ENUM('minecraft', 'discord', 'rust', 'fivem', 'gmod', 'zomboid', 'multiple', name='platformtype', create_type=False), nullable=False),
        sa.Column('community_size', postgresql.ENUM('small', 'medium', 'large', 'xlarge', name='communitysize', create_type=False), nullable=False),
        sa.Column('challenges', sa.Text(), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('referrer', sa.String(length=255), nullable=True),
        sa.Column('contacted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('converted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('now()'), nullable=False),
        sa.Column('contacted_at', sa.TIMESTAMP(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes for better query performance
    op.create_index('ix_waitlist_entries_email', 'waitlist_entries', ['email'])
    op.create_index('ix_waitlist_entries_contacted', 'waitlist_entries', ['contacted'])
    op.create_index('ix_waitlist_entries_platform', 'waitlist_entries', ['platform'])
    op.create_index('ix_waitlist_entries_created_at', 'waitlist_entries', ['created_at'])


def downgrade():
    # Drop indexes
    op.drop_index('ix_waitlist_entries_created_at', table_name='waitlist_entries')
    op.drop_index('ix_waitlist_entries_platform', table_name='waitlist_entries')
    op.drop_index('ix_waitlist_entries_contacted', table_name='waitlist_entries')
    op.drop_index('ix_waitlist_entries_email', table_name='waitlist_entries')

    # Drop table
    op.drop_table('waitlist_entries')

    # Drop enum types
    op.execute("DROP TYPE IF EXISTS communitysize")
    op.execute("DROP TYPE IF EXISTS platformtype")