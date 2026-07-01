#!/usr/bin/env python3
"""Fix API key hashes in database"""

import sys
sys.path.append('ai-backend')

import bcrypt
from src.db.database import get_db
from src.db.models import ApiKey

# The actual full API keys from the seed data
api_keys = {
    "sk_test_starter": "sk_test_starter_key_12345678901234567890",
    "sk_test_growth": "sk_test_growth_key_98765432109876543210",
    "sk_test_growth2": "sk_test_growth_old_key_abcdefghij1234567890",  # Inactive
    "sk_test_enterp": "sk_test_enterprise_key_abcdefghij1234567890",
}

db = next(get_db())

try:
    for key_prefix, full_key in api_keys.items():
        # Find the API key by prefix
        api_key = db.query(ApiKey).filter(ApiKey.key_prefix == key_prefix).first()

        if api_key:
            # Generate proper bcrypt hash
            key_hash = bcrypt.hashpw(full_key.encode(), bcrypt.gensalt()).decode()

            # Update the hash
            api_key.key_hash = key_hash
            print(f"Updated {key_prefix}: {key_hash[:30]}...")
        else:
            print(f"NOT FOUND: {key_prefix}")

    # Commit changes
    db.commit()
    print("\nAll API key hashes updated successfully!")

except Exception as e:
    db.rollback()
    print(f"Error: {e}")
finally:
    db.close()
