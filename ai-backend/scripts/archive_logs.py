#!/usr/bin/env python3
"""
Moderation Logs Archival Script
Version: 1.0.0
Created: 2025-11-07

CLI tool for archiving old moderation logs to keep the main table performant.

Usage:
    # Dry run (see what would be archived)
    python scripts/archive_logs.py --dry-run

    # Archive logs older than 90 days (default)
    python scripts/archive_logs.py

    # Archive logs older than 60 days
    python scripts/archive_logs.py --retention-days 60

    # Archive specific customer's logs
    python scripts/archive_logs.py --customer-id 123

    # View archive statistics
    python scripts/archive_logs.py --stats

    # Delete very old archives (older than 1 year)
    python scripts/archive_logs.py --delete-old-archives --archive-retention-days 365 --dry-run

Setup as cron job (recommended):
    # Run daily at 2 AM
    0 2 * * * cd /path/to/ai-backend && python scripts/archive_logs.py >> /var/log/archival.log 2>&1

Environment Variables:
    DATABASE_URL: PostgreSQL connection string
"""

import sys
import os
import argparse
import logging
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from src.db.database import get_db
from src.db.archival import (
    archive_old_moderation_logs,
    get_archival_candidates_count,
    get_archive_table_stats,
    delete_old_archives
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def print_banner():
    """Print script banner."""
    print("=" * 80)
    print("Wardian AI Moderator - Moderation Logs Archival")
    print("=" * 80)
    print()


def show_stats(db):
    """Show current archival statistics."""
    print("\n" + "=" * 80)
    print("ARCHIVE STATISTICS")
    print("=" * 80)

    # Main table stats
    candidates_30 = get_archival_candidates_count(db, retention_days=30)
    candidates_60 = get_archival_candidates_count(db, retention_days=60)
    candidates_90 = get_archival_candidates_count(db, retention_days=90)

    print("\nMain Table (moderation_logs):")
    print(f"  Records older than 30 days: {candidates_30:,}")
    print(f"  Records older than 60 days: {candidates_60:,}")
    print(f"  Records older than 90 days: {candidates_90:,}")

    # Archive table stats
    archive_stats = get_archive_table_stats(db)
    print("\nArchive Table (moderation_logs_archive):")
    print(f"  Total archived records: {archive_stats['total_archived']:,}")
    print(f"  Oldest record: {archive_stats.get('oldest_record', 'N/A')}")
    print(f"  Newest record: {archive_stats.get('newest_record', 'N/A')}")
    print(f"  Estimated size: {archive_stats.get('estimated_size_mb', 0):.2f} MB")

    print()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Archive old moderation logs to improve database performance",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        '--retention-days',
        type=int,
        default=90,
        help='Number of days to retain in main table (default: 90)'
    )

    parser.add_argument(
        '--batch-size',
        type=int,
        default=1000,
        help='Number of records to process per batch (default: 1000)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Only show what would be archived without actually archiving'
    )

    parser.add_argument(
        '--customer-id',
        type=int,
        help='Archive only specific customer\'s logs'
    )

    parser.add_argument(
        '--stats',
        action='store_true',
        help='Show archive statistics and exit'
    )

    parser.add_argument(
        '--delete-old-archives',
        action='store_true',
        help='Delete very old archived records'
    )

    parser.add_argument(
        '--archive-retention-days',
        type=int,
        default=365,
        help='When deleting, keep archives for this many days (default: 365)'
    )

    args = parser.parse_args()

    print_banner()

    # Get database session
    db = next(get_db())

    try:
        # Show stats if requested
        if args.stats:
            show_stats(db)
            return 0

        # Delete old archives if requested
        if args.delete_old_archives:
            print(f"\n{'DRY RUN: ' if args.dry_run else ''}Deleting archives older than {args.archive_retention_days} days...")
            result = delete_old_archives(
                db,
                archive_retention_days=args.archive_retention_days,
                dry_run=args.dry_run
            )
            print(f"\nResults:")
            print(f"  Examined: {result['total_examined']:,} records")
            print(f"  Deleted: {result['total_deleted']:,} records")
            return 0

        # Archive old logs
        print(f"\n{'DRY RUN: ' if args.dry_run else ''}Archiving logs older than {args.retention_days} days...")

        if args.customer_id:
            print(f"Filtering by customer_id: {args.customer_id}")

        stats = archive_old_moderation_logs(
            db,
            retention_days=args.retention_days,
            batch_size=args.batch_size,
            dry_run=args.dry_run,
            customer_id=args.customer_id
        )

        # Print results
        print("\n" + "=" * 80)
        print("ARCHIVAL RESULTS")
        print("=" * 80)
        print(f"\nExamined: {stats.total_examined:,} records")
        print(f"Archived: {stats.total_archived:,} records")
        print(f"Deleted: {stats.total_deleted:,} records")
        print(f"Batches: {stats.batches_processed}")
        print(f"Errors: {stats.errors}")
        print(f"Duration: {(stats.end_time - stats.start_time).total_seconds():.2f} seconds")

        if args.dry_run:
            print("\n⚠️  This was a dry run. No records were actually archived.")
            print("   Run without --dry-run to perform actual archival.")
        else:
            print("\n✓ Archival completed successfully!")

        print()

        # Show updated stats
        if not args.dry_run and stats.total_archived > 0:
            show_stats(db)

        return 0

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        print(f"\n✗ Error: {e}")
        return 1

    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
