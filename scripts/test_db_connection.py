#!/usr/bin/env python3
"""
Test PostgreSQL Connection
Quick test script to verify database connectivity and data
"""

import sys
import os

# Add ai-backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ai-backend', 'src'))

try:
    from db.database import check_database_connection, get_database_info, check_required_extensions
    from db.database import get_db_context
    from db.models import Customer, ApiKey

    print("=" * 60)
    print("POSTGRESQL CONNECTION TEST")
    print("=" * 60)
    print()

    # Test 1: Basic connection
    print("Test 1: Basic Connection")
    print("-" * 60)
    is_healthy = check_database_connection()
    if is_healthy:
        print("[PASS] Database connection: HEALTHY")
    else:
        print("[FAIL] Database connection: FAILED")
        sys.exit(1)
    print()

    # Test 2: Database info
    print("Test 2: Database Information")
    print("-" * 60)
    db_info = get_database_info()
    if db_info.get('healthy'):
        print(f"[PASS] Database: {db_info.get('database')}")
        print(f"[PASS] Version: {db_info.get('version', 'N/A')[:50]}...")
        print(f"[PASS] Pool size: {db_info.get('pool', {}).get('size', 'N/A')}")
        print(f"[PASS] Pool checked out: {db_info.get('pool', {}).get('checked_out', 'N/A')}")
    else:
        print(f"[FAIL] Error: {db_info.get('error')}")
        sys.exit(1)
    print()

    # Test 3: Required extensions
    print("Test 3: Required PostgreSQL Extensions")
    print("-" * 60)
    extensions = check_required_extensions()
    all_present = True
    for ext, present in extensions.items():
        if ext == 'error':
            print(f"[FAIL] Error checking extensions: {present}")
            all_present = False
        elif present:
            print(f"[PASS] Extension '{ext}': INSTALLED")
        else:
            print(f"[FAIL] Extension '{ext}': MISSING")
            all_present = False

    if not all_present:
        sys.exit(1)
    print()

    # Test 4: Query customers
    print("Test 4: Query Test Data (Customers)")
    print("-" * 60)
    with get_db_context() as db:
        customers = db.query(Customer).all()
        print(f"[PASS] Found {len(customers)} customers:")
        for customer in customers:
            print(f"  - {customer.email} ({customer.tier}, {customer.status})")
    print()

    # Test 5: Query API keys
    print("Test 5: Query Test Data (API Keys)")
    print("-" * 60)
    with get_db_context() as db:
        api_keys = db.query(ApiKey).all()
        print(f"[PASS] Found {len(api_keys)} API keys:")
        for key in api_keys:
            status = "active" if key.is_active else "inactive"
            print(f"  - {key.name} ({key.key_prefix}...) - {status}")
    print()

    # Test 6: Verify counts
    print("Test 6: Verify Expected Data Counts")
    print("-" * 60)
    with get_db_context() as db:
        customer_count = db.query(Customer).count()
        api_key_count = db.query(ApiKey).count()

        if customer_count == 3:
            print(f"[PASS] Customers: {customer_count}/3")
        else:
            print(f"[FAIL] Customers: {customer_count}/3")
            all_present = False

        if api_key_count == 4:
            print(f"[PASS] API Keys: {api_key_count}/4")
        else:
            print(f"[FAIL] API Keys: {api_key_count}/4")
            all_present = False
    print()

    if all_present:
        print("=" * 60)
        print("ALL TESTS PASSED!")
        print("=" * 60)
        sys.exit(0)
    else:
        print("=" * 60)
        print("SOME TESTS FAILED!")
        print("=" * 60)
        sys.exit(1)

except ImportError as e:
    print(f"[ERROR] Import Error: {e}")
    print()
    print("Make sure dependencies are installed:")
    print("  cd ai-backend")
    print("  pip install -r requirements.txt")
    sys.exit(1)
except Exception as e:
    print(f"[ERROR] Unexpected Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
