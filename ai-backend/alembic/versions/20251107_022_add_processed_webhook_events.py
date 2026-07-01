"""Add processed webhook events table for idempotency

Revision ID: 022
Revises: 021
Create Date: 2025-11-07

Security Enhancement: Stripe Webhook Idempotency
- Prevents replay attacks (same webhook processed multiple times)
- Prevents race conditions (concurrent duplicate webhooks)
- Provides audit trail of all webhook events received
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251107_022'
down_revision = '20251107_021'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add processed_webhook_events table for idempotency checking."""

    # Create processed_webhook_events table
    op.create_table(
        'processed_webhook_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('event_id', sa.String(length=255), nullable=False),  # Stripe event ID
        sa.Column('event_type', sa.String(length=100), nullable=False),  # e.g., 'checkout.session.completed'
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('processed_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('event_created', sa.TIMESTAMP(timezone=True), nullable=True),  # Timestamp from Stripe
        sa.Column('request_id', sa.String(length=255), nullable=True),  # Stripe request ID (if available)
        sa.Column('idempotency_key', sa.String(length=255), nullable=True),  # Our generated key
        sa.Column('processing_status', sa.String(length=50), nullable=False, server_default='processed'),  # 'processed', 'failed', 'duplicate'
        sa.Column('error_message', sa.Text(), nullable=True),  # If processing failed
        sa.Column('payload_hash', sa.String(length=64), nullable=True),  # SHA256 hash of payload (for duplicate detection)

        sa.PrimaryKeyConstraint('id'),
    )

    # Indexes for processed_webhook_events
    op.create_index('ix_processed_webhook_events_event_id', 'processed_webhook_events', ['event_id'], unique=True)
    op.create_index('ix_processed_webhook_events_event_type', 'processed_webhook_events', ['event_type'])
    op.create_index('ix_processed_webhook_events_created_at', 'processed_webhook_events', ['created_at'])
    op.create_index('ix_processed_webhook_events_processing_status', 'processed_webhook_events', ['processing_status'])

    print("✓ Created processed_webhook_events table")
    print("✓ Webhook replay attack protection enabled")


def downgrade() -> None:
    """Remove processed_webhook_events table."""
    op.drop_index('ix_processed_webhook_events_processing_status', table_name='processed_webhook_events')
    op.drop_index('ix_processed_webhook_events_created_at', table_name='processed_webhook_events')
    op.drop_index('ix_processed_webhook_events_event_type', table_name='processed_webhook_events')
    op.drop_index('ix_processed_webhook_events_event_id', table_name='processed_webhook_events')
    op.drop_table('processed_webhook_events')
