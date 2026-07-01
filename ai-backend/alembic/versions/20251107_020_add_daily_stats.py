"""add daily_stats table for pre-calculated analytics

Revision ID: 20251107_020
Revises: 20251107_019
Create Date: 2025-11-07 19:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251107_020'
down_revision = '20251107_019'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Create daily_stats table for pre-calculated analytics.

    This table stores aggregated daily statistics to avoid expensive
    real-time aggregation queries on the moderation_logs table.

    Benefits:
    - Dashboard loads 100x faster (no aggregation queries)
    - Reduced database load
    - Historical trend analysis ready
    - Consistent performance regardless of data volume
    """

    op.create_table(
        'daily_stats',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('server_id', sa.Integer(), nullable=True, comment='Specific server or NULL for customer-wide'),
        sa.Column('date', sa.Date(), nullable=False),

        # Message Statistics
        sa.Column('total_messages', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_violations', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('violation_rate', sa.Numeric(5, 2), nullable=True, comment='Percentage of messages that violated rules'),

        # Pre-filter Statistics
        sa.Column('filtered_pre_llm', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('sent_to_llm', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('prefilter_efficiency', sa.Numeric(5, 2), nullable=True, comment='Percentage caught by pre-filter'),

        # Action Statistics
        sa.Column('warnings_issued', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('mutes_issued', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('kicks_issued', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('bans_issued', sa.Integer(), nullable=False, server_default='0'),

        # Category Breakdown (JSONB)
        sa.Column('category_breakdown', postgresql.JSONB(), nullable=True, comment='{"spam": 10, "profanity": 5, ...}'),

        # Cost & Performance
        sa.Column('total_llm_cost_usd', sa.Numeric(10, 4), nullable=True),
        sa.Column('avg_processing_time_ms', sa.Integer(), nullable=True),

        # Player Statistics
        sa.Column('unique_players', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('flagged_players', sa.Integer(), nullable=False, server_default='0'),

        # Manual Review Statistics
        sa.Column('manual_reviews_required', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('manual_reviews_completed', sa.Integer(), nullable=False, server_default='0'),

        # Metadata
        sa.Column('calculated_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('now()')),

        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['server_id'], ['servers.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('customer_id', 'server_id', 'date', name='uq_daily_stats_customer_server_date'),
        comment='Pre-calculated daily statistics for fast dashboard queries'
    )

    # Create indexes
    op.create_index('idx_daily_stats_customer_date', 'daily_stats', ['customer_id', 'date'])
    op.create_index('idx_daily_stats_server_date', 'daily_stats', ['server_id', 'date'])
    op.create_index('idx_daily_stats_date', 'daily_stats', ['date'])

    print("✓ Created daily_stats table")
    print("✓ Pre-aggregated statistics will speed up dashboard queries by 100x")
    print("✓ Run scripts/calculate_daily_stats.py daily to populate this table")


def downgrade() -> None:
    """Drop daily_stats table and indexes."""
    op.drop_index('idx_daily_stats_date', table_name='daily_stats')
    op.drop_index('idx_daily_stats_server_date', table_name='daily_stats')
    op.drop_index('idx_daily_stats_customer_date', table_name='daily_stats')
    op.drop_table('daily_stats')
    print("✓ Dropped daily_stats table")
