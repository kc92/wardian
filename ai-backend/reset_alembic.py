#!/usr/bin/env python3
"""
Alembic Reset Script for Railway Deployment

This script resets the Alembic version tracking table, allowing migrations
to run from scratch. Use this when you have a partially-migrated database
or need to re-run migrations.

Usage:
    python reset_alembic.py

Or run this SQL directly in Railway PostgreSQL:
    DROP TABLE IF EXISTS alembic_version;
"""

import os
import sys
from sqlalchemy import create_engine, text

def reset_alembic():
    """Reset Alembic version tracking table."""
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        print("ERROR: DATABASE_URL environment variable not set")
        print("\nTo reset manually, run this SQL in Railway PostgreSQL:")
        print("    DROP TABLE IF EXISTS alembic_version;")
        sys.exit(1)

    print("Resetting Alembic version tracking...")
    print(f"Database: {database_url.split('@')[1] if '@' in database_url else '***'}")
    print()

    try:
        engine = create_engine(database_url)

        with engine.connect() as conn:
            # Drop the alembic_version table
            conn.execute(text("DROP TABLE IF EXISTS alembic_version;"))
            conn.commit()
            print("✓ Alembic version table dropped successfully")

            # Verify it's gone
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_name = 'alembic_version'
                );
            """))
            exists = result.scalar()

            if not exists:
                print("✓ Verified: alembic_version table no longer exists")
            else:
                print("⚠ Warning: alembic_version table still exists")

        print()
        print("Next steps:")
        print("1. Redeploy your Railway service (or it will auto-deploy)")
        print("2. Migrations will run from scratch")
        print("3. Alembic will recreate the version table and track migrations")

    except Exception as e:
        print(f"ERROR: {e}")
        print("\nTo reset manually, run this SQL in Railway PostgreSQL:")
        print("    DROP TABLE IF EXISTS alembic_version;")
        sys.exit(1)

if __name__ == "__main__":
    print("=" * 60)
    print("Alembic Reset Script - Wardian Production")
    print("=" * 60)
    print()

    response = input("This will reset Alembic version tracking. Continue? (y/n): ")
    if response.lower() != 'y':
        print("Aborted.")
        sys.exit(0)

    reset_alembic()
