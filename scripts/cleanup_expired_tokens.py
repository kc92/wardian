"""
Cleanup Expired Tokens Script

Removes expired entries from token_blacklist and refresh_tokens tables.
This housekeeping script should be run periodically (e.g., daily via cron).

Usage:
    python scripts/cleanup_expired_tokens.py [--dry-run]

Options:
    --dry-run    Show what would be deleted without actually deleting
"""

import sys
import os
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy.orm import Session

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from src.db.database import SessionLocal
from src.db.models import TokenBlacklist, RefreshToken
from src.api.auth_utils import cleanup_expired_blacklist_entries


def cleanup_expired_refresh_tokens(db: Session, dry_run: bool = False) -> int:
    """
    Remove expired refresh tokens from database.

    Args:
        db: Database session
        dry_run: If True, only count without deleting

    Returns:
        Number of tokens deleted (or that would be deleted in dry-run)
    """
    now = datetime.now(timezone.utc)

    # Query expired tokens
    expired_tokens = db.query(RefreshToken).filter(
        RefreshToken.expires_at <= now
    ).all()

    count = len(expired_tokens)

    if not dry_run and count > 0:
        # Delete expired tokens
        db.query(RefreshToken).filter(
            RefreshToken.expires_at <= now
        ).delete()
        db.commit()

    return count


def main():
    """Main cleanup function."""
    import argparse

    parser = argparse.ArgumentParser(description="Cleanup expired tokens")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting"
    )
    args = parser.parse_args()

    db = SessionLocal()

    try:
        print("=" * 80)
        print("TOKEN CLEANUP SCRIPT")
        print(f"Started: {datetime.now(timezone.utc).isoformat()}")
        if args.dry_run:
            print("Mode: DRY RUN (no changes will be made)")
        else:
            print("Mode: LIVE (changes will be committed)")
        print("=" * 80)
        print()

        # Cleanup expired blacklist entries
        print("Cleaning up expired blacklist entries...")
        blacklist_count = cleanup_expired_blacklist_entries(db) if not args.dry_run else \
            db.query(TokenBlacklist).filter(TokenBlacklist.expires_at <= datetime.now(timezone.utc)).count()

        if args.dry_run:
            print(f"  Would delete: {blacklist_count} blacklist entries")
        else:
            print(f"  ✓ Deleted: {blacklist_count} blacklist entries")

        # Cleanup expired refresh tokens
        print("\nCleaning up expired refresh tokens...")
        refresh_count = cleanup_expired_refresh_tokens(db, dry_run=args.dry_run)

        if args.dry_run:
            print(f"  Would delete: {refresh_count} refresh tokens")
        else:
            print(f"  ✓ Deleted: {refresh_count} refresh tokens")

        # Summary
        print()
        print("=" * 80)
        print("CLEANUP SUMMARY")
        print("=" * 80)
        print(f"Blacklist entries: {blacklist_count}")
        print(f"Refresh tokens: {refresh_count}")
        print(f"Total cleaned: {blacklist_count + refresh_count}")
        print()

        if args.dry_run:
            print("✓ Dry run completed successfully (no changes made)")
        else:
            print("✓ Cleanup completed successfully")

        print(f"Finished: {datetime.now(timezone.utc).isoformat()}")
        print("=" * 80)

    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        if not args.dry_run:
            db.rollback()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
