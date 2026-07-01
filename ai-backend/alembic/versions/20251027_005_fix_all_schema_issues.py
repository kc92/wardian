"""Fix all schema issues - add missing columns to moderation_logs and create customer_config

Revision ID: 20251027_005
Revises: 20251027_004
Create Date: 2025-10-27 23:45:00.000000

This migration fixes critical schema mismatches:
1. Adds all missing columns to moderation_logs table
2. Makes old required columns nullable for backward compatibility
3. Creates customer_config table for per-customer settings
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251027_005'
down_revision = '20251027_004'
branch_labels = None
depends_on = None


def upgrade():
    """Add missing columns and create customer_config table."""

    # ============================================================================
    # Part 1: Fix moderation_logs table
    # ============================================================================

    print("Adding missing columns to moderation_logs...")

    # Add new columns that code expects (all nullable for backward compatibility)
    op.add_column('moderation_logs', sa.Column('ai_category', sa.String(50), nullable=True))
    op.add_column('moderation_logs', sa.Column('ai_severity', sa.Integer(), nullable=True))
    op.add_column('moderation_logs', sa.Column('ai_confidence', sa.Numeric(3, 2), nullable=True))
    op.add_column('moderation_logs', sa.Column('ai_reasoning', sa.Text(), nullable=True))
    op.add_column('moderation_logs', sa.Column('recommended_action', sa.String(20), nullable=True))
    op.add_column('moderation_logs', sa.Column('final_action', sa.String(20), nullable=True))
    op.add_column('moderation_logs', sa.Column('filtered_pre_llm', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('moderation_logs', sa.Column('llm_cost_usd', sa.Numeric(6, 4), nullable=True))
    op.add_column('moderation_logs', sa.Column('processing_time_ms', sa.Integer(), nullable=True))
    op.add_column('moderation_logs', sa.Column('player_context', postgresql.JSONB(), nullable=True))
    op.add_column('moderation_logs', sa.Column('manual_review_required', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('moderation_logs', sa.Column('manual_review_status', sa.String(20), nullable=True))
    op.add_column('moderation_logs', sa.Column('manual_reviewed_by', sa.String(255), nullable=True))
    op.add_column('moderation_logs', sa.Column('manual_reviewed_at', sa.TIMESTAMP(), nullable=True))

    # Make old required columns nullable (so code doesn't have to provide them)
    print("Making legacy columns nullable...")
    op.alter_column('moderation_logs', 'api_key_id', nullable=True)
    op.alter_column('moderation_logs', 'server_id', nullable=True)
    op.alter_column('moderation_logs', 'action_taken', nullable=True)
    op.alter_column('moderation_logs', 'confidence_score', nullable=True)

    print("moderation_logs table updated successfully")

    # ============================================================================
    # Part 2: Create customer_config table
    # ============================================================================

    print("Creating customer_config table...")

    op.create_table(
        'customer_config',
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('automation_level', postgresql.ENUM('alert_only', 'auto_warn', 'auto_mute', 'auto_kick', 'full_auto', name='automationlevel', create_type=False), nullable=False, server_default='auto_warn'),
        sa.Column('server_rules', sa.Text(), nullable=True, server_default='Be respectful and follow server rules. No harassment, hate speech, spam, or inappropriate content.'),
        sa.Column('custom_blocked_words', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('notification_settings', postgresql.JSONB(), nullable=True),
        sa.Column('confidence_threshold', sa.Numeric(3, 2), nullable=False, server_default='0.70'),
        sa.Column('pre_filter_config', postgresql.JSONB(), nullable=True),
        sa.Column('escalation_enabled', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('customer_id')
    )

    print("customer_config table created successfully")

    # ============================================================================
    # Part 3: Seed customer_config with defaults for existing customers
    # ============================================================================

    print("Seeding customer_config for existing customers...")

    # Insert default config for all existing customers
    op.execute("""
        INSERT INTO customer_config (customer_id, automation_level, server_rules, confidence_threshold, escalation_enabled)
        SELECT
            id,
            'auto_warn',
            'Be respectful and follow server rules. No harassment, hate speech, spam, or inappropriate content.',
            0.70,
            false
        FROM customers
        WHERE id NOT IN (SELECT customer_id FROM customer_config)
    """)

    print("Migration completed successfully!")


def downgrade():
    """Reverse the migration."""

    print("Dropping customer_config table...")
    op.drop_table('customer_config')

    print("Removing added columns from moderation_logs...")
    op.drop_column('moderation_logs', 'manual_reviewed_at')
    op.drop_column('moderation_logs', 'manual_reviewed_by')
    op.drop_column('moderation_logs', 'manual_review_status')
    op.drop_column('moderation_logs', 'manual_review_required')
    op.drop_column('moderation_logs', 'player_context')
    op.drop_column('moderation_logs', 'processing_time_ms')
    op.drop_column('moderation_logs', 'llm_cost_usd')
    op.drop_column('moderation_logs', 'filtered_pre_llm')
    op.drop_column('moderation_logs', 'final_action')
    op.drop_column('moderation_logs', 'recommended_action')
    op.drop_column('moderation_logs', 'ai_reasoning')
    op.drop_column('moderation_logs', 'ai_confidence')
    op.drop_column('moderation_logs', 'ai_severity')
    op.drop_column('moderation_logs', 'ai_category')

    print("Restoring column constraints...")
    op.alter_column('moderation_logs', 'confidence_score', nullable=False)
    op.alter_column('moderation_logs', 'action_taken', nullable=False)
    op.alter_column('moderation_logs', 'server_id', nullable=False)
    op.alter_column('moderation_logs', 'api_key_id', nullable=False)

    print("Downgrade completed")
