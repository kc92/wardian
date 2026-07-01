"""
Data Archival Module
Version: 1.0.0
Created: 2025-11-07

Handles archival of old moderation logs to keep the main table performant.

Features:
- Archive logs older than retention period (default: 90 days)
- Batch processing to avoid locking
- Transaction-safe with rollback on error
- Metrics tracking for monitoring
- Dry-run mode for testing
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from sqlalchemy import func, select, delete, insert
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from .models import ModerationLog, ModerationLogArchive
from .database import get_db

logger = logging.getLogger(__name__)


class ArchivalStats:
    """Statistics for an archival run."""

    def __init__(self):
        self.total_examined = 0
        self.total_archived = 0
        self.total_deleted = 0
        self.batches_processed = 0
        self.errors = 0
        self.start_time = datetime.utcnow()
        self.end_time = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert stats to dictionary."""
        duration = (self.end_time or datetime.utcnow()) - self.start_time
        return {
            "total_examined": self.total_examined,
            "total_archived": self.total_archived,
            "total_deleted": self.total_deleted,
            "batches_processed": self.batches_processed,
            "errors": self.errors,
            "duration_seconds": duration.total_seconds(),
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
        }


def archive_old_moderation_logs(
    db: Session,
    retention_days: int = 90,
    batch_size: int = 1000,
    dry_run: bool = False,
    customer_id: Optional[int] = None
) -> ArchivalStats:
    """
    Archive moderation logs older than retention period.

    Args:
        db: Database session
        retention_days: Number of days to retain in main table (default: 90)
        batch_size: Number of records to process per batch (default: 1000)
        dry_run: If True, only count records without archiving (default: False)
        customer_id: Optional customer_id to archive only specific customer's logs

    Returns:
        ArchivalStats: Statistics about the archival run

    Example:
        >>> from src.db.database import get_db
        >>> from src.db.archival import archive_old_moderation_logs
        >>>
        >>> db = next(get_db())
        >>> stats = archive_old_moderation_logs(db, retention_days=90, dry_run=True)
        >>> print(f"Would archive {stats.total_examined} records")
    """
    stats = ArchivalStats()

    # Calculate cutoff date
    cutoff_date = datetime.utcnow() - timedelta(days=retention_days)

    logger.info(
        f"{'DRY RUN: ' if dry_run else ''}Starting archival of moderation logs "
        f"older than {cutoff_date.isoformat()} ({retention_days} days)"
    )

    try:
        # Build query for old records
        query = db.query(ModerationLog).filter(
            ModerationLog.created_at < cutoff_date
        )

        # Filter by customer if specified
        if customer_id:
            query = query.filter(ModerationLog.customer_id == customer_id)
            logger.info(f"Filtering by customer_id: {customer_id}")

        # Count total records to archive
        stats.total_examined = query.count()

        if stats.total_examined == 0:
            logger.info("No records to archive")
            stats.end_time = datetime.utcnow()
            return stats

        logger.info(f"Found {stats.total_examined} records to archive")

        if dry_run:
            logger.info(f"DRY RUN: Would archive {stats.total_examined} records in batches of {batch_size}")
            stats.end_time = datetime.utcnow()
            return stats

        # Process in batches to avoid locking entire table
        while True:
            try:
                # Fetch batch of old records
                old_logs = query.limit(batch_size).all()

                if not old_logs:
                    break  # No more records to archive

                # Copy to archive table
                archive_records = []
                for log in old_logs:
                    archive_record = {
                        'id': log.id,
                        'customer_id': log.customer_id,
                        'server_fk_id': log.server_fk_id,
                        'player_uuid': log.player_uuid,
                        'player_name': log.player_name,
                        'message': log.message,
                        'ai_category': log.ai_category,
                        'ai_severity': log.ai_severity,
                        'ai_confidence': log.ai_confidence,
                        'ai_reasoning': log.ai_reasoning,
                        'recommended_action': log.recommended_action,
                        'final_action': log.final_action,
                        'filtered_pre_llm': log.filtered_pre_llm,
                        'llm_cost_usd': log.llm_cost_usd,
                        'processing_time_ms': log.processing_time_ms,
                        'player_context': log.player_context,
                        'manual_review_required': log.manual_review_required,
                        'manual_review_status': log.manual_review_status,
                        'manual_reviewed_by': log.manual_reviewed_by,
                        'manual_reviewed_at': log.manual_reviewed_at,
                        'created_at': log.created_at,
                        'archived_at': datetime.utcnow()
                    }
                    archive_records.append(archive_record)

                # Bulk insert into archive
                db.execute(
                    insert(ModerationLogArchive),
                    archive_records
                )

                # Delete from main table (using IDs)
                log_ids = [log.id for log in old_logs]
                db.execute(
                    delete(ModerationLog).where(ModerationLog.id.in_(log_ids))
                )

                # Commit transaction
                db.commit()

                # Update stats
                stats.total_archived += len(archive_records)
                stats.total_deleted += len(log_ids)
                stats.batches_processed += 1

                logger.info(
                    f"Archived batch {stats.batches_processed}: "
                    f"{len(archive_records)} records "
                    f"(Total: {stats.total_archived}/{stats.total_examined})"
                )

            except SQLAlchemyError as e:
                stats.errors += 1
                logger.error(f"Error archiving batch {stats.batches_processed + 1}: {e}")
                db.rollback()

                # Stop on repeated errors
                if stats.errors >= 5:
                    logger.error("Too many errors, stopping archival")
                    break

                continue

        stats.end_time = datetime.utcnow()

        logger.info(
            f"Archival complete: {stats.total_archived} records archived, "
            f"{stats.total_deleted} deleted, {stats.batches_processed} batches, "
            f"{stats.errors} errors, "
            f"duration: {(stats.end_time - stats.start_time).total_seconds():.2f}s"
        )

        return stats

    except Exception as e:
        stats.errors += 1
        stats.end_time = datetime.utcnow()
        logger.error(f"Fatal error during archival: {e}")
        db.rollback()
        raise


def get_archival_candidates_count(
    db: Session,
    retention_days: int = 90,
    customer_id: Optional[int] = None
) -> int:
    """
    Count how many records are eligible for archival.

    Args:
        db: Database session
        retention_days: Number of days to retain (default: 90)
        customer_id: Optional customer_id filter

    Returns:
        int: Number of records eligible for archival
    """
    cutoff_date = datetime.utcnow() - timedelta(days=retention_days)

    query = db.query(func.count(ModerationLog.id)).filter(
        ModerationLog.created_at < cutoff_date
    )

    if customer_id:
        query = query.filter(ModerationLog.customer_id == customer_id)

    return query.scalar() or 0


def get_archive_table_stats(db: Session) -> Dict[str, Any]:
    """
    Get statistics about archived data.

    Args:
        db: Database session

    Returns:
        dict: Statistics including:
            - total_archived: Total records in archive
            - oldest_record: Date of oldest archived record
            - newest_record: Date of newest archived record
            - total_size_estimate: Estimated size in MB
    """
    try:
        # Count total archived records
        total_archived = db.query(func.count(ModerationLogArchive.id)).scalar() or 0

        # Get date range
        date_stats = db.query(
            func.min(ModerationLogArchive.created_at).label('oldest'),
            func.max(ModerationLogArchive.created_at).label('newest')
        ).first()

        # Estimate table size (rough calculation: ~2KB per record)
        estimated_size_mb = (total_archived * 2) / 1024

        return {
            "total_archived": total_archived,
            "oldest_record": date_stats.oldest.isoformat() if date_stats.oldest else None,
            "newest_record": date_stats.newest.isoformat() if date_stats.newest else None,
            "estimated_size_mb": round(estimated_size_mb, 2)
        }

    except Exception as e:
        logger.error(f"Error getting archive stats: {e}")
        return {
            "total_archived": 0,
            "error": str(e)
        }


def delete_old_archives(
    db: Session,
    archive_retention_days: int = 365,
    batch_size: int = 5000,
    dry_run: bool = False
) -> Dict[str, int]:
    """
    Delete very old archived records (for compliance or storage limits).

    Args:
        db: Database session
        archive_retention_days: Keep archives for this many days (default: 365)
        batch_size: Number of records to delete per batch
        dry_run: If True, only count without deleting

    Returns:
        dict: Statistics with total_examined and total_deleted
    """
    cutoff_date = datetime.utcnow() - timedelta(days=archive_retention_days)

    logger.info(
        f"{'DRY RUN: ' if dry_run else ''}Deleting archives "
        f"older than {cutoff_date.isoformat()} ({archive_retention_days} days)"
    )

    # Count records
    total_examined = db.query(func.count(ModerationLogArchive.id)).filter(
        ModerationLogArchive.created_at < cutoff_date
    ).scalar() or 0

    if total_examined == 0:
        logger.info("No old archives to delete")
        return {"total_examined": 0, "total_deleted": 0}

    logger.info(f"Found {total_examined} old archives")

    if dry_run:
        logger.info(f"DRY RUN: Would delete {total_examined} archive records")
        return {"total_examined": total_examined, "total_deleted": 0}

    # Delete in batches
    total_deleted = 0
    while True:
        result = db.execute(
            delete(ModerationLogArchive)
            .where(ModerationLogArchive.created_at < cutoff_date)
            .execution_options(synchronize_session=False)
        )

        deleted = result.rowcount
        if deleted == 0:
            break

        db.commit()
        total_deleted += deleted
        logger.info(f"Deleted batch: {deleted} records (Total: {total_deleted}/{total_examined})")

        if deleted < batch_size:
            break  # Last batch

    logger.info(f"Archive deletion complete: {total_deleted} records deleted")

    return {
        "total_examined": total_examined,
        "total_deleted": total_deleted
    }


logger.info("Data archival module loaded")
