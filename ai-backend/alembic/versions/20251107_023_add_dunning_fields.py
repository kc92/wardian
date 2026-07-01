"""Add payment dunning fields to subscriptions

Revision ID: 023
Revises: 022
Create Date: 2025-11-07

Revenue Protection: Payment Dunning/Retry Logic
- Tracks failed payment retry attempts
- Implements grace period before service suspension
- Enables dunning email sequence (4 attempts over 2 weeks)
- Works with Stripe's built-in Smart Retries
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251107_023'
down_revision = '20251107_022'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add payment retry tracking fields to subscriptions table."""

    # Add payment retry tracking columns
    op.add_column('subscriptions', sa.Column('payment_retry_count', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('subscriptions', sa.Column('payment_failed_at', sa.TIMESTAMP(timezone=True), nullable=True))
    op.add_column('subscriptions', sa.Column('grace_period_ends', sa.TIMESTAMP(timezone=True), nullable=True))
    op.add_column('subscriptions', sa.Column('last_dunning_email_sent', sa.TIMESTAMP(timezone=True), nullable=True))

    # Add index for grace period queries (find subscriptions about to expire)
    op.create_index('ix_subscriptions_grace_period_ends', 'subscriptions', ['grace_period_ends'])

    print("✓ Added payment dunning fields to subscriptions table")
    print("✓ Payment retry tracking enabled")
    print("✓ Grace period management ready")


def downgrade() -> None:
    """Remove payment dunning fields."""
    op.drop_index('ix_subscriptions_grace_period_ends', table_name='subscriptions')
    op.drop_column('subscriptions', 'last_dunning_email_sent')
    op.drop_column('subscriptions', 'grace_period_ends')
    op.drop_column('subscriptions', 'payment_failed_at')
    op.drop_column('subscriptions', 'payment_retry_count')
