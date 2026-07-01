# AI Game Moderator - Database Setup Guide

**Version:** 1.0.0
**Created:** 2025-10-24
**Database Engineer:** Agent 3

---

## Table of Contents

1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Database Schema](#database-schema)
4. [Setup Instructions](#setup-instructions)
5. [Running Migrations](#running-migrations)
6. [Test Data](#test-data)
7. [Connection Details](#connection-details)
8. [CRUD Operations](#crud-operations)
9. [Testing](#testing)
10. [Troubleshooting](#troubleshooting)

---

## Overview

The AI Game Moderator uses **PostgreSQL 15+** with the **pgvector** extension for storing moderation data, customer configurations, and RAG embeddings.

### Technology Stack

- **Database:** PostgreSQL 15+ (via Docker)
- **ORM:** SQLAlchemy 2.0+
- **Migrations:** Alembic
- **Vector Extension:** pgvector (for RAG embeddings)
- **Caching:** Redis 7.x (in docker-compose)

### Key Features

- Multi-tenant architecture (customer isolation via `customer_id`)
- Vector embeddings for RAG knowledge base
- Automatic player history tracking
- Comprehensive audit logging
- Foreign key constraints with cascade delete
- Optimized indexes for performance

---

## Quick Start

### 1. Start PostgreSQL with Docker

```bash
# From project root
cd "C:\Users\kaine\Downloads\Coding Projects\AI Moderator"

# Start PostgreSQL and pgAdmin
docker-compose up -d

# Verify containers are running
docker-compose ps
```

### 2. Install Python Dependencies

```bash
cd ai-backend
pip install -r requirements.txt
```

### 3. Set Environment Variables

```bash
# Create .env file
cp .env.example .env

# Edit .env and set:
# DATABASE_URL=postgresql://aimod:dev_password@localhost:5432/aimod_development
```

### 4. Run Database Schema

```bash
# Option A: Using SQL script directly
docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/create_schema.sql

# Option B: Using Alembic migrations (recommended)
cd ai-backend
alembic upgrade head
```

### 5. Seed Test Data

```bash
# Load test data
docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/seed_test_data.sql
```

### 6. Verify Setup

```bash
# Connect to database
docker exec -it aimod_postgres psql -U aimod -d aimod_development

# List tables
\dt

# Check test data
SELECT * FROM customers;
\q
```

---

## Database Schema

### Core Tables

#### 1. **customers**
Stores customer account information.

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| email | VARCHAR(255) | Unique email address |
| tier | customer_tier | Subscription tier (starter, growth, enterprise) |
| tier_limit_messages | INTEGER | Monthly message limit |
| status | customer_status | Account status (active, suspended, trial, canceled) |
| stripe_customer_id | VARCHAR(255) | Stripe customer ID |
| created_at | TIMESTAMP | Account creation time |

#### 2. **api_keys**
API authentication keys (bcrypt hashed).

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| customer_id | INTEGER | Foreign key to customers |
| key_hash | VARCHAR(255) | bcrypt hash of API key |
| key_prefix | VARCHAR(16) | First 16 chars for identification |
| name | VARCHAR(100) | User-friendly name |
| is_active | BOOLEAN | Active status |
| created_at | TIMESTAMP | Creation time |
| last_used_at | TIMESTAMP | Last usage time |

#### 3. **customer_config**
Per-customer moderation configuration.

| Column | Type | Description |
|--------|------|-------------|
| customer_id | INTEGER | Primary key and foreign key |
| automation_level | automation_level | Level of automation |
| server_rules | TEXT | Custom server rules |
| custom_blocked_words | JSONB | Array of blocked words |
| confidence_threshold | DECIMAL(3,2) | AI confidence threshold (0.0-1.0) |
| pre_filter_config | JSONB | Pre-filter settings |

#### 4. **moderation_logs**
All moderation events (high volume).

| Column | Type | Description |
|--------|------|-------------|
| id | BIGSERIAL | Primary key |
| customer_id | INTEGER | Foreign key to customers |
| player_uuid | VARCHAR(36) | Player UUID |
| player_name | VARCHAR(16) | Player name |
| message | TEXT | Chat message |
| timestamp | TIMESTAMP | Message timestamp |
| ai_category | VARCHAR(50) | Violation category |
| ai_severity | INTEGER | Severity (1-10) |
| ai_confidence | DECIMAL(3,2) | AI confidence (0.0-1.0) |
| recommended_action | VARCHAR(20) | AI recommendation |
| final_action | VARCHAR(20) | Actual action taken |
| filtered_pre_llm | BOOLEAN | Pre-filter flag |

#### 5. **player_history**
Aggregated player statistics.

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| customer_id | INTEGER | Foreign key to customers |
| player_uuid | VARCHAR(36) | Player UUID |
| total_messages | INTEGER | Total messages sent |
| total_violations | INTEGER | Total violations |
| warnings_count | INTEGER | Warning count |
| mutes_count | INTEGER | Mute count |
| kicks_count | INTEGER | Kick count |
| bans_count | INTEGER | Ban count |

### Relationships

```
customers (1) ──< (N) api_keys
customers (1) ──< (1) customer_config
customers (1) ──< (N) usage_tracking
customers (1) ──< (N) moderation_logs
customers (1) ──< (N) player_history
customers (1) ──< (N) admin_users
customers (1) ──< (N) manual_reviews
moderation_logs (1) ──< (0..1) manual_reviews
```

---

## Setup Instructions

### Docker Compose Services

**PostgreSQL Service:**
- **Container:** `aimod_postgres`
- **Port:** 5432
- **Database:** aimod_development
- **User:** aimod
- **Password:** dev_password
- **Extensions:** pgvector, uuid-ossp, pgcrypto, pg_trgm

**pgAdmin Service:**
- **Container:** `aimod_pgadmin`
- **Port:** 5050
- **Email:** admin@aimod.local
- **Password:** admin

### Accessing pgAdmin

1. Open browser to http://localhost:5050
2. Login with `admin@aimod.local` / `admin`
3. Add server:
   - Name: AI Moderator Dev
   - Host: postgres (Docker network)
   - Port: 5432
   - Database: aimod_development
   - Username: aimod
   - Password: dev_password

### Manual Database Creation

If you need to create the database manually:

```bash
# Connect to PostgreSQL
docker exec -it aimod_postgres psql -U aimod

# Create database
CREATE DATABASE aimod_development;

# Connect to new database
\c aimod_development

# Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "vector";

\q
```

---

## Running Migrations

### Alembic Setup

Alembic is configured to manage database schema changes.

**Configuration:**
- `alembic.ini` - Alembic configuration
- `alembic/env.py` - Environment setup
- `alembic/versions/` - Migration files

### Common Alembic Commands

```bash
# From ai-backend directory

# Check current database version
alembic current

# Show migration history
alembic history

# Upgrade to latest version
alembic upgrade head

# Downgrade one version
alembic downgrade -1

# Create new migration (auto-generate)
alembic revision --autogenerate -m "Description of changes"

# Create new migration (empty template)
alembic revision -m "Description of changes"
```

### Creating the Initial Migration

```bash
cd ai-backend

# Generate initial migration from models
alembic revision --autogenerate -m "Initial schema"

# Review the generated migration file in alembic/versions/

# Apply the migration
alembic upgrade head
```

### Migration Best Practices

1. Always review auto-generated migrations before applying
2. Test migrations on development database first
3. Create backups before running migrations in production
4. Use descriptive migration messages
5. Never edit applied migrations - create new ones instead

---

## Test Data

### Test Customers

After running `seed_test_data.sql`, you'll have 3 test customers:

| ID | Email | Tier | Status | API Key |
|----|-------|------|--------|---------|
| 1 | test@example.com | starter | trial | sk_test_starter_key_12345678901234567890 |
| 2 | growth@example.com | growth | active | sk_test_growth_key_98765432109876543210 |
| 3 | enterprise@example.com | enterprise | active | sk_test_enterprise_key_abcdefghij1234567890 |

### Test API Keys

**For Agent 1 (Backend API Testing):**

```bash
# Customer 1 (Starter)
API_KEY="sk_test_starter_key_12345678901234567890"

# Customer 2 (Growth)
API_KEY="sk_test_growth_key_98765432109876543210"

# Customer 3 (Enterprise)
API_KEY="sk_test_enterprise_key_abcdefghij1234567890"
```

**Usage Example:**

```bash
curl -X POST http://localhost:8000/api/v1/moderate \
  -H "Authorization: Bearer sk_test_starter_key_12345678901234567890" \
  -H "Content-Type: application/json" \
  -d '{
    "player_uuid": "550e8400-e29b-41d4-a716-446655440000",
    "player_name": "TestPlayer",
    "message": "Hello everyone!"
  }'
```

### Test Dashboard Credentials

All admin users have the same test password:

| Email | Password | Customer | Role |
|-------|----------|----------|------|
| admin@example.com | password123 | test@example.com | owner |
| owner@growth.com | password123 | growth@example.com | owner |
| moderator@growth.com | password123 | growth@example.com | moderator |
| admin@enterprise.com | password123 | enterprise@example.com | owner |

**⚠️ WARNING:** These are test credentials for development only. NEVER use in production!

---

## Connection Details

### Connection String Format

```
postgresql://username:password@host:port/database
```

### Environment-Specific Connection Strings

**Development (Local):**
```bash
DATABASE_URL=postgresql://aimod:dev_password@localhost:5432/aimod_development
```

**Development (Docker Container):**
```bash
DATABASE_URL=postgresql://aimod:dev_password@postgres:5432/aimod_development
```

**Testing:**
```bash
DATABASE_URL=postgresql://aimod:dev_password@localhost:5432/aimod_test
```

**Production (Railway.app):**
```bash
DATABASE_URL=postgresql://user:password@host.railway.app:5432/aimod_production
```

### Connection Pool Configuration

Set via environment variables:

```bash
DB_POOL_SIZE=5           # Number of permanent connections
DB_MAX_OVERFLOW=10       # Additional connections when needed
DB_POOL_TIMEOUT=30       # Seconds to wait for connection
DB_POOL_RECYCLE=3600     # Recycle connections after 1 hour
```

---

## CRUD Operations

### Python Usage Examples

#### Get Customer by API Key

```python
from src.db.database import get_db_context
from src.db.crud import get_customer_by_api_key

with get_db_context() as db:
    customer = get_customer_by_api_key(db, "sk_test_starter_key_12345678901234567890")
    if customer:
        print(f"Customer: {customer.email}, Tier: {customer.tier}")
```

#### Create Moderation Log

```python
from src.db.database import get_db_context
from src.db.crud import create_moderation_log
from decimal import Decimal

with get_db_context() as db:
    log = create_moderation_log(
        db,
        customer_id=1,
        player_uuid="550e8400-e29b-41d4-a716-446655440000",
        player_name="TestPlayer",
        message="This is a test message",
        ai_category="clean",
        ai_severity=1,
        ai_confidence=Decimal("0.95"),
        recommended_action="none",
        final_action="none",
        filtered_pre_llm=False,
        llm_cost_usd=Decimal("0.00002")
    )
    print(f"Created log ID: {log.id}")
```

#### Update Player History

```python
from src.db.database import get_db_context
from src.db.crud import update_player_history

with get_db_context() as db:
    history = update_player_history(
        db,
        customer_id=1,
        player_uuid="550e8400-e29b-41d4-a716-446655440000",
        player_name="TestPlayer",
        action="warn"
    )
    print(f"Total violations: {history.total_violations}")
```

#### Increment Usage

```python
from src.db.database import get_db_context
from src.db.crud import increment_usage
from decimal import Decimal

with get_db_context() as db:
    usage = increment_usage(
        db,
        customer_id=1,
        messages_analyzed=1,
        filtered_pre_llm=False,
        llm_cost=Decimal("0.00002")
    )
    print(f"Total messages: {usage.messages_analyzed}")
```

---

## Testing

### Running Tests

```bash
cd ai-backend

# Run all database tests
pytest tests/test_database.py -v

# Run with coverage
pytest tests/test_database.py --cov=src/db --cov-report=html

# Run specific test
pytest tests/test_database.py::test_create_customer -v
```

### Test Database

Tests use SQLite in-memory database for speed. To test against PostgreSQL:

1. Create test database:
   ```bash
   docker exec -it aimod_postgres psql -U aimod -c "CREATE DATABASE aimod_test;"
   ```

2. Set test database URL:
   ```bash
   export TEST_DATABASE_URL=postgresql://aimod:dev_password@localhost:5432/aimod_test
   ```

3. Run tests:
   ```bash
   pytest tests/test_database.py -v
   ```

### Health Checks

```python
from src.db.database import check_database_connection, get_database_info, check_required_extensions

# Check connection
is_healthy = check_database_connection()
print(f"Database healthy: {is_healthy}")

# Get database info
info = get_database_info()
print(f"Database: {info['database']}")
print(f"Version: {info['version']}")
print(f"Pool size: {info['pool']['size']}")

# Check extensions
extensions = check_required_extensions()
print(f"Extensions: {extensions}")
```

---

## Troubleshooting

### Common Issues

#### 1. Cannot connect to PostgreSQL

**Error:** `psycopg2.OperationalError: could not connect to server`

**Solutions:**
```bash
# Check if container is running
docker-compose ps

# Check container logs
docker-compose logs postgres

# Restart containers
docker-compose restart

# Verify port is not in use
netstat -an | grep 5432
```

#### 2. Extension not found

**Error:** `ERROR: extension "vector" is not available`

**Solution:**
```bash
# Use pgvector image
docker-compose down
docker-compose up -d

# Manually install extension
docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "CREATE EXTENSION vector;"
```

#### 3. Alembic migration fails

**Error:** `Target database is not up to date`

**Solution:**
```bash
# Check current version
alembic current

# Check history
alembic history

# Stamp database to specific version
alembic stamp head

# Or downgrade and re-upgrade
alembic downgrade base
alembic upgrade head
```

#### 4. Permission denied

**Error:** `permission denied for table customers`

**Solution:**
```bash
# Grant permissions
docker exec -it aimod_postgres psql -U aimod -d aimod_development
GRANT ALL ON ALL TABLES IN SCHEMA public TO aimod;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO aimod;
\q
```

#### 5. Port already in use

**Error:** `Bind for 0.0.0.0:5432 failed: port is already allocated`

**Solution:**
```bash
# Check what's using port 5432
netstat -an | grep 5432

# Option 1: Stop other PostgreSQL
sudo systemctl stop postgresql

# Option 2: Change port in docker-compose.yml
ports:
  - "5433:5432"  # Use 5433 on host

# Update connection string
DATABASE_URL=postgresql://aimod:dev_password@localhost:5433/aimod_development
```

### Useful Commands

```bash
# View all containers
docker ps -a

# View container logs
docker logs aimod_postgres

# Restart database
docker-compose restart postgres

# Access PostgreSQL shell
docker exec -it aimod_postgres psql -U aimod -d aimod_development

# Backup database
docker exec aimod_postgres pg_dump -U aimod aimod_development > backup.sql

# Restore database
docker exec -i aimod_postgres psql -U aimod -d aimod_development < backup.sql

# Reset database (WARNING: deletes all data)
docker exec -it aimod_postgres psql -U aimod -c "DROP DATABASE aimod_development;"
docker exec -it aimod_postgres psql -U aimod -c "CREATE DATABASE aimod_development;"
docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/create_schema.sql
```

---

## Next Steps

1. **For Agent 1 (Backend API):** Use test API keys to implement authentication
2. **For Agent 2 (AI Engine):** Database models are ready for moderation logging
3. **For Agent 4 (Frontend Dashboard):** Admin credentials ready for login implementation
4. **For Agent 5 (Minecraft Plugin):** API keys available for testing plugin integration

---

## Support

**Database Specification:** `docs/specifications/03-database-design.md`
**Schema Files:** `scripts/database/`
**Model Definitions:** `ai-backend/src/db/models.py`
**CRUD Operations:** `ai-backend/src/db/crud.py`

For questions or issues, refer to the database design specification document.

---

**Database Foundation Complete** ✅
