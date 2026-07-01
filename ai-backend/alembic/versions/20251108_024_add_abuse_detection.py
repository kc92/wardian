"""Add abuse detection tables

Revision ID: 024
Revises: 023
Create Date: 2025-11-08

Multi-Account Abuse Prevention:
- Track registration attempts by IP
- Detect disposable email usage
- Prevent trial farming
- Monitor suspicious patterns
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251108_024'
down_revision = '20251107_023'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add abuse detection and registration tracking tables."""

    # Table: registration_attempts (track all registration attempts)
    op.create_table(
        'registration_attempts',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('ip_address', sa.String(45), nullable=False),  # IPv4/IPv6
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('success', sa.Boolean(), nullable=False, default=False),
        sa.Column('failure_reason', sa.String(255), nullable=True),  # e.g., "disposable_email", "duplicate_ip"
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),

        # Indexes for abuse detection queries
        sa.Index('ix_registration_attempts_ip', 'ip_address'),
        sa.Index('ix_registration_attempts_email', 'email'),
        sa.Index('ix_registration_attempts_created_at', 'created_at'),
    )

    # Table: blocked_ips (IPs blocked for abuse)
    op.create_table(
        'blocked_ips',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('ip_address', sa.String(45), nullable=False, unique=True),
        sa.Column('reason', sa.String(255), nullable=False),  # e.g., "trial_farming", "automated_abuse"
        sa.Column('blocked_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=True),  # NULL = permanent block
        sa.Column('blocked_by', sa.String(50), nullable=False, default='system'),  # 'system' or 'manual'

        sa.Index('ix_blocked_ips_ip', 'ip_address'),
        sa.Index('ix_blocked_ips_expires_at', 'expires_at'),
    )

    # Table: blocked_emails (Email patterns blocked for abuse)
    op.create_table(
        'blocked_emails',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('email_pattern', sa.String(255), nullable=False, unique=True),  # e.g., "*@tempmail.com"
        sa.Column('reason', sa.String(255), nullable=False),  # e.g., "disposable_email_provider"
        sa.Column('blocked_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('blocked_by', sa.String(50), nullable=False, default='system'),

        sa.Index('ix_blocked_emails_pattern', 'email_pattern'),
    )

    # Add abuse tracking fields to users table
    op.add_column('users', sa.Column('registration_ip', sa.String(45), nullable=True))
    op.add_column('users', sa.Column('registration_user_agent', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('abuse_score', sa.Integer(), nullable=False, server_default='0'))  # 0-100, higher = more suspicious
    op.add_column('users', sa.Column('abuse_flags', postgresql.JSONB(), nullable=True))  # e.g., ["disposable_email", "vpn_detected"]

    # Add indexes for abuse queries
    op.create_index('ix_users_registration_ip', 'users', ['registration_ip'])
    op.create_index('ix_users_abuse_score', 'users', ['abuse_score'])

    print("✓ Added abuse detection tables")
    print("✓ Registration attempt tracking enabled")
    print("✓ IP/email blocking infrastructure ready")


def downgrade() -> None:
    """Remove abuse detection tables."""
    op.drop_index('ix_users_abuse_score', table_name='users')
    op.drop_index('ix_users_registration_ip', table_name='users')
    op.drop_column('users', 'abuse_flags')
    op.drop_column('users', 'abuse_score')
    op.drop_column('users', 'registration_user_agent')
    op.drop_column('users', 'registration_ip')

    op.drop_table('blocked_emails')
    op.drop_table('blocked_ips')
    op.drop_table('registration_attempts')
