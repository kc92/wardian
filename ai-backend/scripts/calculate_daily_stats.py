#!/usr/bin/env python3
"""
Daily Statistics Calculation Script
Version: 1.0.0
Created: 2025-11-07

Pre-calculates daily analytics to optimize dashboard performance.

Usage:
    # Calculate stats for yesterday (default)
    python scripts/calculate_daily_stats.py

    # Calculate stats for specific date
    python scripts/calculate_daily_stats.py --date 2025-11-01

    # Calculate stats for date range
    python scripts/calculate_daily_stats.py --start-date 2025-10-01 --end-date 2025-10-31

    # Calculate stats for specific customer
    python scripts/calculate_daily_stats.py --customer-id 123

    # Force recalculation (overwrite existing stats)
    python scripts/calculate_daily_stats.py --force

Setup as cron job (recommended):
    # Run daily at 1 AM (calculate yesterday's stats)
    0 1 * * * cd /path/to/ai-backend && python scripts/calculate_daily_stats.py >> /var/log/daily-stats.log 2>&1
"""

import sys
import os
import argparse
import logging
from datetime import datetime, timedelta, date
from typing import Optional, List, Dict, Any
from decimal import Decimal

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import func, and_, cast, Date
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.db.models import ModerationLog, DailyStats, Customer, Server

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def calculate_stats_for_date(
    db: Session,
    target_date: date,
    customer_id: Optional[int] = None,
    server_id: Optional[int] = None,
    force: bool = False
) -> Dict[str, int]:
    """
    Calculate daily statistics for a specific date.

    Args:
        db: Database session
        target_date: Date to calculate stats for
        customer_id: Optional customer filter
        server_id: Optional server filter
        force: If True, recalculate even if stats exist

    Returns:
        dict: Statistics with inserted, updated, and skipped counts
    """
    stats_result = {
        "inserted": 0,
        "updated": 0,
        "skipped": 0,
        "errors": 0
    }

    # Get list of customers to process
    customers_query = db.query(Customer)
    if customer_id:
        customers_query = customers_query.filter(Customer.id == customer_id)

    customers = customers_query.all()

    if not customers:
        logger.warning(f"No customers found")
        return stats_result

    logger.info(f"Processing {len(customers)} customer(s) for {target_date}")

    for customer in customers:
        try:
            # Calculate customer-wide stats (server_id = NULL)
            _calculate_customer_stats(
                db, customer.id, target_date, force, stats_result
            )

            # Calculate per-server stats
            servers = db.query(Server).filter(Server.user_id == customer.id).all()
            for server in servers:
                _calculate_server_stats(
                    db, customer.id, server.id, target_date, force, stats_result
                )

        except Exception as e:
            logger.error(f"Error processing customer {customer.id}: {e}", exc_info=True)
            stats_result["errors"] += 1
            continue

    return stats_result


def _calculate_customer_stats(
    db: Session,
    customer_id: int,
    target_date: date,
    force: bool,
    stats_result: Dict[str, int]
):
    """Calculate customer-wide stats (all servers combined)."""

    # Check if stats already exist
    existing_stats = db.query(DailyStats).filter(
        DailyStats.customer_id == customer_id,
        DailyStats.server_id.is_(None),
        DailyStats.date == target_date
    ).first()

    if existing_stats and not force:
        logger.debug(f"Stats already exist for customer {customer_id} on {target_date}, skipping")
        stats_result["skipped"] += 1
        return

    # Query moderation logs for this date
    logs_query = db.query(ModerationLog).filter(
        ModerationLog.customer_id == customer_id,
        cast(ModerationLog.created_at, Date) == target_date
    )

    total_messages = logs_query.count()

    if total_messages == 0:
        logger.debug(f"No messages for customer {customer_id} on {target_date}")
        stats_result["skipped"] += 1
        return

    # Calculate aggregated statistics
    violation_query = logs_query.filter(ModerationLog.ai_category != 'clean')
    total_violations = violation_query.count()

    filtered_pre_llm = logs_query.filter(ModerationLog.filtered_pre_llm == True).count()
    sent_to_llm = total_messages - filtered_pre_llm

    # Action counts
    warnings = logs_query.filter(ModerationLog.final_action == 'warn').count()
    mutes = logs_query.filter(ModerationLog.final_action == 'mute').count()
    kicks = logs_query.filter(ModerationLog.final_action == 'kick').count()
    bans = logs_query.filter(ModerationLog.final_action == 'ban').count()

    # Category breakdown
    category_breakdown = {}
    categories = db.query(
        ModerationLog.ai_category,
        func.count(ModerationLog.id).label('count')
    ).filter(
        ModerationLog.customer_id == customer_id,
        cast(ModerationLog.created_at, Date) == target_date,
        ModerationLog.ai_category.isnot(None)
    ).group_by(ModerationLog.ai_category).all()

    for category, count in categories:
        if category:
            category_breakdown[category] = count

    # Cost and performance
    cost_agg = db.query(
        func.sum(ModerationLog.llm_cost_usd).label('total_cost'),
        func.avg(ModerationLog.processing_time_ms).label('avg_time')
    ).filter(
        ModerationLog.customer_id == customer_id,
        cast(ModerationLog.created_at, Date) == target_date
    ).first()

    total_llm_cost = float(cost_agg.total_cost) if cost_agg.total_cost else 0.0
    avg_processing_time = int(cost_agg.avg_time) if cost_agg.avg_time else 0

    # Player statistics
    unique_players = db.query(func.count(func.distinct(ModerationLog.player_uuid))).filter(
        ModerationLog.customer_id == customer_id,
        cast(ModerationLog.created_at, Date) == target_date
    ).scalar() or 0

    flagged_players = db.query(func.count(func.distinct(ModerationLog.player_uuid))).filter(
        ModerationLog.customer_id == customer_id,
        cast(ModerationLog.created_at, Date) == target_date,
        ModerationLog.ai_category != 'clean'
    ).scalar() or 0

    # Manual review statistics
    manual_reviews_required = logs_query.filter(ModerationLog.manual_review_required == True).count()
    manual_reviews_completed = logs_query.filter(ModerationLog.manual_reviewed_at.isnot(None)).count()

    # Calculate percentages
    violation_rate = (total_violations / total_messages * 100) if total_messages > 0 else 0
    prefilter_efficiency = (filtered_pre_llm / total_messages * 100) if total_messages > 0 else 0

    # Create or update stats record
    if existing_stats:
        # Update existing
        existing_stats.total_messages = total_messages
        existing_stats.total_violations = total_violations
        existing_stats.violation_rate = Decimal(str(round(violation_rate, 2)))
        existing_stats.filtered_pre_llm = filtered_pre_llm
        existing_stats.sent_to_llm = sent_to_llm
        existing_stats.prefilter_efficiency = Decimal(str(round(prefilter_efficiency, 2)))
        existing_stats.warnings_issued = warnings
        existing_stats.mutes_issued = mutes
        existing_stats.kicks_issued = kicks
        existing_stats.bans_issued = bans
        existing_stats.category_breakdown = category_breakdown
        existing_stats.total_llm_cost_usd = Decimal(str(round(total_llm_cost, 4)))
        existing_stats.avg_processing_time_ms = avg_processing_time
        existing_stats.unique_players = unique_players
        existing_stats.flagged_players = flagged_players
        existing_stats.manual_reviews_required = manual_reviews_required
        existing_stats.manual_reviews_completed = manual_reviews_completed
        existing_stats.updated_at = datetime.utcnow()

        stats_result["updated"] += 1
        logger.info(f"✓ Updated stats for customer {customer_id} on {target_date}")

    else:
        # Insert new
        new_stats = DailyStats(
            customer_id=customer_id,
            server_id=None,  # Customer-wide stats
            date=target_date,
            total_messages=total_messages,
            total_violations=total_violations,
            violation_rate=Decimal(str(round(violation_rate, 2))),
            filtered_pre_llm=filtered_pre_llm,
            sent_to_llm=sent_to_llm,
            prefilter_efficiency=Decimal(str(round(prefilter_efficiency, 2))),
            warnings_issued=warnings,
            mutes_issued=mutes,
            kicks_issued=kicks,
            bans_issued=bans,
            category_breakdown=category_breakdown,
            total_llm_cost_usd=Decimal(str(round(total_llm_cost, 4))),
            avg_processing_time_ms=avg_processing_time,
            unique_players=unique_players,
            flagged_players=flagged_players,
            manual_reviews_required=manual_reviews_required,
            manual_reviews_completed=manual_reviews_completed
        )

        db.add(new_stats)
        stats_result["inserted"] += 1
        logger.info(f"✓ Inserted stats for customer {customer_id} on {target_date}")

    db.commit()


def _calculate_server_stats(
    db: Session,
    customer_id: int,
    server_id: int,
    target_date: date,
    force: bool,
    stats_result: Dict[str, int]
):
    """Calculate per-server stats."""

    # Check if stats already exist
    existing_stats = db.query(DailyStats).filter(
        DailyStats.customer_id == customer_id,
        DailyStats.server_id == server_id,
        DailyStats.date == target_date
    ).first()

    if existing_stats and not force:
        logger.debug(f"Stats already exist for server {server_id} on {target_date}, skipping")
        stats_result["skipped"] += 1
        return

    # Query moderation logs for this server and date
    logs_query = db.query(ModerationLog).filter(
        ModerationLog.customer_id == customer_id,
        ModerationLog.server_fk_id == server_id,
        cast(ModerationLog.created_at, Date) == target_date
    )

    total_messages = logs_query.count()

    if total_messages == 0:
        logger.debug(f"No messages for server {server_id} on {target_date}")
        stats_result["skipped"] += 1
        return

    # Calculate aggregated statistics (same as customer stats)
    violation_query = logs_query.filter(ModerationLog.ai_category != 'clean')
    total_violations = violation_query.count()

    filtered_pre_llm = logs_query.filter(ModerationLog.filtered_pre_llm == True).count()
    sent_to_llm = total_messages - filtered_pre_llm

    # Action counts
    warnings = logs_query.filter(ModerationLog.final_action == 'warn').count()
    mutes = logs_query.filter(ModerationLog.final_action == 'mute').count()
    kicks = logs_query.filter(ModerationLog.final_action == 'kick').count()
    bans = logs_query.filter(ModerationLog.final_action == 'ban').count()

    # Category breakdown
    category_breakdown = {}
    categories = db.query(
        ModerationLog.ai_category,
        func.count(ModerationLog.id).label('count')
    ).filter(
        ModerationLog.customer_id == customer_id,
        ModerationLog.server_fk_id == server_id,
        cast(ModerationLog.created_at, Date) == target_date,
        ModerationLog.ai_category.isnot(None)
    ).group_by(ModerationLog.ai_category).all()

    for category, count in categories:
        if category:
            category_breakdown[category] = count

    # Cost and performance
    cost_agg = db.query(
        func.sum(ModerationLog.llm_cost_usd).label('total_cost'),
        func.avg(ModerationLog.processing_time_ms).label('avg_time')
    ).filter(
        ModerationLog.customer_id == customer_id,
        ModerationLog.server_fk_id == server_id,
        cast(ModerationLog.created_at, Date) == target_date
    ).first()

    total_llm_cost = float(cost_agg.total_cost) if cost_agg.total_cost else 0.0
    avg_processing_time = int(cost_agg.avg_time) if cost_agg.avg_time else 0

    # Player statistics
    unique_players = db.query(func.count(func.distinct(ModerationLog.player_uuid))).filter(
        ModerationLog.customer_id == customer_id,
        ModerationLog.server_fk_id == server_id,
        cast(ModerationLog.created_at, Date) == target_date
    ).scalar() or 0

    flagged_players = db.query(func.count(func.distinct(ModerationLog.player_uuid))).filter(
        ModerationLog.customer_id == customer_id,
        ModerationLog.server_fk_id == server_id,
        cast(ModerationLog.created_at, Date) == target_date,
        ModerationLog.ai_category != 'clean'
    ).scalar() or 0

    # Manual review statistics
    manual_reviews_required = logs_query.filter(ModerationLog.manual_review_required == True).count()
    manual_reviews_completed = logs_query.filter(ModerationLog.manual_reviewed_at.isnot(None)).count()

    # Calculate percentages
    violation_rate = (total_violations / total_messages * 100) if total_messages > 0 else 0
    prefilter_efficiency = (filtered_pre_llm / total_messages * 100) if total_messages > 0 else 0

    # Create or update stats record
    if existing_stats:
        # Update existing
        existing_stats.total_messages = total_messages
        existing_stats.total_violations = total_violations
        existing_stats.violation_rate = Decimal(str(round(violation_rate, 2)))
        existing_stats.filtered_pre_llm = filtered_pre_llm
        existing_stats.sent_to_llm = sent_to_llm
        existing_stats.prefilter_efficiency = Decimal(str(round(prefilter_efficiency, 2)))
        existing_stats.warnings_issued = warnings
        existing_stats.mutes_issued = mutes
        existing_stats.kicks_issued = kicks
        existing_stats.bans_issued = bans
        existing_stats.category_breakdown = category_breakdown
        existing_stats.total_llm_cost_usd = Decimal(str(round(total_llm_cost, 4)))
        existing_stats.avg_processing_time_ms = avg_processing_time
        existing_stats.unique_players = unique_players
        existing_stats.flagged_players = flagged_players
        existing_stats.manual_reviews_required = manual_reviews_required
        existing_stats.manual_reviews_completed = manual_reviews_completed
        existing_stats.updated_at = datetime.utcnow()

        stats_result["updated"] += 1
        logger.info(f"✓ Updated stats for server {server_id} on {target_date}")

    else:
        # Insert new
        new_stats = DailyStats(
            customer_id=customer_id,
            server_id=server_id,
            date=target_date,
            total_messages=total_messages,
            total_violations=total_violations,
            violation_rate=Decimal(str(round(violation_rate, 2))),
            filtered_pre_llm=filtered_pre_llm,
            sent_to_llm=sent_to_llm,
            prefilter_efficiency=Decimal(str(round(prefilter_efficiency, 2))),
            warnings_issued=warnings,
            mutes_issued=mutes,
            kicks_issued=kicks,
            bans_issued=bans,
            category_breakdown=category_breakdown,
            total_llm_cost_usd=Decimal(str(round(total_llm_cost, 4))),
            avg_processing_time_ms=avg_processing_time,
            unique_players=unique_players,
            flagged_players=flagged_players,
            manual_reviews_required=manual_reviews_required,
            manual_reviews_completed=manual_reviews_completed
        )

        db.add(new_stats)
        stats_result["inserted"] += 1
        logger.info(f"✓ Inserted stats for server {server_id} on {target_date}")

    db.commit()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Calculate daily statistics for fast dashboard queries",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        '--date',
        type=str,
        help='Specific date to calculate stats for (YYYY-MM-DD), defaults to yesterday'
    )

    parser.add_argument(
        '--start-date',
        type=str,
        help='Start date for date range (YYYY-MM-DD)'
    )

    parser.add_argument(
        '--end-date',
        type=str,
        help='End date for date range (YYYY-MM-DD)'
    )

    parser.add_argument(
        '--customer-id',
        type=int,
        help='Calculate stats only for specific customer'
    )

    parser.add_argument(
        '--force',
        action='store_true',
        help='Recalculate stats even if they already exist'
    )

    args = parser.parse_args()

    print("=" * 80)
    print("Wardian AI Moderator - Daily Statistics Calculation")
    print("=" * 80)
    print()

    # Determine date range
    if args.start_date and args.end_date:
        start_date = datetime.strptime(args.start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(args.end_date, '%Y-%m-%d').date()
    elif args.date:
        start_date = datetime.strptime(args.date, '%Y-%m-%d').date()
        end_date = start_date
    else:
        # Default: yesterday
        yesterday = (datetime.utcnow() - timedelta(days=1)).date()
        start_date = yesterday
        end_date = yesterday

    logger.info(f"Calculating stats from {start_date} to {end_date}")

    if args.force:
        logger.info("Force mode enabled - will recalculate existing stats")

    # Get database session
    db = next(get_db())

    try:
        # Iterate over date range
        current_date = start_date
        total_stats = {
            "inserted": 0,
            "updated": 0,
            "skipped": 0,
            "errors": 0
        }

        while current_date <= end_date:
            logger.info(f"\nProcessing {current_date}...")

            stats = calculate_stats_for_date(
                db,
                current_date,
                customer_id=args.customer_id,
                force=args.force
            )

            # Accumulate totals
            for key in total_stats:
                total_stats[key] += stats[key]

            current_date += timedelta(days=1)

        # Print results
        print("\n" + "=" * 80)
        print("CALCULATION RESULTS")
        print("=" * 80)
        print(f"\nInserted: {total_stats['inserted']} new records")
        print(f"Updated: {total_stats['updated']} existing records")
        print(f"Skipped: {total_stats['skipped']} (already calculated)")
        print(f"Errors: {total_stats['errors']}")

        if total_stats["errors"] > 0:
            print("\n⚠️  Some errors occurred during calculation. Check logs.")
        elif total_stats["inserted"] + total_stats["updated"] > 0:
            print("\n✓ Statistics calculation completed successfully!")
        else:
            print("\n✓ No new statistics to calculate.")

        print()

        return 0 if total_stats["errors"] == 0 else 1

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        print(f"\n✗ Error: {e}")
        return 1

    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
