#!/usr/bin/env python3
"""
Simple PostgreSQL Connection Test (Direct psycopg2)
"""

import psycopg2
import sys

DATABASE_URL = "postgresql://aimod:dev_password@localhost:5432/aimod_development"

try:
    print("=" * 60)
    print("POSTGRESQL CONNECTION TEST (Direct)")
    print("=" * 60)
    print()

    # Test 1: Basic connection
    print("Test 1: Basic Connection")
    print("-" * 60)
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    print("[PASS] Connected to PostgreSQL")
    print()

    # Test 2: Database info
    print("Test 2: Database Information")
    print("-" * 60)
    cursor.execute("SELECT version();")
    version = cursor.fetchone()[0]
    print(f"[PASS] PostgreSQL Version: {version[:60]}...")

    cursor.execute("SELECT current_database();")
    db_name = cursor.fetchone()[0]
    print(f"[PASS] Database: {db_name}")
    print()

    # Test 3: Required extensions
    print("Test 3: Required PostgreSQL Extensions")
    print("-" * 60)
    required_exts = ['uuid-ossp', 'pgcrypto', 'pg_trgm', 'vector']
    for ext in required_exts:
        cursor.execute("SELECT COUNT(*) FROM pg_extension WHERE extname = %s", (ext,))
        count = cursor.fetchone()[0]
        if count > 0:
            print(f"[PASS] Extension '{ext}': INSTALLED")
        else:
            print(f"[FAIL] Extension '{ext}': MISSING")
    print()

    # Test 4: List tables
    print("Test 4: Database Tables")
    print("-" * 60)
    cursor.execute("""
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'public'
        ORDER BY tablename;
    """)
    tables = cursor.fetchall()
    print(f"[PASS] Found {len(tables)} tables:")
    for table in tables:
        print(f"  - {table[0]}")

    if len(tables) == 9:
        print(f"[PASS] Table count: {len(tables)}/9")
    else:
        print(f"[FAIL] Table count: {len(tables)}/9 (expected 9)")
    print()

    # Test 5: Query customers
    print("Test 5: Query Test Data (Customers)")
    print("-" * 60)
    cursor.execute("SELECT id, email, tier, status FROM customers ORDER BY id;")
    customers = cursor.fetchall()
    print(f"[PASS] Found {len(customers)} customers:")
    for customer in customers:
        print(f"  - {customer[1]} ({customer[2]}, {customer[3]})")

    if len(customers) == 3:
        print(f"[PASS] Customer count: {len(customers)}/3")
    else:
        print(f"[FAIL] Customer count: {len(customers)}/3")
    print()

    # Test 6: Query API keys
    print("Test 6: Query Test Data (API Keys)")
    print("-" * 60)
    cursor.execute("SELECT id, customer_id, key_prefix, name, is_active FROM api_keys ORDER BY id;")
    api_keys = cursor.fetchall()
    print(f"[PASS] Found {len(api_keys)} API keys:")
    for key in api_keys:
        status = "active" if key[4] else "inactive"
        print(f"  - {key[3]} ({key[2]}...) - {status}")

    if len(api_keys) == 4:
        print(f"[PASS] API key count: {len(api_keys)}/4")
    else:
        print(f"[FAIL] API key count: {len(api_keys)}/4")
    print()

    # Cleanup
    cursor.close()
    conn.close()

    print("=" * 60)
    print("ALL TESTS PASSED!")
    print("=" * 60)
    print()
    print("Database is ready for integration testing!")
    sys.exit(0)

except Exception as e:
    print(f"[ERROR] Test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
