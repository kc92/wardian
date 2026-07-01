#!/usr/bin/env python3
"""Test API key lookup directly"""

import sys
sys.path.append('ai-backend')

from src.db.database import get_db
from src.db.crud import get_customer_by_api_key

# Test with the actual API key
test_key = "sk_test_starter_key_12345678901234567890"

db = next(get_db())
customer = get_customer_by_api_key(db, test_key)

if customer:
    print(f"SUCCESS: Found customer {customer.email} (ID: {customer.id})")
    print(f"   Tier: {customer.tier}")
    print(f"   Status: {customer.status}")
else:
    print(f"FAILED: No customer found for API key {test_key[:20]}...")

    # Let's debug - check what's in the database
    from src.db.models import ApiKey
    all_keys = db.query(ApiKey).all()
    print(f"\nFound {len(all_keys)} API keys in database:")
    for key in all_keys:
        print(f"  - ID {key.id}: {key.key_prefix} (active: {key.is_active})")

        # Try to verify the key manually
        import bcrypt
        if bcrypt.checkpw(test_key.encode(), key.key_hash.encode()):
            print(f"    [MATCH] This key matches!")
        else:
            print(f"    [NO MATCH] Key doesn't match")

db.close()
