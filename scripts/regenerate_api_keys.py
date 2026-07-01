"""
Script to help customers regenerate API keys after SHA-256 migration.
Run manually per customer or provide self-service endpoint.

Usage:
    python scripts/regenerate_api_keys.py <customer_email> [key_name]

Examples:
    python scripts/regenerate_api_keys.py john@example.com "Production Key"
    python scripts/regenerate_api_keys.py jane@acme.com
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.db.database import SessionLocal
from src.db.crud import create_api_key, get_customer_by_email


def regenerate_customer_key(customer_email: str, key_name: str = "Production Key"):
    """
    Generate a new API key for a customer.

    Args:
        customer_email: Customer's email address
        key_name: Name for the new key
    """
    db = SessionLocal()

    try:
        # Find customer
        customer = get_customer_by_email(db, customer_email)
        if not customer:
            print(f"ERROR: Customer with email {customer_email} not found")
            return

        # Determine prefix based on environment
        prefix = "sk_live"  # or "sk_test" for test keys

        # Create new API key
        api_key_obj, plaintext_key = create_api_key(
            db=db,
            customer_id=customer.id,
            name=key_name,
            description=f"Generated during SHA-256 migration on 2025-10-25",
            prefix=prefix
        )

        # Clear rotation flag if it exists
        if hasattr(customer, 'requires_key_rotation'):
            customer.requires_key_rotation = False
            db.commit()

        print(f"""
========================================
NEW API KEY GENERATED
========================================
Customer: {customer.email}
Customer ID: {customer.id}
Tier: {customer.tier.value}
Key ID: {api_key_obj.id}
Key Name: {key_name}

API Key: {plaintext_key}

IMPORTANT: Save this key now!
It will NOT be shown again.

Integration Instructions:
1. Update your plugin configuration:
   - Open plugins/AIGameModerator/config.yml
   - Replace 'api-key' with the new key above

2. Restart your Minecraft server

3. Test the integration:
   curl -X POST https://your-api-url/v1/moderate \\
     -H "Authorization: Bearer {plaintext_key}" \\
     -H "Content-Type: application/json" \\
     -d '{{"message": "test", "player": {{"uuid": "test", "name": "test"}}, "timestamp": "2025-10-25T00:00:00Z"}}'

Security Notes:
- This key uses SHA-256 hashing (10-50x faster than bcrypt)
- Keep this key secure - treat it like a password
- Never commit this key to version control
- Rotate keys regularly for security
========================================
        """)

        return plaintext_key

    except Exception as e:
        print(f"ERROR: Failed to generate key: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


def regenerate_all_customer_keys():
    """
    Regenerate API keys for all customers that require rotation.
    Use with caution - will generate new keys for many customers.
    """
    db = SessionLocal()

    try:
        from src.db.models import Customer

        # Get all customers requiring key rotation
        customers = db.query(Customer).filter(
            Customer.requires_key_rotation == True
        ).all()

        print(f"Found {len(customers)} customers requiring key rotation")

        for customer in customers:
            print(f"\nProcessing customer: {customer.email}")
            regenerate_customer_key(customer.email, "Production Key (SHA-256 Migration)")

        print(f"\n========================================")
        print(f"Successfully regenerated keys for {len(customers)} customers")
        print(f"========================================")

    except Exception as e:
        print(f"ERROR: Failed to regenerate keys: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("""
AI Moderator - API Key Regeneration Tool
========================================

Usage:
    python regenerate_api_keys.py <customer_email> [key_name]
    python regenerate_api_keys.py --all

Options:
    <customer_email>    Email address of customer to regenerate key for
    [key_name]          Optional name for the new key (default: "Production Key")
    --all               Regenerate keys for all customers requiring rotation

Examples:
    python regenerate_api_keys.py john@example.com
    python regenerate_api_keys.py jane@acme.com "Production API Key"
    python regenerate_api_keys.py --all
        """)
        sys.exit(1)

    if sys.argv[1] == "--all":
        regenerate_all_customer_keys()
    else:
        email = sys.argv[1]
        key_name = sys.argv[2] if len(sys.argv) > 2 else "Production Key"
        regenerate_customer_key(email, key_name)
