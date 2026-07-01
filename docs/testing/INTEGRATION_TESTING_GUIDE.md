# Integration Testing Guide
**AI Game Moderator - Complete Integration Testing Documentation**

---

## Table of Contents
1. [Overview](#overview)
2. [Prerequisites and Setup](#prerequisites-and-setup)
3. [Test Environment Configuration](#test-environment-configuration)
4. [Running Integration Tests](#running-integration-tests)
5. [Test Suites Explained](#test-suites-explained)
6. [Interpreting Test Results](#interpreting-test-results)
7. [Troubleshooting Common Issues](#troubleshooting-common-issues)
8. [Best Practices](#best-practices)
9. [CI/CD Integration](#cicd-integration)
10. [Advanced Topics](#advanced-topics)

---

## Overview

### What are Integration Tests?

Integration tests validate that different components of the AI Game Moderator system work correctly together:
- Backend API ↔ Database
- Minecraft Plugin ↔ Backend API
- End-to-end chat moderation flow
- System health and performance

### Test Structure

```
AI Moderator/
├── ai-backend/tests/
│   └── test_end_to_end.py          # E2E tests within backend
├── integration_tests/
│   ├── test_plugin_backend.py      # Plugin-API integration
│   ├── test_performance.py         # Performance validation
│   ├── test_system_health.py       # System health checks
│   ├── conftest.py                 # Pytest configuration
│   └── utils/
│       └── test_data.py            # Test data utilities
└── INTEGRATION_TEST_REPORT.md      # Test report template
```

### Test Coverage

**Total Tests: 69**
- End-to-End Tests: 18
- Plugin-Backend Integration: 21
- Performance Tests: 10
- System Health Tests: 20

---

## Prerequisites and Setup

### 1. System Requirements

**Software Requirements:**
- Python 3.11+
- PostgreSQL 14+
- pytest 7.0+
- Git (for version control)

**Hardware Requirements:**
- 4GB+ RAM
- 10GB+ free disk space
- Stable internet connection (for package installation)

### 2. Install Dependencies

**Backend Dependencies:**
```bash
cd ai-backend
pip install -r requirements.txt
pip install pytest pytest-asyncio pytest-cov
```

**Integration Test Dependencies:**
```bash
# From project root
pip install requests psycopg2-binary
```

**Complete Requirements:**
```txt
# ai-backend/requirements.txt
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
pydantic>=2.4.0
sqlalchemy>=2.0.0
psycopg2-binary>=2.9.9
alembic>=1.12.0
bcrypt>=4.0.1
python-dotenv>=1.0.0

# Testing requirements
pytest>=7.4.0
pytest-asyncio>=0.21.0
pytest-cov>=4.1.0
requests>=2.31.0
```

### 3. Database Setup

**Start PostgreSQL:**
```bash
# Using Docker (recommended)
docker-compose up -d postgres

# Or using local PostgreSQL
sudo service postgresql start  # Linux
brew services start postgresql # macOS
```

**Create Database:**
```bash
# Connect to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE ai_game_moderator;

# Exit
\q
```

**Run Migrations:**
```bash
cd ai-backend
alembic upgrade head
```

**Seed Test Data:**
```bash
psql -U postgres -d ai_game_moderator -f scripts/database/seed_test_data.sql
```

### 4. Backend Setup

**Configure Environment:**
```bash
cd ai-backend
cp .env.example .env
```

**Edit .env file:**
```env
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ai_game_moderator

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Environment
ENVIRONMENT=development
DEBUG=True
```

**Start Backend:**
```bash
cd ai-backend
uvicorn src.main:app --reload
```

**Verify Backend is Running:**
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2025-10-25T10:00:00Z",
  "version": "0.1.0"
}
```

### 5. Verify Setup

**Quick Setup Verification:**
```bash
# Test database connection
python -c "import psycopg2; conn = psycopg2.connect('postgresql://postgres:postgres@localhost:5432/ai_game_moderator'); print('✓ Database OK'); conn.close()"

# Test backend connection
curl -s http://localhost:8000/health | grep healthy && echo "✓ Backend OK"

# Test API authentication
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_test_starter_key_12345678901234567890" \
  -H "Content-Type: application/json" \
  -d '{"message":"test","player":{"uuid":"123","name":"Test"},"timestamp":"2025-10-25T10:00:00Z"}' \
  | grep action && echo "✓ Authentication OK"
```

---

## Test Environment Configuration

### Environment Variables

Create `integration_tests/.env`:
```env
# Backend Configuration
BACKEND_URL=http://localhost:8000

# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ai_game_moderator
DB_USER=postgres
DB_PASSWORD=postgres

# Test Configuration
TEST_TIMEOUT=10
SKIP_SLOW_TESTS=false
```

### Pytest Configuration

Create `pytest.ini` in project root:
```ini
[pytest]
# Test discovery
testpaths = ai-backend/tests integration_tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*

# Output
console_output_style = progress
log_cli = true
log_cli_level = INFO

# Markers
markers =
    integration: Integration tests
    performance: Performance tests
    slow: Slow running tests
    requires_backend: Requires backend service
    requires_database: Requires database

# Coverage
addopts = -v --tb=short

# Warnings
filterwarnings =
    ignore::DeprecationWarning
```

### Test Data Configuration

The test suite uses seed data from `scripts/database/seed_test_data.sql`:

**Test API Keys:**
- Starter: `sk_test_starter_key_12345678901234567890`
- Growth: `sk_test_growth_key_98765432109876543210`
- Enterprise: `sk_test_enterprise_key_abcdefghij1234567890`

**Test Customers:**
- ID 1: test@example.com (Starter tier)
- ID 2: growth@example.com (Growth tier)
- ID 3: enterprise@example.com (Enterprise tier)

---

## Running Integration Tests

### Basic Test Execution

**Run All Tests:**
```bash
# From project root
pytest integration_tests/ -v
```

**Run Specific Test File:**
```bash
pytest integration_tests/test_performance.py -v
```

**Run Specific Test:**
```bash
pytest integration_tests/test_system_health.py::TestServiceAvailability::test_backend_api_is_running -v
```

### Test Categories

**Run by Marker:**
```bash
# Performance tests only
pytest integration_tests/ -m performance -v

# Integration tests only
pytest integration_tests/ -m integration -v

# Skip slow tests
pytest integration_tests/ -m "not slow" -v
```

**Custom Pytest Options:**
```bash
# Skip slow tests
pytest integration_tests/ --skip-slow -v

# Performance tests only
pytest integration_tests/ --performance-only -v

# Custom backend URL
pytest integration_tests/ --backend-url=http://production.example.com -v
```

### Test Output Options

**Verbose Output:**
```bash
pytest integration_tests/ -vv
```

**Quiet Output:**
```bash
pytest integration_tests/ -q
```

**Show Print Statements:**
```bash
pytest integration_tests/ -s
```

**Stop on First Failure:**
```bash
pytest integration_tests/ -x
```

**Show Failed Tests Only:**
```bash
pytest integration_tests/ --failed-first
```

### Coverage Reports

**Run with Coverage:**
```bash
pytest integration_tests/ --cov=src --cov-report=html
```

**View Coverage Report:**
```bash
# Opens in browser
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
start htmlcov/index.html  # Windows
```

**Terminal Coverage:**
```bash
pytest integration_tests/ --cov=src --cov-report=term-missing
```

### Parallel Execution

**Install pytest-xdist:**
```bash
pip install pytest-xdist
```

**Run Tests in Parallel:**
```bash
# Auto-detect CPU cores
pytest integration_tests/ -n auto

# Specific number of workers
pytest integration_tests/ -n 4
```

---

## Test Suites Explained

### 1. End-to-End Tests (test_end_to_end.py)

**Purpose:** Validate complete moderation flow from API request to database logging.

**Key Test Classes:**
- `TestFullModerationFlow`: Complete request processing
- `TestDatabaseEventLogging`: Database logging verification
- `TestUsageTracking`: Usage metrics validation
- `TestCustomerTiers`: Multi-tier authentication
- `TestMessageContent`: Different message types
- `TestRequestValidation`: Input validation
- `TestPlayerContext`: Context handling

**Example Test:**
```python
def test_full_flow_with_database_integration(self, client, auth_headers):
    """Test complete moderation flow"""
    request_payload = {
        "message": "test message",
        "player": {"uuid": "123", "name": "Player"},
        "timestamp": "2025-10-25T10:00:00Z"
    }
    response = client.post("/v1/moderate", json=request_payload,
                           headers=auth_headers["starter"])
    assert response.status_code == 200
```

**Running E2E Tests:**
```bash
# All E2E tests
pytest ai-backend/tests/test_end_to_end.py -v

# Specific test class
pytest ai-backend/tests/test_end_to_end.py::TestFullModerationFlow -v
```

### 2. Plugin-Backend Integration Tests (test_plugin_backend.py)

**Purpose:** Validate Minecraft plugin communication with backend API.

**Key Test Classes:**
- `TestPluginBackendConnectivity`: Connection validation
- `TestEndToEndAuthentication`: API key authentication
- `TestRequestResponseFormat`: Data format validation
- `TestErrorHandling`: Error scenarios
- `TestFallbackModeBehavior`: Offline mode handling
- `TestConcurrentRequests`: Load handling

**Example Test:**
```python
def test_backend_is_reachable(self):
    """Test plugin can connect to backend"""
    response = requests.get(HEALTH_ENDPOINT, timeout=5)
    assert response.status_code == 200
```

**Running Integration Tests:**
```bash
# All integration tests
pytest integration_tests/test_plugin_backend.py -v

# Connectivity tests only
pytest integration_tests/test_plugin_backend.py::TestPluginBackendConnectivity -v
```

### 3. Performance Tests (test_performance.py)

**Purpose:** Validate system performance meets <2s p95 requirement.

**Key Test Classes:**
- `TestSingleRequestPerformance`: Individual request timing
- `TestConcurrentRequests`: Concurrent load testing
- `TestLoadTesting`: Sustained load validation
- `TestP95ResponseTime`: P95 calculation
- `TestDatabaseQueryPerformance`: Database impact

**Performance Metrics Tracked:**
- Mean response time
- Median response time
- P95 response time
- P99 response time
- Success rate

**Example Test:**
```python
def test_single_request_response_time(self):
    """Test single request meets <2s requirement"""
    start_time = time.time()
    response = requests.post(MODERATE_ENDPOINT, json=request_data)
    elapsed_ms = (time.time() - start_time) * 1000
    assert elapsed_ms < 2000
```

**Running Performance Tests:**
```bash
# All performance tests
pytest integration_tests/test_performance.py -v

# Show performance metrics
pytest integration_tests/test_performance.py -s

# Load test only
pytest integration_tests/test_performance.py::TestLoadTesting::test_100_sequential_requests -v
```

### 4. System Health Tests (test_system_health.py)

**Purpose:** Validate all system components are operational.

**Key Test Classes:**
- `TestServiceAvailability`: Service status checks
- `TestDatabaseConnectivity`: Database health
- `TestBackendAPIHealth`: API health endpoint
- `TestServiceStartupSequence`: Initialization
- `TestGracefulShutdown`: Shutdown handling
- `TestEndToEndSystemHealth`: Complete health check

**Example Test:**
```python
def test_complete_system_health_check(self):
    """Run complete system health check"""
    # Check backend
    response = requests.get(HEALTH_ENDPOINT)
    assert response.status_code == 200

    # Check database
    conn = psycopg2.connect(**DB_CONFIG)
    assert conn is not None
```

**Running Health Tests:**
```bash
# All health tests
pytest integration_tests/test_system_health.py -v

# Quick health check
pytest integration_tests/test_system_health.py::TestEndToEndSystemHealth -v
```

---

## Interpreting Test Results

### Understanding Test Output

**Successful Test:**
```
test_backend_api_is_running PASSED                                    [10%]
✓ Backend API is running (version: 0.1.0)
```

**Failed Test:**
```
test_database_connection FAILED                                       [20%]
AssertionError: Cannot connect to database: connection refused
```

**Skipped Test:**
```
test_performance_benchmark SKIPPED (Backend not running)              [30%]
```

### Test Result Symbols

- ✓ `.` - Test passed
- ✗ `F` - Test failed
- ⊘ `s` - Test skipped
- ⚠ `x` - Expected failure
- ⚡ `X` - Unexpected pass

### Performance Metrics

**Sample Output:**
```
PERFORMANCE TEST REPORT
============================================================
Total Requests:    100
Successful:        100
Failed:            0
Total Time:        45.23s
------------------------------------------------------------
Mean Response:     425.50ms
Median Response:   398.25ms
P95 Response:      1247.88ms
P99 Response:      1856.33ms
Min Response:      245.12ms
Max Response:      1987.45ms
============================================================
```

**Interpreting Metrics:**
- **Mean**: Average response time (target: <1000ms)
- **Median**: 50th percentile (target: <1000ms)
- **P95**: 95th percentile (requirement: <2000ms)
- **P99**: 99th percentile (acceptable: <3000ms)

### Coverage Reports

**Terminal Output:**
```
---------- coverage: platform linux, python 3.11 -----------
Name                     Stmts   Miss  Cover   Missing
------------------------------------------------------
src/api/routes.py          130     12    91%   45-52, 78
src/api/auth.py             65      5    92%   23-27
src/db/crud.py             245     32    87%   156-178
------------------------------------------------------
TOTAL                      440     49    89%
```

**Target Coverage:**
- Critical paths: 95%+
- Total coverage: 85%+

---

## Troubleshooting Common Issues

### Issue: Backend Not Running

**Symptoms:**
```
requests.exceptions.ConnectionError: Connection refused
```

**Solution:**
```bash
# Start backend
cd ai-backend
uvicorn src.main:app --reload

# Verify it's running
curl http://localhost:8000/health
```

### Issue: Database Connection Failed

**Symptoms:**
```
psycopg2.OperationalError: could not connect to server
```

**Solutions:**
```bash
# Check if PostgreSQL is running
sudo service postgresql status  # Linux
brew services list | grep postgresql  # macOS

# Start PostgreSQL
docker-compose up -d postgres  # Docker
sudo service postgresql start  # Linux

# Verify connection
psql -U postgres -d ai_game_moderator -c "SELECT 1"
```

### Issue: Test Data Not Loaded

**Symptoms:**
```
AssertionError: Expected at least 3 test customers, found 0
```

**Solution:**
```bash
# Re-run seed data
psql -U postgres -d ai_game_moderator -f scripts/database/seed_test_data.sql

# Verify data loaded
psql -U postgres -d ai_game_moderator -c "SELECT COUNT(*) FROM customers"
```

### Issue: API Authentication Failed

**Symptoms:**
```
401 Unauthorized: The provided API key is invalid
```

**Solution:**
```bash
# Verify API key in test data
psql -U postgres -d ai_game_moderator -c "SELECT key_prefix FROM api_keys"

# Use correct test API key
# Starter: sk_test_starter_key_12345678901234567890
```

### Issue: Tests Running Slowly

**Symptoms:**
```
Test took 45.67s (performance degraded)
```

**Solutions:**
```bash
# Run tests in parallel
pytest integration_tests/ -n auto

# Skip slow tests
pytest integration_tests/ --skip-slow

# Run specific fast tests only
pytest integration_tests/ -m "not slow"
```

### Issue: Port Already in Use

**Symptoms:**
```
ERROR: Address already in use: 0.0.0.0:8000
```

**Solutions:**
```bash
# Find process using port 8000
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Kill process
kill -9 <PID>  # macOS/Linux
taskkill /PID <PID> /F  # Windows

# Or use different port
uvicorn src.main:app --port 8001
```

### Issue: Import Errors

**Symptoms:**
```
ModuleNotFoundError: No module named 'src'
```

**Solutions:**
```bash
# Install requirements
pip install -r ai-backend/requirements.txt

# Verify Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)/ai-backend"  # Linux/macOS
set PYTHONPATH=%PYTHONPATH%;%CD%\ai-backend  # Windows

# Or run from correct directory
cd ai-backend
pytest tests/test_end_to_end.py
```

---

## Best Practices

### 1. Test Organization

**Good:**
```python
class TestUserAuthentication:
    """Test user authentication flows."""

    def test_valid_credentials(self):
        """Test authentication with valid credentials."""
        # Arrange
        credentials = {"username": "test", "password": "test123"}

        # Act
        response = authenticate(credentials)

        # Assert
        assert response.status_code == 200
```

**Bad:**
```python
def test_stuff():
    # What does this test?
    result = do_thing()
    assert result
```

### 2. Test Independence

**Each test should:**
- Set up its own data
- Clean up after itself
- Not depend on other tests
- Be runnable in any order

**Example:**
```python
@pytest.fixture
def cleanup_test_data(db_connection):
    """Clean up test data after test."""
    yield
    db_connection.execute("DELETE FROM test_table WHERE test_flag = true")
    db_connection.commit()
```

### 3. Meaningful Assertions

**Good:**
```python
assert response.status_code == 200, \
    f"Expected 200, got {response.status_code}: {response.text}"
```

**Bad:**
```python
assert response  # What does this test?
```

### 4. Test Naming

**Convention:** `test_<what>_<condition>_<expected>`

**Examples:**
- `test_authentication_with_valid_key_succeeds`
- `test_moderation_request_with_invalid_data_returns_422`
- `test_concurrent_requests_complete_within_timeout`

### 5. Using Fixtures

**Create reusable fixtures:**
```python
@pytest.fixture
def sample_player():
    """Provide sample player data."""
    return {
        "uuid": "550e8400-e29b-41d4-a716-446655440000",
        "name": "TestPlayer",
        "time_on_server_minutes": 100
    }

def test_player_moderation(sample_player):
    """Test uses fixture."""
    response = moderate_player(sample_player)
    assert response.status_code == 200
```

### 6. Performance Testing

**Always:**
- Warm up before timing
- Run multiple samples
- Calculate statistical metrics
- Set clear thresholds

**Example:**
```python
# Warm up
for _ in range(5):
    requests.get(HEALTH_ENDPOINT)

# Measure
times = []
for _ in range(100):
    start = time.time()
    requests.get(HEALTH_ENDPOINT)
    times.append((time.time() - start) * 1000)

# Analyze
p95 = sorted(times)[int(len(times) * 0.95)]
assert p95 < 2000, f"P95 {p95}ms exceeds 2000ms requirement"
```

---

## CI/CD Integration

### GitHub Actions Example

Create `.github/workflows/integration-tests.yml`:
```yaml
name: Integration Tests

on:
  pull_request:
    branches: [main, develop]
  push:
    branches: [main]

jobs:
  integration-tests:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:14
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: ai_game_moderator
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r ai-backend/requirements.txt
          pip install pytest pytest-cov

      - name: Run database migrations
        run: |
          cd ai-backend
          alembic upgrade head
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/ai_game_moderator

      - name: Seed test data
        run: |
          psql -U postgres -h localhost -d ai_game_moderator -f scripts/database/seed_test_data.sql
        env:
          PGPASSWORD: postgres

      - name: Start backend
        run: |
          cd ai-backend
          uvicorn src.main:app &
          sleep 5

      - name: Run integration tests
        run: |
          pytest integration_tests/ -v --cov=src --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
```

### Running Tests in Docker

**Create docker-compose.test.yml:**
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:14
    environment:
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: ai_game_moderator
    ports:
      - "5432:5432"

  backend:
    build: ./ai-backend
    ports:
      - "8000:8000"
    depends_on:
      - postgres
    environment:
      DATABASE_URL: postgresql://postgres:postgres@postgres:5432/ai_game_moderator

  test-runner:
    build: ./ai-backend
    depends_on:
      - backend
      - postgres
    command: pytest integration_tests/ -v
    environment:
      BACKEND_URL: http://backend:8000
      DB_HOST: postgres
```

**Run tests:**
```bash
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

---

## Advanced Topics

### Custom Test Markers

**Define markers in conftest.py:**
```python
def pytest_configure(config):
    config.addinivalue_line("markers", "critical: critical path tests")
    config.addinivalue_line("markers", "smoke: smoke tests")
```

**Use markers:**
```python
@pytest.mark.critical
def test_critical_path():
    """This is a critical test."""
    pass

@pytest.mark.smoke
def test_smoke_check():
    """Quick smoke test."""
    pass
```

**Run by marker:**
```bash
pytest integration_tests/ -m critical
```

### Parameterized Tests

**Test multiple inputs:**
```python
@pytest.mark.parametrize("tier,api_key", [
    ("starter", "sk_test_starter_key_12345678901234567890"),
    ("growth", "sk_test_growth_key_98765432109876543210"),
    ("enterprise", "sk_test_enterprise_key_abcdefghij1234567890"),
])
def test_all_tiers(tier, api_key):
    """Test all customer tiers."""
    response = requests.post(
        MODERATE_ENDPOINT,
        json=request_data,
        headers={"Authorization": f"Bearer {api_key}"}
    )
    assert response.status_code == 200
```

### Custom Assertions

**Create reusable assertions:**
```python
def assert_valid_moderation_response(response):
    """Assert response is valid moderation response."""
    assert response.status_code == 200
    data = response.json()
    assert "action" in data
    assert data["action"] in ["none", "warn", "mute", "kick", "ban"]
    assert 1 <= data["severity"] <= 10
    assert 0.0 <= data["confidence"] <= 1.0

# Use in tests
def test_moderation():
    response = moderate_message("test")
    assert_valid_moderation_response(response)
```

### Test Data Factories

**Use factories for complex data:**
```python
from utils.test_data import ModerationRequestBuilder

def test_with_factory():
    request = (ModerationRequestBuilder()
               .with_message("test message")
               .with_player("uuid123", "TestPlayer")
               .with_context(warnings_count=2)
               .build())

    response = moderate(request)
    assert response.status_code == 200
```

---

## Quick Reference

### Common Commands

```bash
# Run all tests
pytest integration_tests/ -v

# Run with coverage
pytest integration_tests/ --cov=src --cov-report=html

# Run performance tests only
pytest integration_tests/ -m performance

# Run specific test
pytest integration_tests/test_performance.py::test_single_request_response_time

# Show print statements
pytest integration_tests/ -s

# Stop on first failure
pytest integration_tests/ -x

# Run in parallel
pytest integration_tests/ -n auto
```

### Environment Check

```bash
# Check services
curl http://localhost:8000/health
psql -U postgres -d ai_game_moderator -c "SELECT 1"

# Check test data
psql -U postgres -d ai_game_moderator -c "SELECT COUNT(*) FROM customers"

# Check Python environment
python --version
pip list | grep pytest
```

### Useful Aliases

Add to `.bashrc` or `.zshrc`:
```bash
alias test-integration="pytest integration_tests/ -v"
alias test-perf="pytest integration_tests/test_performance.py -v"
alias test-health="pytest integration_tests/test_system_health.py -v"
alias test-coverage="pytest integration_tests/ --cov=src --cov-report=html && open htmlcov/index.html"
```

---

## Support and Resources

### Documentation
- [Pytest Documentation](https://docs.pytest.org/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [SQLAlchemy Testing](https://docs.sqlalchemy.org/en/14/orm/session_transaction.html)

### Project Resources
- Integration Test Report: `INTEGRATION_TEST_REPORT.md`
- Test Data Utilities: `integration_tests/utils/test_data.py`
- Database Schema: `scripts/database/create_schema.sql`

### Getting Help
1. Check this guide's troubleshooting section
2. Review test output and error messages
3. Check service logs (`docker-compose logs`)
4. Consult project documentation in `docs/`

---

**Guide Version:** 1.0
**Last Updated:** 2025-10-25
**Maintained by:** QA Team
