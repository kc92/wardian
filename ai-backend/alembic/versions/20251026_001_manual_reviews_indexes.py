"""Add optimized indexes for manual_reviews table

Revision ID: 20251026_001
Revises: 20251025_001
Create Date: 2025-10-26 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20251026_001'
down_revision = '20251025_001'
branch_labels = None
depends_on = None


def upgrade():
    """
    Add indexes for manual_reviews table to optimize queries.

    Indexes added:
    1. idx_manual_reviews_created_at - for sorting by creation date
    2. idx_manual_reviews_pending_query - composite (customer_id, status, created_at)
       for optimized pending reviews query
    """
    # Index on created_at for sorting
    op.create_index(
        'idx_manual_reviews_created_at',
        'manual_reviews',
        ['created_at'],
        unique=False
    )

    # Composite index for pending reviews query
    # Covers: WHERE customer_id = X AND status = 'pending' ORDER BY created_at
    op.create_index(
        'idx_manual_reviews_pending_query',
        'manual_reviews',
        ['customer_id', 'status', 'created_at'],
        unique=False
    )


def downgrade():
    """Remove the added indexes."""
    op.drop_index('idx_manual_reviews_pending_query', table_name='manual_reviews')
    op.drop_index('idx_manual_reviews_created_at', table_name='manual_reviews')
