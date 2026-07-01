# Database Quick Start Guide

**For Other Agents:** Get started with the database in 5 minutes!

---

## 1. Start Database (30 seconds)

```bash
cd "C:\Users\kaine\Downloads\Coding Projects\AI Moderator"
docker-compose up -d
```

Wait 10 seconds for PostgreSQL to start.

---

## 2. Load Schema & Test Data (1 minute)

```bash
# Load schema
docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/create_schema.sql

# Load test data
docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/seed_test_data.sql
```

---

## 3. Test API Keys (READY TO USE)

### Customer 1 (Starter Tier - Trial)
```
sk_test_starter_key_12345678901234567890
```

### Customer 2 (Growth Tier - Active)
```
sk_test_growth_key_98765432109876543210
```

### Customer 3 (Enterprise Tier - Active)
```
sk_test_enterprise_key_abcdefghij1234567890
```

---

## 4. Test Dashboard Credentials

**Any admin email + password:**
```
Email: admin@example.com
Password: password123
```

---

## 5. Connection String

```bash
DATABASE_URL=postgresql://aimod:dev_password@localhost:5432/aimod_development
```

---

## 6. Quick Python Test

```python
from src.db.database import get_db_context
from src.db.crud import get_customer_by_api_key

# Test API key authentication
with get_db_context() as db:
    customer = get_customer_by_api_key(db, "sk_test_starter_key_12345678901234567890")
    print(f"✅ Customer: {customer.email}, Tier: {customer.tier.value}")
```

---

## 7. Verify Setup

```bash
# Connect to database
docker exec -it aimod_postgres psql -U aimod -d aimod_development

# List tables
\dt

# Check customers
SELECT id, email, tier, status FROM customers;

# Exit
\q
```

Expected: 3 customers shown.

---

## 8. Common CRUD Operations

### Get Customer by API Key (for authentication)
```python
from src.db.crud import get_customer_by_api_key

customer = get_customer_by_api_key(db, api_key)
```

### Create Moderation Log
```python
from src.db.crud import create_moderation_log
from decimal import Decimal

log = create_moderation_log(
    db,
    customer_id=1,
    player_uuid="550e8400-e29b-41d4-a716-446655440000",
    player_name="TestPlayer",
    message="Hello world!",
    ai_category="clean",
    ai_severity=1,
    ai_confidence=Decimal("0.95"),
    recommended_action="none",
    final_action="none"
)
```

### Get Customer Config
```python
from src.db.crud import get_customer_config

config = get_customer_config(db, customer_id)
print(f"Automation: {config.automation_level.value}")
print(f"Threshold: {config.confidence_threshold}")
```

### Update Player History
```python
from src.db.crud import update_player_history

history = update_player_history(
    db,
    customer_id=1,
    player_uuid="550e8400-e29b-41d4-a716-446655440000",
    player_name="TestPlayer",
    action="warn"
)
```

---

## 9. Full Documentation

For complete documentation, see:
- **Setup Guide:** `ai-backend/DATABASE_README.md` (600+ lines)
- **Implementation Report:** `DATABASE_IMPLEMENTATION_REPORT.md`
- **Schema Design:** `docs/specifications/03-database-design.md`

---

## 10. Troubleshooting

**Can't connect to database?**
```bash
docker-compose ps  # Check if running
docker-compose logs postgres  # Check logs
docker-compose restart postgres  # Restart
```

**Port 5432 already in use?**
```bash
# Edit docker-compose.yml
ports:
  - "5433:5432"  # Use different host port

# Update connection string
DATABASE_URL=postgresql://aimod:dev_password@localhost:5433/aimod_development
```

**Need to reset database?**
```bash
docker-compose down -v  # WARNING: Deletes all data
docker-compose up -d
# Then reload schema and test data
```

---

**Database is ready! Start building!** 🚀
