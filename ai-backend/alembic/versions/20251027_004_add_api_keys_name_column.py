"""Add name column to api_keys table

Revision ID: 20251027_004
Revises: 20251026_003
Create Date: 2025-10-27

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20251027_004'
down_revision = '20251026_003'
branch_labels = None
depends_on = None


def upgrade():
    """Add name column to api_keys for user-friendly key identification."""

    # Add name column (nullable initially for existing rows)
    op.add_column('api_keys', sa.Column('name', sa.String(100), nullable=True))

    # Backfill existing keys with a default name based on their ID
    op.execute("""
        UPDATE api_keys
        SET name = 'API Key ' || id::text
        WHERE name IS NULL
    """)


def downgrade():
    """Remove name column from api_keys."""
    op.drop_column('api_keys', 'name')
