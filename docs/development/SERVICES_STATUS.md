# AI Game Moderator - Services Status

Last Updated: 2025-10-25
Environment: Development
Platform: Windows (win32)

## Service Overview

| Service | Status | Port | Container | Health |
|---------|--------|------|-----------|--------|
| PostgreSQL | RUNNING | 5432 | aimod_postgres | HEALTHY |
| PgAdmin | STOPPED | 5050 | aimod_pgadmin | EXITED |
| Python Backend | NOT STARTED | 8000 | N/A | N/A |
| Minecraft Server | NOT STARTED | 25565 | N/A | N/A |

## PostgreSQL Database

### Status: RUNNING

**Container Details:**
- **Name:** aimod_postgres
- **Image:** pgvector/pgvector:pg15
- **Port Mapping:** 5432:5432 (host:container)
- **Health Status:** HEALTHY
- **Network:** aimoderator_aimod_network

**Connection Details:**
```
Host:     localhost
Port:     5432
Database: aimod_development
Username: aimod
Password: dev_password

Connection String:
postgresql://aimod:dev_password@localhost:5432/aimod_development
```

**Database Statistics:**
- Tables: 9/9 (ALL PRESENT)
  - admin_users
  - api_keys
  - customer_config
  - customers
  - manual_reviews
  - moderation_logs
  - player_history
  - rag_embeddings
  - usage_tracking
- Extensions: 4/4 (ALL INSTALLED)
  - uuid-ossp (UUID generation)
  - pgcrypto (Cryptographic functions)
  - pg_trgm (Trigram fuzzy search)
  - vector (pgvector for RAG embeddings)
- Test Data: LOADED
  - 3 Customers (starter, growth, enterprise)
  - 4 API Keys (3 active, 1 inactive)

**Performance:**
- Pool size: 5 connections
- Max overflow: 10 connections
- Pool timeout: 30 seconds
- Connection recycle: 3600 seconds (1 hour)

### Quick Commands

```bash
# Check container status
docker ps | grep aimod_postgres

# Check health status
docker inspect aimod_postgres --format='{{.State.Health.Status}}'

# View logs
docker logs aimod_postgres

# View logs (follow mode)
docker logs -f aimod_postgres

# Connect to PostgreSQL CLI
docker exec -it aimod_postgres psql -U aimod -d aimod_development

# Run SQL query
docker exec aimod_postgres psql -U aimod -d aimod_development -c "SELECT COUNT(*) FROM customers;"

# List all tables
docker exec aimod_postgres psql -U aimod -d aimod_development -c "\dt"

# Describe a table
docker exec aimod_postgres psql -U aimod -d aimod_development -c "\d customers"
```

## PgAdmin (Optional GUI)

### Status: STOPPED (Non-critical)

**Container Details:**
- **Name:** aimod_pgadmin
- **Image:** dpage/pgadmin4:latest
- **Port Mapping:** 5050:80 (host:container)
- **Status:** Exited (not required for integration testing)

**Access Details (when running):**
```
URL:      http://localhost:5050
Email:    admin@aimod.local
Password: admin
```

**Note:** PgAdmin is optional and not required for development. Use it if you prefer a GUI over command-line tools.

### Restart PgAdmin (Optional)

```bash
docker start aimod_pgadmin
```

## Python Backend (FastAPI)

### Status: NOT STARTED

**Location:** `ai-backend/`

**Port:** 8000

**Start Command:**
```bash
cd ai-backend
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

**Environment Variables:**
Required file: `ai-backend/.env` (copy from `.env.example`)

**Prerequisites:**
- Python 3.11+
- Dependencies: `pip install -r requirements.txt`

**Health Check:**
```bash
curl http://localhost:8000/health
```

## Minecraft Plugin (Spigot/Paper)

### Status: NOT BUILT

**Location:** `minecraft-plugin/`

**Build Requirements:**
- Java 17 (INSTALLED)
- Maven 3.6+ (NOT INSTALLED - see MAVEN_INSTALLATION.md)

**Build Command:**
```bash
cd minecraft-plugin
mvn clean package
```

**Output:** `minecraft-plugin/target/ai-moderator-plugin-1.0.0-SNAPSHOT.jar`

**Minecraft Server Port:** 25565 (default)

## Docker Commands

### Start All Services

```bash
# Navigate to project root
cd "C:\Users\kaine\Downloads\Coding Projects\AI Moderator"

# Start containers
docker-compose up -d

# Verify running
docker-compose ps
```

### Stop All Services

```bash
docker-compose down
```

### Restart Services

```bash
docker-compose restart
```

### View Logs

```bash
# All services
docker-compose logs

# Specific service
docker-compose logs postgres

# Follow logs
docker-compose logs -f postgres
```

### Clean Up (WARNING: Deletes Data!)

```bash
# Stop and remove containers, networks, volumes
docker-compose down -v
```

## Common Issues & Solutions

### Issue: Port 5432 Already in Use

**Symptom:** Container fails to start with "port already allocated" error

**Solution:**
```bash
# Find what's using port 5432
netstat -ano | findstr :5432

# Option 1: Stop the conflicting service
docker stop <container-name>

# Option 2: Change port in docker-compose.yml
# Edit: "5433:5432" instead of "5432:5432"
# Then use: postgresql://aimod:dev_password@localhost:5433/aimod_development
```

### Issue: Docker Desktop Not Running

**Symptom:** Error "cannot connect to Docker daemon"

**Solution:**
```powershell
# Start Docker Desktop from Start Menu or:
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"

# Wait 30-60 seconds for startup, then verify:
docker ps
```

### Issue: Database Connection Failed

**Checklist:**
1. Is Docker Desktop running? `docker ps`
2. Is PostgreSQL container running? `docker ps | grep aimod_postgres`
3. Is container healthy? `docker inspect aimod_postgres --format='{{.State.Health.Status}}'`
4. Wait 15-20 seconds after starting (PostgreSQL needs initialization time)
5. Check logs for errors: `docker logs aimod_postgres`

### Issue: Maven Not Found

**Solution:** See `MAVEN_INSTALLATION.md` for installation instructions.

## Testing Database Connection

### Simple Connection Test (Recommended)

```bash
cd "C:\Users\kaine\Downloads\Coding Projects\AI Moderator"
python test_db_simple.py
```

### From Python Application

```python
import psycopg2

conn = psycopg2.connect(
    "postgresql://aimod:dev_password@localhost:5432/aimod_development"
)
cursor = conn.cursor()
cursor.execute("SELECT 1;")
print(cursor.fetchone())  # Should print: (1,)
cursor.close()
conn.close()
```

### From Command Line (psql)

```bash
# Using Docker exec
docker exec -it aimod_postgres psql -U aimod -d aimod_development

# Run a query
docker exec aimod_postgres psql -U aimod -d aimod_development -c "SELECT version();"
```

## Test API Keys (Development Only)

For integration testing, use these pre-seeded API keys:

| Customer | Tier | API Key | Status |
|----------|------|---------|--------|
| Customer 1 | Starter | `sk_test_starter_key_12345678901234567890` | Active |
| Customer 2 | Growth | `sk_test_growth_key_98765432109876543210` | Active |
| Customer 3 | Enterprise | `sk_test_enterprise_key_abcdefghij1234567890` | Active |

**WARNING:** These are test keys for development only. NEVER use in production!

## Test Dashboard Credentials (Development Only)

For accessing the admin dashboard (once implemented):

```
Email:    admin@example.com (or any admin user from seed data)
Password: password123
```

**WARNING:** Test credentials only! Change in production!

## Service Health Check Summary

Run this command to check all service statuses:

```bash
# Docker services
docker-compose ps

# PostgreSQL health
docker inspect aimod_postgres --format='{{.State.Health.Status}}'

# Database connection test
python test_db_simple.py

# Python backend (when running)
curl http://localhost:8000/health
```

## Port Mappings

| Port | Service | Purpose |
|------|---------|---------|
| 5432 | PostgreSQL | Database server |
| 5050 | PgAdmin | Database GUI (optional) |
| 8000 | Python Backend | FastAPI REST API |
| 25565 | Minecraft Server | Game server |

**Note:** Ensure no other services are using these ports.

## Data Persistence

Docker volumes are used for data persistence:

- `aimoderator_postgres_data`: PostgreSQL database files
- `aimoderator_pgadmin_data`: PgAdmin configuration

Data persists across container restarts but is deleted with `docker-compose down -v`.

## Next Steps for Integration Testing

1. **Ensure Docker is running:** See DOCKER_SETUP.md
2. **Install Maven:** See MAVEN_INSTALLATION.md
3. **Build Minecraft plugin:**
   ```bash
   cd minecraft-plugin
   mvn clean package
   ```
4. **Start Python backend:**
   ```bash
   cd ai-backend
   # Create .env from .env.example
   pip install -r requirements.txt
   python -m uvicorn src.main:app --reload --port 8000
   ```
5. **Set up Minecraft test server:**
   - Install Spigot/Paper 1.20.4
   - Copy plugin JAR to `plugins/` folder
   - Configure plugin with API key
   - Start server

## Monitoring & Logs

### View Container Logs

```bash
# All services
docker-compose logs --tail=100

# Specific service with timestamp
docker-compose logs -f --timestamps postgres

# Follow logs from specific service
docker-compose logs -f postgres
```

### Check Resource Usage

```bash
# Docker container stats
docker stats aimod_postgres

# Disk usage
docker system df
```

### Database Activity

```bash
# Active connections
docker exec aimod_postgres psql -U aimod -d aimod_development -c "SELECT count(*) FROM pg_stat_activity;"

# Current queries
docker exec aimod_postgres psql -U aimod -d aimod_development -c "SELECT pid, usename, state, query FROM pg_stat_activity WHERE state != 'idle';"
```

## Backup & Restore

### Backup Database

```bash
# Dump entire database
docker exec aimod_postgres pg_dump -U aimod aimod_development > backup.sql

# Backup with timestamp
docker exec aimod_postgres pg_dump -U aimod aimod_development > backup_$(date +%Y%m%d_%H%M%S).sql
```

### Restore Database

```bash
# Restore from backup
docker exec -i aimod_postgres psql -U aimod -d aimod_development < backup.sql
```

## Support & Documentation

- **Project Documentation:** See README.md
- **Maven Installation:** See MAVEN_INSTALLATION.md
- **Docker Setup:** See DOCKER_SETUP.md
- **Database Schema:** See scripts/database/create_schema.sql
- **Test Data:** See scripts/database/seed_test_data.sql

## Status Legend

- **RUNNING:** Service is active and responding
- **HEALTHY:** Container health check passing
- **STOPPED:** Service is not running
- **EXITED:** Container has terminated
- **NOT STARTED:** Service has not been launched yet
- **NOT INSTALLED:** Required software not present on system
