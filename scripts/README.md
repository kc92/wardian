# AI Moderator - Test Automation Scripts

This directory contains comprehensive test automation and utility scripts for Week 5 testing and ongoing development.

## Table of Contents

- [Overview](#overview)
- [Scripts](#scripts)
  - [1. Load Testing Script](#1-load-testing-script-load_test_moderationjs)
  - [2. Data Seeding Script](#2-data-seeding-script-seed_production_datapy)
  - [3. Test Runner Scripts](#3-test-runner-scripts-run_all_testssh--run_all_testsbat)
  - [4. Service Health Check](#4-service-health-check-check_servicespy)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Environment Variables](#environment-variables)
- [Troubleshooting](#troubleshooting)

---

## Overview

This automation suite provides scripts for:
- **Load Testing**: Test the moderation endpoint under realistic traffic
- **Data Seeding**: Generate realistic test data for development and demos
- **Test Execution**: Run all backend, integration, and dashboard tests
- **Health Checks**: Verify all services are running correctly

---

## Scripts

### 1. Load Testing Script (`load_test_moderation.js`)

**Purpose:** Test the `/v1/moderate` endpoint under various load conditions.

**Technology:** k6 (Grafana k6)

**Test Profile:**
- Ramp: 10 → 50 → 100 concurrent users
- Duration: 8 minutes total
- Thresholds: p50<1s, p95<2s, errors<1%

**Installation:**
```bash
# Install k6
# Windows (Chocolatey)
choco install k6

# macOS (Homebrew)
brew install k6

# Linux
sudo gpg -k
sudo gpg --no-default-keyring --keyring /usr/share/keyrings/k6-archive-keyring.gpg --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69
echo "deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main" | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update
sudo apt-get install k6

# Or download from: https://k6.io/docs/get-started/installation/
```

**Usage:**
```bash
# Basic run with default settings
k6 run scripts/load_test_moderation.js

# Custom virtual users and duration
k6 run --vus 50 --duration 5m scripts/load_test_moderation.js

# With custom API endpoint
API_BASE_URL=http://localhost:8000 k6 run scripts/load_test_moderation.js

# With custom API key
API_KEY=sk_test_your_key k6 run scripts/load_test_moderation.js

# Output results to JSON
k6 run --out json=results.json scripts/load_test_moderation.js
```

**Features:**
- Realistic message distribution: Clean (60%), Spam (20%), Toxic (15%), Profanity (5%)
- Action distribution: none (60%), warn (25%), mute (10%), kick (4%), ban (1%)
- 50 unique simulated players
- Custom metrics tracking
- Detailed summary report
- Color-coded output

**Expected Results:**
- ✓ p50 response time < 1000ms
- ✓ p95 response time < 2000ms
- ✓ Error rate < 1%

**Sample Output:**
```
==========================================================
LOAD TEST SUMMARY
==========================================================
Total Requests: 2847
Failed Requests: 0.14%
Response Time (p50): 342ms
Response Time (p95): 876ms
Response Time (p99): 1234ms
Error Rate: 0.14%
==========================================================
✓ All thresholds PASSED
==========================================================
```

---

### 2. Data Seeding Script (`seed_production_data.py`)

**Purpose:** Generate realistic moderation logs for testing and demos.

**Technology:** Python 3.8+

**Features:**
- 100+ realistic moderation logs (configurable)
- 20-30 unique players with random names
- 7 days of historical data
- Realistic action distribution
- Automatic player history updates
- PostgreSQL integration

**Installation:**
```bash
# Dependencies already in requirements.txt
cd ai-backend
pip install -r requirements.txt
```

**Usage:**
```bash
# Basic run (100 logs, customer_id=1, local database)
python scripts/seed_production_data.py

# Generate 500 logs
NUM_LOGS=500 python scripts/seed_production_data.py

# Seed for different customer
CUSTOMER_ID=2 NUM_LOGS=200 python scripts/seed_production_data.py

# Use custom database
DATABASE_URL="postgresql://user:pass@host:5432/dbname" python scripts/seed_production_data.py

# Windows
set NUM_LOGS=500
python scripts/seed_production_data.py
```

**Environment Variables:**
- `DATABASE_URL`: PostgreSQL connection string (default: local development)
- `CUSTOMER_ID`: Customer ID to seed data for (default: 1)
- `NUM_LOGS`: Number of logs to generate (default: 100)

**Data Distribution:**
- **Actions:** none (60%), warn (25%), mute (10%), kick (4%), ban (1%)
- **Categories:** clean (60%), spam (20%), toxic (15%), profanity (5%)
- **Players:** 20-30 unique players
- **Timeframe:** Last 7 days

**Sample Output:**
```
============================================================
DATA SEEDING SUMMARY
============================================================

Total Logs: 100

Action Distribution:
  ban       :    1 (  1.0%)
  kick      :    4 (  4.0%)
  mute      :   10 ( 10.0%)
  none      :   60 ( 60.0%)
  warn      :   25 ( 25.0%)

Category Distribution:
  clean     :   60 ( 60.0%)
  profanity :    5 (  5.0%)
  spam      :   20 ( 20.0%)
  toxic     :   15 ( 15.0%)

Pre-filter Stats:
  Filtered pre-LLM: 18 (18.0%)
  Sent to Claude:   82 (82.0%)

Total LLM Cost: $0.1234
Average Cost per Message: $0.001234

Players: 25
Average Messages per Player: 4.0

Time Range:
  Earliest: 2025-10-18 14:23:45
  Latest:   2025-10-25 09:12:33
============================================================
✓ Data seeding completed successfully!
```

---

### 3. Test Runner Scripts (`run_all_tests.sh` / `run_all_tests.bat`)

**Purpose:** Run all backend, integration, and dashboard tests with coverage reporting.

**Technology:** pytest, npm test

**Features:**
- Backend unit tests with coverage
- Integration tests
- Dashboard tests (optional)
- Code quality checks (ruff, mypy)
- Color-coded output
- Pass/fail summary
- Coverage report generation

**Usage:**

**Linux/Mac:**
```bash
# Make executable
chmod +x scripts/run_all_tests.sh

# Run all tests
./scripts/run_all_tests.sh

# Or
bash scripts/run_all_tests.sh
```

**Windows:**
```batch
# Run all tests
scripts\run_all_tests.bat

# Or from scripts directory
cd scripts
run_all_tests.bat
```

**Test Suites:**
1. **Backend Unit Tests** (`ai-backend/tests/`)
   - Health endpoint tests
   - Moderation logic tests
   - Database tests
   - Authentication tests
   - AI integration tests

2. **Integration Tests** (`integration_tests/`)
   - End-to-end API tests
   - Plugin-backend integration
   - Performance tests
   - System health tests

3. **Dashboard Tests** (optional)
   - React component tests
   - Integration tests

4. **Code Quality Checks** (optional)
   - Ruff linting
   - Mypy type checking

**Sample Output:**
```
============================================================================
AI MODERATOR - TEST SUITE
============================================================================

[1/4] Running Backend Unit Tests...
----------------------------------------------------------------------------
============================= test session starts =============================
collected 45 items

tests/test_health.py ....                                             [  8%]
tests/test_moderate.py .........                                      [ 28%]
tests/test_database.py ......                                         [ 41%]
tests/test_auth.py .....                                              [ 52%]
tests/test_claude_client.py ........                                  [ 70%]
tests/test_prefilter.py .......                                       [ 85%]
tests/test_integration.py .......                                     [100%]

============================== 45 passed in 12.34s =============================
✓ Backend unit tests PASSED

[2/4] Running Integration Tests...
----------------------------------------------------------------------------
✓ Integration tests PASSED

[3/4] Running Dashboard Tests...
----------------------------------------------------------------------------
! Dashboard tests not configured, skipping...

[4/4] Running Code Quality Checks...
----------------------------------------------------------------------------
✓ Ruff linting PASSED
✓ Mypy type checking PASSED

============================================================================
TEST SUMMARY
============================================================================

Tests Run:    2
Tests Passed: 2
Tests Failed: 0

Coverage Report: ai-backend\htmlcov\index.html

============================================================================
✓ ALL TESTS PASSED
============================================================================
```

**Exit Codes:**
- `0`: All tests passed
- `1`: Some tests failed

**Coverage Report:**
- Location: `ai-backend/htmlcov/index.html`
- Open in browser to view detailed coverage

---

### 4. Service Health Check (`check_services.py`)

**Purpose:** Check the health of all critical services.

**Technology:** Python 3.8+

**Services Checked:**
1. **PostgreSQL Database** (port 5432)
   - Connection test
   - Version information
   - Authentication validation

2. **Backend API** (http://localhost:8000)
   - Health endpoint check
   - Response time measurement
   - Database connectivity status

3. **Dashboard** (http://localhost:5173)
   - HTTP response check
   - Response time measurement

**Installation:**
```bash
# Optional dependencies for better checks
pip install requests psycopg2-binary
```

**Usage:**
```bash
# Basic check
python scripts/check_services.py

# JSON output (for automation)
python scripts/check_services.py --json

# With custom configuration
POSTGRES_HOST=localhost POSTGRES_PORT=5432 python scripts/check_services.py
BACKEND_URL=http://localhost:8000 python scripts/check_services.py
DASHBOARD_URL=http://localhost:5173 python scripts/check_services.py
```

**Environment Variables:**
- `POSTGRES_HOST`: PostgreSQL host (default: localhost)
- `POSTGRES_PORT`: PostgreSQL port (default: 5432)
- `POSTGRES_USER`: PostgreSQL user (default: aimod)
- `POSTGRES_PASSWORD`: PostgreSQL password (default: dev_password)
- `POSTGRES_DB`: PostgreSQL database (default: aimod_development)
- `BACKEND_URL`: Backend API URL (default: http://localhost:8000)
- `DASHBOARD_URL`: Dashboard URL (default: http://localhost:5173)

**Sample Output:**
```
======================================================================
AI MODERATOR - SERVICE HEALTH CHECK
======================================================================
Timestamp: 2025-10-25 10:30:45
======================================================================

✓ PostgreSQL Database
  Status: HEALTHY
  Details: Connected successfully
  Version: PostgreSQL 15.4

✓ Backend API
  Status: HEALTHY
  Details: Healthy (response: 234ms)
  Response Time Ms: 234.56
  Status Code: 200
  Status: healthy
  Version: 0.1.0
  Database Status: connected

✓ Dashboard
  Status: HEALTHY
  Details: Responding (response: 123ms)
  Response Time Ms: 123.45
  Status Code: 200

======================================================================
✓ ALL SERVICES HEALTHY
======================================================================
```

**When Services Are Down:**
The script provides helpful suggestions for fixing down services:

```
✗ Backend API
  Status: DOWN
  Details: Connection refused - service not running

Suggestions to fix Backend API:
  1. Check if the backend is running:
     cd ai-backend && python src/main.py
  2. Check for errors in the terminal/logs
  3. Verify DATABASE_URL in .env file
  4. Check if port 8000 is already in use
  5. Ensure all dependencies are installed: pip install -r requirements.txt
```

**JSON Output:**
```bash
python scripts/check_services.py --json
```

```json
{
  "timestamp": "2025-10-25T10:30:45.123456",
  "all_healthy": true,
  "services": {
    "postgres": {
      "healthy": true,
      "message": "Connected successfully",
      "details": {
        "host": "localhost",
        "port": 5432,
        "database": "aimod_development",
        "version": "PostgreSQL 15.4"
      }
    },
    "backend": {
      "healthy": true,
      "message": "Healthy (response: 234ms)",
      "details": {
        "url": "http://localhost:8000",
        "health_endpoint": "http://localhost:8000/health",
        "response_time_ms": 234.56,
        "status_code": 200,
        "status": "healthy",
        "version": "0.1.0",
        "database_status": "connected"
      }
    },
    "dashboard": {
      "healthy": true,
      "message": "Responding (response: 123ms)",
      "details": {
        "url": "http://localhost:5173",
        "response_time_ms": 123.45,
        "status_code": 200
      }
    }
  }
}
```

**Exit Codes:**
- `0`: All services healthy
- `1`: One or more services down

---

## Installation

### Prerequisites

1. **Python 3.8+**
   ```bash
   python --version
   ```

2. **Node.js 16+** (for dashboard tests)
   ```bash
   node --version
   npm --version
   ```

3. **PostgreSQL 12+**
   ```bash
   psql --version
   ```

4. **k6** (for load testing)
   ```bash
   k6 version
   ```

### Install Dependencies

**Backend:**
```bash
cd ai-backend
pip install -r requirements.txt
```

**Dashboard:**
```bash
cd dashboard
npm install
```

**k6:**
```bash
# See installation instructions in Load Testing Script section
```

---

## Quick Start

### 1. Check Service Health
```bash
# Make sure all services are running
python scripts/check_services.py
```

### 2. Seed Test Data
```bash
# Generate 100 realistic moderation logs
python scripts/seed_production_data.py
```

### 3. Run Tests
```bash
# Run all tests
./scripts/run_all_tests.sh  # Linux/Mac
scripts\run_all_tests.bat   # Windows
```

### 4. Load Test
```bash
# Test under load
k6 run scripts/load_test_moderation.js
```

---

## Environment Variables

Create a `.env` file in the `ai-backend` directory:

```env
# Database
DATABASE_URL=postgresql://aimod:dev_password@localhost:5432/aimod_development

# API Keys
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Service URLs
BACKEND_URL=http://localhost:8000
DASHBOARD_URL=http://localhost:5173

# PostgreSQL Connection
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=aimod
POSTGRES_PASSWORD=dev_password
POSTGRES_DB=aimod_development
```

---

## Troubleshooting

### "Database connection failed"
1. Ensure PostgreSQL is running
2. Check connection settings in `.env`
3. Verify user credentials: `psql -U aimod -d aimod_development`

### "Backend API not responding"
1. Start the backend: `cd ai-backend && python src/main.py`
2. Check for port conflicts on 8000
3. Verify `.env` configuration

### "Dashboard not accessible"
1. Start the dashboard: `cd dashboard && npm run dev`
2. Check for port conflicts on 5173
3. Ensure dependencies installed: `npm install`

### "k6 command not found"
1. Install k6: https://k6.io/docs/get-started/installation/
2. Verify installation: `k6 version`

### "pytest not found"
1. Install dependencies: `pip install -r ai-backend/requirements.txt`
2. Activate virtual environment if using one

### "Import errors in Python scripts"
1. Run from project root directory
2. Ensure `ai-backend` is in Python path
3. Check dependencies are installed

---

## Advanced Usage

### Continuous Integration

**GitHub Actions Example:**
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd ai-backend
          pip install -r requirements.txt
      - name: Check services
        run: python scripts/check_services.py
      - name: Run tests
        run: ./scripts/run_all_tests.sh
```

### Load Testing in CI
```bash
# Quick smoke test (1 minute)
k6 run --vus 10 --duration 1m scripts/load_test_moderation.js

# Stress test
k6 run --vus 200 --duration 10m scripts/load_test_moderation.js
```

### Data Seeding for Different Environments
```bash
# Development
DATABASE_URL="postgresql://localhost/dev" python scripts/seed_production_data.py

# Staging
DATABASE_URL="postgresql://staging-db/aimod" NUM_LOGS=1000 python scripts/seed_production_data.py
```

---

## Support

For issues or questions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Review individual script documentation
3. Check service logs for error details

---

## License

Part of the AI Moderator project. See main project README for license information.
