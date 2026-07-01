"""Update automation level enum values

Revision ID: 20251101_010
Revises: 20251029_009
Create Date: 2025-11-01 00:00:00.000000

Bug: Frontend uses 'monitor_only' and 'auto_ban' but backend enum has 'alert_only' and 'full_auto'.
This migration updates existing records to use the new enum values that match the frontend.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251101_010'
down_revision = '20251029_009'
branch_labels = None
depends_on = None


def upgrade():
    """Update automation level enum values to match frontend."""

    print("=" * 80)
    print("MIGRATION 010: Update automation level enum values")
    print("=" * 80)

    conn = op.get_bind()

    # Step 1: Add new enum values to the type (must be done outside transaction)
    print("  Step 1: Adding new enum values...")

    # Commit current transaction and add enum values outside of transaction
    conn.execute(sa.text("COMMIT"))
    conn.execute(sa.text("ALTER TYPE automationlevel ADD VALUE IF NOT EXISTS 'monitor_only'"))
    conn.execute(sa.text("ALTER TYPE automationlevel ADD VALUE IF NOT EXISTS 'auto_ban'"))
    print("  ✅ Added 'monitor_only' and 'auto_ban' to enum type")

    # Start a new transaction for data updates
    conn.execute(sa.text("BEGIN"))

    # Step 2: Update customers table: alert_only -> monitor_only
    result = conn.execute(sa.text("""
        UPDATE customers
        SET automation_level = 'monitor_only'
        WHERE automation_level = 'alert_only'
    """))
    print(f"  ✅ Updated {result.rowcount} customers: alert_only -> monitor_only")

    # Step 3: Update customers table: full_auto -> auto_ban
    result = conn.execute(sa.text("""
        UPDATE customers
        SET automation_level = 'auto_ban'
        WHERE automation_level = 'full_auto'
    """))
    print(f"  ✅ Updated {result.rowcount} customers: full_auto -> auto_ban")

    # Step 4: Update customer_config table: alert_only -> monitor_only
    result = conn.execute(sa.text("""
        UPDATE customer_config
        SET automation_level = 'monitor_only'
        WHERE automation_level = 'alert_only'
    """))
    print(f"  ✅ Updated {result.rowcount} customer_config: alert_only -> monitor_only")

    # Step 5: Update customer_config table: full_auto -> auto_ban
    result = conn.execute(sa.text("""
        UPDATE customer_config
        SET automation_level = 'auto_ban'
        WHERE automation_level = 'full_auto'
    """))
    print(f"  ✅ Updated {result.rowcount} customer_config: full_auto -> auto_ban")

    print("=" * 80)
    print("  Note: Old enum values 'alert_only' and 'full_auto' are still in the type")
    print("  They cannot be removed without recreating the enum, but they are no longer used.")
    print("=" * 80)


def downgrade():
    """Revert automation level enum values to old names."""

    conn = op.get_bind()

    # Revert customers table: monitor_only -> alert_only
    conn.execute(sa.text("""
        UPDATE customers
        SET automation_level = 'alert_only'
        WHERE automation_level = 'monitor_only'
    """))

    # Revert customers table: auto_ban -> full_auto
    conn.execute(sa.text("""
        UPDATE customers
        SET automation_level = 'full_auto'
        WHERE automation_level = 'auto_ban'
    """))

    # Revert customer_config table: monitor_only -> alert_only
    conn.execute(sa.text("""
        UPDATE customer_config
        SET automation_level = 'alert_only'
        WHERE automation_level = 'monitor_only'
    """))

    # Revert customer_config table: auto_ban -> full_auto
    conn.execute(sa.text("""
        UPDATE customer_config
        SET automation_level = 'full_auto'
        WHERE automation_level = 'auto_ban'
    """))
