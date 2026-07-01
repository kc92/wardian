"""Migrate API key hashing from bcrypt to SHA-256

Revision ID: 20251025_001
Revises:
Create Date: 2025-10-25

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session
import hashlib

# revision identifiers, used by Alembic.
revision = '20251025_001'
down_revision = '20241001_001'  # Depends on initial schema
branch_labels = None
depends_on = None


def upgrade():
    """
    WARNING: This migration will INVALIDATE all existing API keys!
    Customers will need to generate new API keys.

    Steps:
    1. Add index on key_hash column for O(1) lookups
    2. Deactivate all existing API keys (cannot convert bcrypt -> SHA-256)
    3. Add requires_key_rotation flag to customers table
    """
    # Add index for O(1) lookups
    op.create_index(
        'idx_api_keys_key_hash_active',
        'api_keys',
        ['key_hash', 'is_active'],
        unique=False
    )

    # Deactivate all existing API keys
    # (They are bcrypt hashes and cannot be converted to SHA-256)
    op.execute("""
        UPDATE api_keys
        SET is_active = FALSE,
            description = CONCAT(
                COALESCE(description, ''),
                ' [DEPRECATED: Deactivated during security migration to SHA-256]'
            )
        WHERE is_active = TRUE
    """)

    # Add a notification flag to customers table
    op.add_column('customers', sa.Column(
        'requires_key_rotation',
        sa.Boolean(),
        server_default='TRUE',
        nullable=False
    ))

    print("""
    ========================================
    API KEY MIGRATION COMPLETE
    ========================================
    All existing API keys have been deactivated.
    Customers MUST generate new API keys.

    Action Required:
    1. Send email to all customers about key rotation
    2. Provide key regeneration instructions
    3. Update documentation

    Performance Improvement:
    - Authentication: 100-500ms (bcrypt) -> <10ms (SHA-256)
    - Database queries: O(n) linear scan -> O(1) indexed lookup
    - Expected speedup: 10-50x faster
    ========================================
    """)


def downgrade():
    """
    WARNING: Downgrade is NOT possible.
    SHA-256 hashes cannot be converted back to bcrypt.
    """
    op.drop_index('idx_api_keys_key_hash_active', table_name='api_keys')
    op.drop_column('customers', 'requires_key_rotation')

    print("""
    ========================================
    WARNING: DOWNGRADE COMPLETED
    ========================================
    API keys are still SHA-256 hashed.
    You CANNOT restore bcrypt hashing.
    All API keys must be regenerated.
    ========================================
    """)
