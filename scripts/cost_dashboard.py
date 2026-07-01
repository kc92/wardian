"""
Cost tracking dashboard for AI moderation.
Displays cost metrics, pre-filter effectiveness, and usage statistics.
"""

import sys
import os
from decimal import Decimal

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import datetime, timedelta
from sqlalchemy import func
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def display_cost_dashboard():
    """Display comprehensive cost and usage dashboard."""

    from ai-backend.src.db.database import get_db
    from ai-backend.src.db.models import ModerationLog, UsageTracking

    db = next(get_db())

    print("=" * 80)
    print(" AI MODERATION COST DASHBOARD")
    print("=" * 80)
    print()

    # Overall Statistics
    print("📊 OVERALL STATISTICS")
    print("-" * 80)

    total_logs = db.query(func.count(ModerationLog.id)).scalar() or 0
    filtered_pre_llm = db.query(func.count(ModerationLog.id)).filter(
        ModerationLog.filtered_pre_llm == True
    ).scalar() or 0
    llm_calls = total_logs - filtered_pre_llm

    print(f"Total Messages Processed: {total_logs:,}")
    print(f"Pre-filtered Messages:    {filtered_pre_llm:,} ({filtered_pre_llm/total_logs*100:.1f}%)" if total_logs > 0 else "Pre-filtered Messages:    0 (0.0%)")
    print(f"LLM API Calls:            {llm_calls:,} ({llm_calls/total_logs*100:.1f}%)" if total_logs > 0 else "LLM API Calls:            0 (0.0%)")
    print()

    # Cost Analysis
    print("💰 COST ANALYSIS")
    print("-" * 80)

    total_cost = db.query(func.sum(ModerationLog.llm_cost_usd)).scalar() or Decimal("0")
    avg_cost_per_llm = (total_cost / llm_calls) if llm_calls > 0 else Decimal("0")
    avg_cost_per_message = (total_cost / total_logs) if total_logs > 0 else Decimal("0")

    print(f"Total LLM Cost:           ${float(total_cost):.6f}")
    print(f"Avg Cost per LLM Call:    ${float(avg_cost_per_llm):.6f}")
    print(f"Avg Cost per Message:     ${float(avg_cost_per_message):.6f}")
    print()

    # Target validation
    target_cost = 0.001
    status = "✅ PASS" if float(avg_cost_per_message) < target_cost else "❌ FAIL"
    print(f"Target: <${target_cost:.6f} per message")
    print(f"Status: {status}")
    print()

    # Action Breakdown
    print("⚖️ ACTION BREAKDOWN")
    print("-" * 80)

    actions = db.query(
        ModerationLog.final_action,
        func.count(ModerationLog.id)
    ).group_by(ModerationLog.final_action).all()

    for action, count in actions:
        percentage = (count / total_logs * 100) if total_logs > 0 else 0
        print(f"{action.upper():10s}: {count:5d} ({percentage:5.1f}%)")
    print()

    # Category Breakdown
    print("📁 CATEGORY BREAKDOWN")
    print("-" * 80)

    categories = db.query(
        ModerationLog.ai_category,
        func.count(ModerationLog.id)
    ).filter(
        ModerationLog.ai_category != None
    ).group_by(ModerationLog.ai_category).all()

    for category, count in categories:
        percentage = (count / total_logs * 100) if total_logs > 0 else 0
        cat_display = category if category else "none"
        print(f"{cat_display:15s}: {count:5d} ({percentage:5.1f}%)")
    print()

    # Performance Metrics
    print("⚡ PERFORMANCE METRICS")
    print("-" * 80)

    avg_processing_time = db.query(
        func.avg(ModerationLog.processing_time_ms)
    ).scalar() or 0

    p95_processing_time = db.query(
        func.percentile_cont(0.95).within_group(
            ModerationLog.processing_time_ms
        )
    ).scalar() or 0

    print(f"Avg Processing Time:      {int(avg_processing_time)}ms")
    print(f"p95 Processing Time:      {int(p95_processing_time)}ms")
    print()

    # Target validation
    target_time = 2000  # 2 seconds
    status = "✅ PASS" if int(p95_processing_time) < target_time else "❌ FAIL"
    print(f"Target: <{target_time}ms (p95)")
    print(f"Status: {status}")
    print()

    # Recent Activity (Last 24 hours)
    print("📅 RECENT ACTIVITY (Last 24 Hours)")
    print("-" * 80)

    yesterday = datetime.utcnow() - timedelta(days=1)
    recent_logs = db.query(func.count(ModerationLog.id)).filter(
        ModerationLog.created_at >= yesterday
    ).scalar() or 0

    recent_cost = db.query(func.sum(ModerationLog.llm_cost_usd)).filter(
        ModerationLog.created_at >= yesterday
    ).scalar() or Decimal("0")

    print(f"Messages (24h):           {recent_logs:,}")
    print(f"LLM Cost (24h):           ${float(recent_cost):.6f}")
    print()

    # Customer Usage
    print("👥 CUSTOMER USAGE")
    print("-" * 80)

    usage = db.query(UsageTracking).all()

    if usage:
        for u in usage[:5]:  # Show top 5
            print(f"Customer {u.customer_id}:")
            print(f"  Messages:     {u.messages_analyzed:,}")
            print(f"  Pre-filtered: {u.filtered_pre_llm:,}")
            print(f"  LLM Cost:     ${float(u.llm_cost_usd):.6f}")
            print()
    else:
        print("No usage data available")
        print()

    # Pre-filter Effectiveness
    print("🎯 PRE-FILTER EFFECTIVENESS")
    print("-" * 80)

    if total_logs > 0:
        filter_rate = (filtered_pre_llm / total_logs) * 100
        cost_savings = filtered_pre_llm * 0.0003  # Estimated $0.0003 per LLM call saved

        print(f"Filter Rate:              {filter_rate:.1f}%")
        print(f"Estimated Cost Savings:   ${cost_savings:.6f}")
        print()

        target_filter_rate = 90
        status = "✅ PASS" if filter_rate >= target_filter_rate else "⚠️ LOW"
        print(f"Target: >{target_filter_rate}% pre-filtered")
        print(f"Status: {status}")
        print()

    # Summary
    print("=" * 80)
    print(" SUMMARY")
    print("=" * 80)
    print()

    all_pass = (
        float(avg_cost_per_message) < 0.001 and
        int(p95_processing_time) < 2000 and
        (filtered_pre_llm / total_logs * 100 >= 90 if total_logs > 0 else False)
    )

    if all_pass:
        print("✅ All targets met! System performing optimally.")
    else:
        print("⚠️ Some targets not met. Review metrics above.")

    print()
    print(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print("=" * 80)


if __name__ == "__main__":
    try:
        display_cost_dashboard()
    except Exception as e:
        logger.error(f"Failed to generate dashboard: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
