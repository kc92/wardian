"""
Pytest configuration for integration tests.
Provides shared fixtures and test setup/teardown.
"""

import pytest
import os
import requests
import psycopg2
from typing import Generator, Dict


# Environment configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "database": os.getenv("DB_NAME", "ai_game_moderator"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres")
}


# Pytest configuration
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "performance: mark test as performance test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "requires_backend: mark test as requiring backend service"
    )
    config.addinivalue_line(
        "markers", "requires_database: mark test as requiring database"
    )


@pytest.fixture(scope="session")
def backend_url() -> str:
    """Provide backend URL for tests."""
    return BACKEND_URL


@pytest.fixture(scope="session")
def db_config() -> Dict:
    """Provide database configuration for tests."""
    return DB_CONFIG.copy()


@pytest.fixture(scope="session")
def verify_backend_running(backend_url: str) -> bool:
    """
    Verify that backend is running before tests start.

    Returns:
        bool: True if backend is running, False otherwise
    """
    try:
        response = requests.get(f"{backend_url}/health", timeout=5)
        return response.status_code == 200
    except requests.exceptions.ConnectionError:
        return False


@pytest.fixture(scope="session")
def verify_database_running(db_config: Dict) -> bool:
    """
    Verify that database is running before tests start.

    Returns:
        bool: True if database is accessible, False otherwise
    """
    try:
        conn = psycopg2.connect(**db_config)
        conn.close()
        return True
    except psycopg2.OperationalError:
        return False


@pytest.fixture(scope="function")
def db_connection(db_config: Dict) -> Generator:
    """
    Provide a database connection for tests.

    Automatically closes connection after test.
    """
    try:
        conn = psycopg2.connect(**db_config)
        yield conn
        conn.close()
    except psycopg2.OperationalError:
        pytest.skip("Database not available")


@pytest.fixture(scope="function")
def db_cursor(db_connection):
    """
    Provide a database cursor for tests.

    Automatically commits and closes cursor after test.
    """
    cursor = db_connection.cursor()
    yield cursor
    db_connection.commit()
    cursor.close()


@pytest.fixture(scope="function")
def cleanup_test_data(db_connection):
    """
    Fixture to clean up test data after tests.

    Use this fixture when tests create data that should be cleaned up.
    """
    # Store cleanup queries to run after test
    cleanup_queries = []

    def add_cleanup(query: str, params: tuple = None):
        """Add a cleanup query to run after test."""
        cleanup_queries.append((query, params))

    yield add_cleanup

    # Run cleanup queries
    cursor = db_connection.cursor()
    for query, params in cleanup_queries:
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
        except Exception as e:
            print(f"Cleanup query failed: {e}")

    db_connection.commit()
    cursor.close()


@pytest.fixture(scope="session", autouse=True)
def integration_test_setup(verify_backend_running, verify_database_running):
    """
    Session-level setup for integration tests.

    Prints environment information and verifies services are available.
    """
    print("\n" + "="*70)
    print("INTEGRATION TEST SUITE - SETUP")
    print("="*70)
    print(f"Backend URL:     {BACKEND_URL}")
    print(f"Database Host:   {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    print(f"Database Name:   {DB_CONFIG['database']}")
    print("-"*70)
    print(f"Backend Status:  {'✓ RUNNING' if verify_backend_running else '✗ NOT RUNNING'}")
    print(f"Database Status: {'✓ RUNNING' if verify_database_running else '✗ NOT RUNNING'}")
    print("="*70 + "\n")

    # Store status for other tests
    pytest.backend_available = verify_backend_running
    pytest.database_available = verify_database_running

    yield

    # Session teardown
    print("\n" + "="*70)
    print("INTEGRATION TEST SUITE - TEARDOWN")
    print("="*70 + "\n")


@pytest.fixture(scope="function")
def performance_metrics():
    """
    Fixture to track performance metrics for tests.

    Returns a dictionary that tests can populate with metrics.
    """
    metrics = {
        "start_time": None,
        "end_time": None,
        "response_times": [],
        "errors": []
    }

    yield metrics

    # Print metrics after test if any were collected
    if metrics["response_times"]:
        import statistics
        times = metrics["response_times"]
        print(f"\nPerformance Metrics:")
        print(f"  Requests: {len(times)}")
        print(f"  Mean: {statistics.mean(times):.2f}ms")
        print(f"  Median: {statistics.median(times):.2f}ms")
        print(f"  Min: {min(times):.2f}ms")
        print(f"  Max: {max(times):.2f}ms")


# Skip markers for missing services
def pytest_runtest_setup(item):
    """
    Setup for each test item.

    Automatically skip tests if required services are not available.
    """
    # Skip tests requiring backend if it's not running
    if item.get_closest_marker("requires_backend"):
        if not getattr(pytest, "backend_available", False):
            pytest.skip("Backend service not running")

    # Skip tests requiring database if it's not running
    if item.get_closest_marker("requires_database"):
        if not getattr(pytest, "database_available", False):
            pytest.skip("Database service not running")


# Pytest command line options
def pytest_addoption(parser):
    """Add custom command line options."""
    parser.addoption(
        "--backend-url",
        action="store",
        default="http://localhost:8000",
        help="Backend API URL"
    )
    parser.addoption(
        "--skip-slow",
        action="store_true",
        default=False,
        help="Skip slow running tests"
    )
    parser.addoption(
        "--performance-only",
        action="store_true",
        default=False,
        help="Run only performance tests"
    )


def pytest_collection_modifyitems(config, items):
    """
    Modify test collection based on command line options.
    """
    skip_slow = config.getoption("--skip-slow")
    performance_only = config.getoption("--performance-only")

    for item in items:
        # Skip slow tests if --skip-slow is set
        if skip_slow and item.get_closest_marker("slow"):
            item.add_marker(pytest.mark.skip(reason="Skipping slow test"))

        # Skip non-performance tests if --performance-only is set
        if performance_only and not item.get_closest_marker("performance"):
            item.add_marker(pytest.mark.skip(reason="Not a performance test"))


# Test result reporting
@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    Hook to customize test reporting.
    """
    outcome = yield
    report = outcome.get_result()

    # Add custom attributes to report
    if report.when == "call":
        # Store test duration
        report.duration_ms = report.duration * 1000

        # Print duration for slow tests
        if report.duration > 1.0:  # More than 1 second
            print(f"\n⚠ Test took {report.duration:.2f}s")
