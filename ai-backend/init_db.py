#!/usr/bin/env python3
"""
Database initialization script for Railway deployment.
Creates necessary PostgreSQL extensions before running migrations.
"""

import os
import sys
from sqlalchemy import create_engine, text

def init_database():
    """Initialize database with required extensions."""
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        print("ERROR: DATABASE_URL environment variable not set")
        print("Skipping database initialization - migrations will handle it")
        return  # Don't exit, let migrations handle it

    print("Initializing database extensions...")

    try:
        # Create engine
        engine = create_engine(database_url)

        # Create pgvector extension
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
            conn.commit()
            print("✓ pgvector extension created/verified")

        print("✓ Database initialization complete!")

    except Exception as e:
        print(f"WARNING: Could not initialize database: {e}")
        print("Continuing - migrations will create required extensions")
        # Don't exit - migrations have CREATE EXTENSION statements too

if __name__ == "__main__":
    init_database()
