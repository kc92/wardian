# Week 5 Test Automation Suite - Summary

## Overview

This document provides a summary of the comprehensive test automation suite created for Week 5 testing of the AI Moderator system.

---

## Scripts Created

### 1. k6 Load Test Script
**File:** `scripts/load_test_moderation.js`

**Purpose:** Performance testing of the `/v1/moderate` endpoint under realistic load conditions.

**Key Features:**
- Progressive load ramp: 10 → 50 → 100 concurrent users over 8 minutes
- Realistic message distribution (60% clean, 20% spam, 15% toxic, 5% profanity)
- Action distribution matching production patterns
- 50 unique simulated players
- Performance thresholds: p50<1s, p95<2s, errors<1%
- Detailed metrics and summary reporting

**Quick Usage:**
```bash
k6 run scripts/load_test_moderation.js
```

**Expected Output:**
- Total requests processed
- Response time percentiles (p50, p95, p99)
- Error rate
- Pass/fail status for thresholds

---

### 2. Production Data Seeding Script
**File:** `scripts/seed_production_data.py`

**Purpose:** Generate realistic moderation logs for testing, demos, and development.

**Key Features:**
- Configurable number of logs (default: 100+)
- 20-30 unique players with realistic names
- 7 days of historical data
- Realistic action distribution (60% none, 25% warn, 10% mute, 4% kick, 1% ban)
- Category distribution (60% clean, 20% spam, 15% toxic, 5% profanity)
- Automatic player history updates
- Pre-filter simulation (realistic LLM cost calculation)
- Comprehensive summary statistics

**Quick Usage:**
```bash
python scripts/seed_production_data.py

# Generate 500 logs
NUM_LOGS=500 python scripts/seed_production_data.py
```

**Database Integration:**
- Inserts into `moderation_logs` table
- Updates `player_history` table automatically
- Calculates realistic timestamps, costs, and processing times

---

### 3. Test Runner Scripts
**Files:**
- `scripts/run_all_tests.sh` (Linux/Mac)
- `scripts/run_all_tests.bat` (Windows)

**Purpose:** Run all backend tests, integration tests, and dashboard tests with comprehensive reporting.

**Test Suites Covered:**
1. **Backend Unit Tests** (`ai-backend/tests/`)
   - Health endpoints
   - Moderation logic
   - Database operations
   - Authentication
   - AI integration
   - Pre-filter logic
   - Claude client

2. **Integration Tests** (`integration_tests/`)
   - End-to-end API flows
   - Plugin-backend integration
   - Performance benchmarks
   - System health checks

3. **Dashboard Tests** (optional)
   - React component tests
   - UI integration tests

4. **Code Quality Checks** (optional)
   - Ruff linting
   - Mypy type checking

**Quick Usage:**
```bash
# Linux/Mac
./scripts/run_all_tests.sh

# Windows
scripts\run_all_tests.bat
```

**Features:**
- Color-coded output
- Test count summary (run/passed/failed)
- Coverage report generation (HTML)
- Exit code 0 for success, 1 for failure
- Skips optional components gracefully

---

### 4. Service Health Check Script
**File:** `scripts/check_services.py`

**Purpose:** Verify all critical services are running and healthy.

**Services Checked:**
1. **PostgreSQL Database**
   - Port 5432 accessibility
   - Connection authentication
   - Version information

2. **Backend API** (http://localhost:8000)
   - `/health` endpoint status
   - Response time measurement
   - Database connectivity status
   - API version

3. **Dashboard** (http://localhost:5173)
   - HTTP response check
   - Response time measurement

**Quick Usage:**
```bash
# Standard output
python scripts/check_services.py

# JSON output (for automation/CI)
python scripts/check_services.py --json
```

**Features:**
- Color-coded status indicators
- Response time measurements
- Detailed troubleshooting suggestions when services are down
- JSON output option for CI/CD integration
- Exit code 0 for all healthy, 1 for any down

---

## Installation

### Prerequisites

1. **Python 3.8+**
2. **Node.js 16+** (for dashboard)
3. **PostgreSQL 12+**
4. **k6** (for load testing)

### Quick Setup

**Install k6:**
```bash
# Windows (Chocolatey)
choco install k6

# macOS (Homebrew)
brew install k6

# Linux
# See https://k6.io/docs/get-started/installation/
```

**Install Python Dependencies:**
```bash
cd ai-backend
pip install -r requirements.txt
```

**Optional Dependencies (for enhanced health checks):**
```bash
pip install requests psycopg2-binary
```

---

## Environment Configuration

Create `.env` file in `ai-backend/` directory:

```env
# Database
DATABASE_URL=postgresql://aimod:dev_password@localhost:5432/aimod_development

# API Keys
ANTHROPIC_API_KEY=your_key_here

# Service URLs
BACKEND_URL=http://localhost:8000
DASHBOARD_URL=http://localhost:5173

# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=aimod
POSTGRES_PASSWORD=dev_password
POSTGRES_DB=aimod_development
```

---

## Usage Examples

### Complete Week 5 Testing Workflow

```bash
# 1. Check all services are running
python scripts/check_services.py

# 2. Seed realistic test data
python scripts/seed_production_data.py

# 3. Run all tests
./scripts/run_all_tests.sh  # or run_all_tests.bat on Windows

# 4. Run load test
k6 run scripts/load_test_moderation.js

# 5. Check services again after load test
python scripts/check_services.py
```

### CI/CD Integration

```bash
# Health check with JSON output
python scripts/check_services.py --json

# Quick smoke test (1 minute)
k6 run --vus 10 --duration 1m scripts/load_test_moderation.js

# Full test suite
./scripts/run_all_tests.sh
```

### Custom Configuration Examples

```bash
# Seed 500 logs for customer 2
DATABASE_URL="postgresql://user:pass@host:5432/db" \
CUSTOMER_ID=2 \
NUM_LOGS=500 \
python scripts/seed_production_data.py

# Load test with custom endpoint and key
API_BASE_URL=http://production-server:8000 \
API_KEY=sk_prod_key_123 \
k6 run scripts/load_test_moderation.js

# Check services on custom ports
BACKEND_URL=http://localhost:9000 \
DASHBOARD_URL=http://localhost:3000 \
python scripts/check_services.py
```

---

## Expected Results

### Load Test Success Criteria
- ✓ p50 response time < 1000ms
- ✓ p95 response time < 2000ms
- ✓ Error rate < 1%
- ✓ All requests successfully processed

### Test Suite Success Criteria
- ✓ All backend unit tests pass
- ✓ All integration tests pass
- ✓ Code coverage > 80%
- ✓ No linting errors

### Health Check Success Criteria
- ✓ PostgreSQL: Connected and responding
- ✓ Backend API: Healthy status with database connected
- ✓ Dashboard: Responding on port 5173

### Data Seeding Success Criteria
- ✓ All logs inserted successfully
- ✓ Player history updated correctly
- ✓ Realistic distribution achieved
- ✓ No database errors

---

## File Locations

```
scripts/
├── README.md                          # Comprehensive documentation
├── WEEK5_TEST_AUTOMATION_SUMMARY.md  # This file
├── load_test_moderation.js           # k6 load test script
├── seed_production_data.py           # Data seeding script
├── run_all_tests.sh                  # Test runner (Linux/Mac)
├── run_all_tests.bat                 # Test runner (Windows)
└── check_services.py                 # Service health checker
```

---

## Troubleshooting

### Common Issues

**1. Database connection failed**
```bash
# Check PostgreSQL is running
# Windows: Services panel
# Linux/Mac: sudo systemctl status postgresql

# Test connection manually
psql -U aimod -d aimod_development
```

**2. k6 command not found**
```bash
# Install k6
# See installation section above
```

**3. Backend API not responding**
```bash
# Start backend
cd ai-backend
python src/main.py
```

**4. Import errors in Python scripts**
```bash
# Ensure running from project root
cd "C:\Users\kaine\Downloads\Coding Projects\AI Moderator"
python scripts/seed_production_data.py
```

---

## Advanced Usage

### Continuous Integration Example

**GitHub Actions:**
```yaml
name: Week 5 Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: dev_password
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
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
      - name: Seed test data
        run: python scripts/seed_production_data.py
      - name: Run tests
        run: ./scripts/run_all_tests.sh
      - name: Run load test
        run: |
          curl -L https://github.com/grafana/k6/releases/download/v0.47.0/k6-v0.47.0-linux-amd64.tar.gz | tar xz
          ./k6-v0.47.0-linux-amd64/k6 run --vus 10 --duration 1m scripts/load_test_moderation.js
```

---

## Test Data Characteristics

### Generated Moderation Logs

**Player Distribution:**
- 20-30 unique players with realistic names (e.g., ShadowHunter, DragonSlayer, NightRider)

**Message Categories:**
- Clean (60%): Friendly, respectful messages
- Spam (20%): Advertising, repetitive content, URLs
- Toxic (15%): Harassment, negative targeting
- Profanity (5%): Language violations

**Actions Taken:**
- None (60%): No violation detected
- Warn (25%): Minor violation, warning issued
- Mute (10%): Temporary chat restriction
- Kick (4%): Removed from server
- Ban (1%): Permanent ban

**Metadata:**
- Timestamps: Spread across 7 days
- Pre-filter rate: ~18-30% (realistic based on spam detection)
- LLM costs: $0.0005-$0.0025 per message (when not pre-filtered)
- Processing times: 5-50ms (pre-filtered), 300-1500ms (LLM analyzed)
- Confidence scores: 0.70-0.99 based on category

---

## Performance Benchmarks

### Load Test Targets

**Response Times:**
- p50 (median): < 1000ms
- p95: < 2000ms
- p99: < 3000ms

**Throughput:**
- 100 concurrent users sustained
- ~1000-2000 requests over 8 minutes
- Error rate < 1%

**Resource Usage:**
- Pre-filter handling: ~20-30% of messages
- LLM calls: ~70-80% of messages
- Average cost per message: ~$0.001-$0.002

---

## Security Notes

### API Keys in Scripts

**Load Test:**
- Uses test API key: `sk_test_growth_key_98765432109876543210`
- Override with environment variable: `API_KEY=your_key`
- Never commit production keys

**Data Seeding:**
- Uses database credentials from environment
- Default credentials are for local development only
- Always use secure credentials in production

---

## Support and Documentation

For detailed usage of each script, see:
- `scripts/README.md` - Complete documentation
- Individual script headers - Inline documentation
- Script `--help` flags where applicable

---

## Summary

The Week 5 Test Automation Suite provides comprehensive testing capabilities:

✓ **Load Testing** - k6 script with realistic traffic patterns
✓ **Data Seeding** - Generate production-like test data
✓ **Test Execution** - Automated test runner for all suites
✓ **Health Checks** - Service monitoring and diagnostics

All scripts are production-ready, well-documented, and cross-platform compatible.

---

**Created:** 2025-10-25
**Version:** 1.0
**Status:** Complete and Ready for Use
