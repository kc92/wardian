# Docker Desktop Setup Guide

## Current Status
- Docker version: 28.3.3 (Installed)
- Docker Desktop: NOT RUNNING
- PostgreSQL container: Not started

## Start Docker Desktop

### Method 1: Start from Windows Start Menu
1. Press Windows key
2. Type "Docker Desktop"
3. Click on "Docker Desktop" application
4. Wait for Docker Desktop to fully start (30-60 seconds)
5. Look for the Docker icon in the system tray (bottom-right corner)
6. When ready, the icon will be steady (not animated)

### Method 2: Start from Command Line
```powershell
# Open PowerShell as Administrator
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
```

### Verify Docker is Running

After Docker Desktop starts, open a new terminal and run:

```bash
docker ps
```

Expected output (if no containers running):
```
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
```

If you see this output (not an error), Docker is running successfully!

## Start PostgreSQL and PgAdmin Services

Once Docker Desktop is running:

```bash
# Navigate to project directory
cd "C:\Users\kaine\Downloads\Coding Projects\AI Moderator"

# Start services (PostgreSQL + PgAdmin)
docker-compose up -d

# Wait 10-15 seconds for PostgreSQL to initialize
timeout /t 15

# Verify containers are running
docker-compose ps
```

Expected output:
```
NAME                IMAGE                       STATUS
aimod_pgadmin       dpage/pgadmin4:latest       Up X minutes
aimod_postgres      pgvector/pgvector:pg15      Up X minutes (healthy)
```

## Service Details

### PostgreSQL Database
- **Container Name:** aimod_postgres
- **Image:** pgvector/pgvector:pg15 (PostgreSQL 15 with vector extension)
- **Port:** 5432 (mapped to localhost:5432)
- **Database:** aimod_development
- **Username:** aimod
- **Password:** dev_password
- **Connection String:** postgresql://aimod:dev_password@localhost:5432/aimod_development

### PgAdmin (Database GUI)
- **Container Name:** aimod_pgadmin
- **Image:** dpage/pgadmin4:latest
- **Port:** 5050 (mapped to localhost:5050)
- **URL:** http://localhost:5050
- **Email:** admin@aimod.local
- **Password:** admin

## Verify PostgreSQL is Healthy

```bash
# Check container health status
docker inspect aimod_postgres --format='{{.State.Health.Status}}'
```

Expected output: `healthy`

### Manual Health Check

```bash
# Connect to PostgreSQL using psql
docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "SELECT 1;"
```

Expected output:
```
 ?column?
----------
        1
(1 row)
```

## Common Docker Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# View logs (all services)
docker-compose logs

# View logs (PostgreSQL only)
docker-compose logs postgres

# Follow logs in real-time
docker-compose logs -f postgres

# Restart services
docker-compose restart

# Check service status
docker-compose ps

# Remove all containers and volumes (WARNING: deletes data!)
docker-compose down -v
```

## Troubleshooting

### Issue: Docker Desktop won't start

**Solutions:**
1. Restart your computer
2. Check if Hyper-V is enabled (Windows Features)
3. Check if WSL 2 is installed and updated
4. Run Docker Desktop as Administrator

### Issue: Port 5432 already in use

**Solution:**
```bash
# Check what's using port 5432
netstat -ano | findstr :5432

# Option 1: Stop the other PostgreSQL service
# (Open Services.msc and stop PostgreSQL service if installed)

# Option 2: Change the port in docker-compose.yml
# Edit docker-compose.yml and change "5432:5432" to "5433:5432"
# Then use connection string: postgresql://aimod:dev_password@localhost:5433/aimod_development
```

### Issue: Container exits immediately

**Solution:**
```bash
# Check container logs for errors
docker-compose logs postgres

# Common causes:
# - Port conflict (see above)
# - Corrupt volume data (solution: docker-compose down -v)
# - Permission issues (solution: run Docker Desktop as Administrator)
```

### Issue: Cannot connect to database

**Checklist:**
1. Is Docker Desktop running? (`docker ps` should work)
2. Is container running? (`docker-compose ps` shows "Up" status)
3. Is container healthy? (`docker inspect aimod_postgres --format='{{.State.Health.Status}}'`)
4. Wait 15-20 seconds after starting (PostgreSQL needs time to initialize)
5. Check firewall isn't blocking port 5432

## Next Steps

After Docker services are running:
1. Load database schema: `docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/create_schema.sql`
2. Load test data: `docker exec -i aimod_postgres psql -U aimod -d aimod_development < scripts/database/seed_test_data.sql`
3. Verify data: `docker exec -it aimod_postgres psql -U aimod -d aimod_development -c "\dt"`

## Accessing PgAdmin GUI (Optional)

1. Open browser: http://localhost:5050
2. Login with:
   - Email: admin@aimod.local
   - Password: admin
3. Add server connection:
   - Host: postgres (container name in Docker network)
   - Port: 5432
   - Database: aimod_development
   - Username: aimod
   - Password: dev_password

## Container Data Persistence

Data is stored in Docker volumes:
- `aimod_postgres_data`: PostgreSQL database files
- `aimod_pgadmin_data`: PgAdmin configuration

These volumes persist even when containers are stopped. To completely remove data:
```bash
docker-compose down -v
```

WARNING: This will delete all database data!
