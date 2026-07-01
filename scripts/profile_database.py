#!/usr/bin/env python3
"""
Database profiling wrapper script.

This script executes the SQL profiling queries and generates a formatted report.

Usage:
    python scripts/profile_database.py [--output FILE]

Example:
    python scripts/profile_database.py --output db_profile_report.txt
"""

import argparse
import os
import sys
from datetime import datetime

# Add parent directory to path to import database utilities
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    from ai-backend.src.db.database import get_db, engine
    from sqlalchemy import text
except ImportError:
    print("Error: Could not import database modules.")
    print("Make sure you're running from the project root directory.")
    sys.exit(1)


def run_sql_file(sql_file: str, output_file: str = None):
    """Run SQL profiling script and optionally save output."""
    print(f"Running SQL profiling script: {sql_file}")
    print(f"Connecting to database...")

    # Use psql to run the SQL file for better formatting
    import subprocess

    # Get database URL from environment or use default
    db_url = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/ai_moderator"
    )

    # Parse database URL to extract connection parameters
    # Format: postgresql://user:password@host:port/database
    import re
    match = re.match(
        r"postgresql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)",
        db_url
    )

    if not match:
        print(f"Error: Invalid DATABASE_URL format: {db_url}")
        sys.exit(1)

    user, password, host, port, database = match.groups()

    # Set password environment variable for psql
    env = os.environ.copy()
    env["PGPASSWORD"] = password

    # Build psql command
    cmd = [
        "psql",
        "-h", host,
        "-p", port,
        "-U", user,
        "-d", database,
        "-f", sql_file,
    ]

    try:
        if output_file:
            # Run and capture output
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                # Save output to file
                with open(output_file, "w") as f:
                    f.write(f"Database Profiling Report\n")
                    f.write(f"Generated: {datetime.utcnow().isoformat()}Z\n")
                    f.write("=" * 80 + "\n\n")
                    f.write(result.stdout)

                print(f"\nReport saved to: {output_file}")
                print("\nSummary:")
                print(result.stdout[:500] + "...")
            else:
                print(f"Error running SQL profiling script:")
                print(result.stderr)
                sys.exit(1)
        else:
            # Run and display output directly
            result = subprocess.run(cmd, env=env)
            if result.returncode != 0:
                print("Error running SQL profiling script")
                sys.exit(1)

    except FileNotFoundError:
        print("\nError: 'psql' command not found.")
        print("Please install PostgreSQL client tools or run the SQL file manually:")
        print(f"  psql -U postgres -d ai_moderator -f {sql_file}")
        sys.exit(1)


def quick_profile():
    """Run a quick performance profile without full SQL script."""
    print("Running quick database profile...")
    print("=" * 70)

    from sqlalchemy.orm import Session

    with next(get_db()) as db:
        # Table sizes
        print("\nTable Sizes:")
        print("-" * 70)
        result = db.execute(text("""
            SELECT
                tablename,
                pg_size_pretty(pg_total_relation_size('public.'||tablename)) AS total_size,
                pg_size_pretty(pg_relation_size('public.'||tablename)) AS table_size
            FROM pg_tables
            WHERE schemaname = 'public'
            ORDER BY pg_total_relation_size('public.'||tablename) DESC
        """))
        for row in result:
            print(f"  {row[0]:30s} | Total: {row[1]:10s} | Table: {row[2]:10s}")

        # Cache hit ratio
        print("\nCache Hit Ratio:")
        print("-" * 70)
        result = db.execute(text("""
            SELECT
                CASE
                    WHEN sum(heap_blks_read) + sum(heap_blks_hit) = 0 THEN 0
                    ELSE ROUND((sum(heap_blks_hit)::numeric /
                               (sum(heap_blks_hit) + sum(heap_blks_read))) * 100, 2)
                END AS cache_hit_ratio
            FROM pg_statio_user_tables
        """))
        ratio = result.fetchone()[0]
        status = "EXCELLENT" if ratio >= 99 else ("GOOD" if ratio >= 95 else "POOR")
        print(f"  Cache Hit Ratio: {ratio}% ({status})")

        # Index usage
        print("\nTop 10 Most Used Indexes:")
        print("-" * 70)
        result = db.execute(text("""
            SELECT
                tablename,
                indexname,
                idx_scan,
                pg_size_pretty(pg_relation_size(indexrelid)) AS size
            FROM pg_stat_user_indexes
            WHERE schemaname = 'public'
            ORDER BY idx_scan DESC
            LIMIT 10
        """))
        for row in result:
            print(f"  {row[0]:25s} | {row[1]:35s} | Scans: {row[2]:8d} | Size: {row[3]}")

        # Connection count
        print("\nDatabase Connections:")
        print("-" * 70)
        result = db.execute(text("""
            SELECT state, count(*) as count
            FROM pg_stat_activity
            WHERE pid != pg_backend_pid()
            GROUP BY state
        """))
        for row in result:
            state = row[0] if row[0] else "idle"
            print(f"  {state:15s}: {row[1]}")

        # Dead tuples
        print("\nDead Tuple Analysis:")
        print("-" * 70)
        result = db.execute(text("""
            SELECT
                tablename,
                n_live_tup,
                n_dead_tup,
                CASE
                    WHEN n_live_tup > 0
                    THEN ROUND(100.0 * n_dead_tup / n_live_tup, 2)
                    ELSE 0
                END AS dead_pct
            FROM pg_stat_user_tables
            WHERE schemaname = 'public'
                AND n_dead_tup > 0
            ORDER BY n_dead_tup DESC
        """))
        for row in result:
            status = "NEEDS VACUUM" if row[3] > 20 else ("MONITOR" if row[3] > 10 else "OK")
            print(f"  {row[0]:25s} | Live: {row[1]:8d} | Dead: {row[2]:8d} | "
                  f"{row[3]:6.2f}% ({status})")

    print("\n" + "=" * 70)
    print("\nFor detailed profiling, run:")
    print("  python scripts/profile_database.py --full")


def main():
    parser = argparse.ArgumentParser(
        description="Profile database performance"
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Run full SQL profiling script (requires psql)",
    )
    parser.add_argument(
        "--output",
        help="Save output to file",
    )

    args = parser.parse_args()

    if args.full:
        # Run full SQL profiling script
        sql_file = os.path.join(
            os.path.dirname(__file__),
            "profile_db_queries.sql"
        )

        if not os.path.exists(sql_file):
            print(f"Error: SQL file not found: {sql_file}")
            sys.exit(1)

        run_sql_file(sql_file, args.output)
    else:
        # Run quick profile
        quick_profile()


if __name__ == "__main__":
    main()
