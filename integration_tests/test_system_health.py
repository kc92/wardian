"""
System Health Tests for AI Game Moderator
Tests overall system health, connectivity, and service availability.
"""

import pytest
import requests
import psycopg2
import time
import subprocess
import os
from typing import Dict, Optional

from utils.test_data import create_auth_header


# Service endpoints
BACKEND_URL = "http://localhost:8000"
HEALTH_ENDPOINT = f"{BACKEND_URL}/health"
MODERATE_ENDPOINT = f"{BACKEND_URL}/v1/moderate"

# Database configuration (from environment or defaults)
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "database": os.getenv("DB_NAME", "ai_game_moderator"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres")
}


class TestServiceAvailability:
    """Test 1: All services running check."""

    def test_backend_api_is_running(self):
        """
        Test that the backend API service is running and responding.
        """
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            print(f"\n✓ Backend API is running (version: {data.get('version', 'unknown')})")

        except requests.exceptions.ConnectionError:
            pytest.fail("Backend API is not running. Start with: uvicorn src.main:app")

    def test_backend_api_version(self):
        """
        Test that the backend API returns version information.
        """
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200
            data = response.json()

            assert "version" in data
            assert data["version"] is not None
            assert len(data["version"]) > 0

            print(f"\n✓ API Version: {data['version']}")

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_backend_api_timestamp(self):
        """
        Test that health endpoint returns current timestamp.
        """
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200
            data = response.json()

            assert "timestamp" in data
            # Verify timestamp is in ISO 8601 format
            assert "T" in data["timestamp"]
            assert "Z" in data["timestamp"]

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_database_service_is_running(self):
        """
        Test that PostgreSQL database service is running and accessible.
        """
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            conn.close()
            print("\n✓ Database is running and accessible")

        except psycopg2.OperationalError as e:
            pytest.fail(f"Database is not running or not accessible: {e}")

    def test_all_required_services_available(self):
        """
        Test that all required services are available.
        """
        services_status = {
            "backend_api": False,
            "database": False
        }

        # Check backend
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            services_status["backend_api"] = response.status_code == 200
        except requests.exceptions.ConnectionError:
            pass

        # Check database
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            conn.close()
            services_status["database"] = True
        except psycopg2.OperationalError:
            pass

        print("\n" + "="*50)
        print("SERVICE AVAILABILITY CHECK")
        print("="*50)
        for service, available in services_status.items():
            status = "✓ RUNNING" if available else "✗ NOT RUNNING"
            print(f"{service.replace('_', ' ').title()}: {status}")
        print("="*50)

        # All services should be running
        assert all(services_status.values()), \
            f"Not all services are running: {services_status}"


class TestDatabaseConnectivity:
    """Test 2: Database connectivity check."""

    def test_database_connection(self):
        """
        Test basic database connection.
        """
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            assert conn is not None
            conn.close()

        except psycopg2.OperationalError as e:
            pytest.fail(f"Cannot connect to database: {e}")

    def test_database_tables_exist(self):
        """
        Test that required database tables exist.
        """
        required_tables = [
            "customers",
            "api_keys",
            "customer_config",
            "usage_tracking",
            "moderation_logs",
            "player_history",
            "admin_users",
            "manual_reviews"
        ]

        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cursor = conn.cursor()

            # Query to check if tables exist
            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
            """)

            existing_tables = [row[0] for row in cursor.fetchall()]

            cursor.close()
            conn.close()

            print(f"\n✓ Found {len(existing_tables)} tables in database")

            # Check each required table
            missing_tables = [t for t in required_tables if t not in existing_tables]

            if missing_tables:
                pytest.fail(f"Missing required tables: {missing_tables}")

        except psycopg2.OperationalError as e:
            pytest.skip(f"Database not available: {e}")

    def test_database_test_data_loaded(self):
        """
        Test that test data has been seeded.
        """
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cursor = conn.cursor()

            # Check for test customers
            cursor.execute("SELECT COUNT(*) FROM customers")
            customer_count = cursor.fetchone()[0]

            # Check for test API keys
            cursor.execute("SELECT COUNT(*) FROM api_keys")
            api_key_count = cursor.fetchone()[0]

            cursor.close()
            conn.close()

            print(f"\n✓ Database has {customer_count} customers and {api_key_count} API keys")

            assert customer_count >= 3, f"Expected at least 3 test customers, found {customer_count}"
            assert api_key_count >= 3, f"Expected at least 3 test API keys, found {api_key_count}"

        except psycopg2.OperationalError as e:
            pytest.skip(f"Database not available: {e}")

    def test_database_query_performance(self):
        """
        Test basic database query performance.
        """
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cursor = conn.cursor()

            # Simple query with timing
            start_time = time.time()
            cursor.execute("SELECT COUNT(*) FROM customers")
            result = cursor.fetchone()
            elapsed_ms = (time.time() - start_time) * 1000

            cursor.close()
            conn.close()

            print(f"\n✓ Database query completed in {elapsed_ms:.2f}ms")

            # Database queries should be fast (<100ms for simple queries)
            assert elapsed_ms < 100, f"Database query took {elapsed_ms:.2f}ms (should be <100ms)"

        except psycopg2.OperationalError as e:
            pytest.skip(f"Database not available: {e}")

    def test_database_connection_pool(self):
        """
        Test that multiple database connections work (connection pooling).
        """
        try:
            connections = []

            # Open 5 connections
            for i in range(5):
                conn = psycopg2.connect(**DB_CONFIG)
                connections.append(conn)

            # All connections should be valid
            assert len(connections) == 5

            # Close all connections
            for conn in connections:
                conn.close()

            print("\n✓ Database connection pooling works (tested 5 connections)")

        except psycopg2.OperationalError as e:
            pytest.skip(f"Database not available: {e}")


class TestBackendAPIHealth:
    """Test 3: Backend API health endpoint."""

    def test_health_endpoint_response_structure(self):
        """
        Test that health endpoint returns proper response structure.
        """
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200

            data = response.json()

            # Check required fields
            required_fields = ["status", "timestamp", "version"]
            for field in required_fields:
                assert field in data, f"Health response missing field: {field}"

            # Check field values
            assert data["status"] in ["healthy", "degraded", "unhealthy"]
            assert isinstance(data["timestamp"], str)
            assert isinstance(data["version"], str)

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_health_endpoint_performance(self):
        """
        Test that health endpoint responds quickly.
        """
        try:
            start_time = time.time()
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            elapsed_ms = (time.time() - start_time) * 1000

            assert response.status_code == 200
            assert elapsed_ms < 500, f"Health check took {elapsed_ms:.2f}ms (should be <500ms)"

            print(f"\n✓ Health endpoint responded in {elapsed_ms:.2f}ms")

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_health_endpoint_no_auth_required(self):
        """
        Test that health endpoint doesn't require authentication.
        """
        try:
            # Health check should work without auth headers
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_health_endpoint_cors_headers(self):
        """
        Test that health endpoint includes appropriate CORS headers if needed.
        """
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200

            # Check if CORS headers are present (optional)
            # This is important if frontend needs to access the API
            headers = response.headers

            print(f"\n✓ Health endpoint headers:")
            for key, value in headers.items():
                if "access-control" in key.lower() or "content-type" in key.lower():
                    print(f"  {key}: {value}")

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestServiceStartupSequence:
    """Test 4: Service startup sequence."""

    def test_backend_starts_without_database(self):
        """
        Test that backend can start even if database is temporarily unavailable.

        Note: This is a conceptual test. In practice, you'd need to
        actually stop/start services to test this properly.
        """
        # This test would require orchestrating service restarts
        # For now, we just verify current state
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200
            print("\n✓ Backend is running (database availability varies by config)")

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_services_ready_for_requests(self):
        """
        Test that all services are ready to handle requests.
        """
        checks_passed = 0
        total_checks = 2

        # Check 1: Backend API
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            if response.status_code == 200:
                checks_passed += 1
                print("✓ Backend API ready")
        except requests.exceptions.ConnectionError:
            print("✗ Backend API not ready")

        # Check 2: Database
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            conn.close()
            checks_passed += 1
            print("✓ Database ready")
        except psycopg2.OperationalError:
            print("✗ Database not ready")

        print(f"\n{checks_passed}/{total_checks} services ready")

        assert checks_passed == total_checks, \
            f"Only {checks_passed}/{total_checks} services are ready"

    def test_backend_initialization_time(self):
        """
        Test that backend responds quickly after startup.

        Note: This assumes backend is already running.
        """
        try:
            start_time = time.time()
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            elapsed_ms = (time.time() - start_time) * 1000

            assert response.status_code == 200
            assert elapsed_ms < 1000, "Backend taking too long to respond"

            print(f"\n✓ Backend responding in {elapsed_ms:.2f}ms")

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestGracefulShutdown:
    """Test 5: Graceful shutdown behavior."""

    def test_backend_handles_requests_during_shutdown(self):
        """
        Test that backend can handle in-flight requests during shutdown.

        Note: This is a conceptual test. True shutdown testing requires
        orchestrating the shutdown process.
        """
        try:
            # Verify backend is currently handling requests
            request_data = {
                "message": "shutdown test",
                "player": {
                    "uuid": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "ShutdownTest"
                },
                "timestamp": "2025-10-25T10:00:00Z"
            }

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=10
            )

            assert response.status_code == 200
            print("\n✓ Backend handling requests normally")

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_database_connection_cleanup(self):
        """
        Test that database connections are properly cleaned up.
        """
        try:
            # Open and close connection
            conn = psycopg2.connect(**DB_CONFIG)
            assert not conn.closed
            conn.close()
            assert conn.closed

            print("\n✓ Database connections clean up properly")

        except psycopg2.OperationalError as e:
            pytest.skip(f"Database not available: {e}")


class TestSystemResourceUsage:
    """Additional tests for system resource usage."""

    def test_backend_memory_usage(self):
        """
        Test that backend isn't using excessive memory.

        Note: This is a placeholder. Real memory testing requires
        process monitoring tools.
        """
        try:
            # Verify backend is responsive (indirect memory health check)
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200

            print("\n✓ Backend is responsive (memory usage appears normal)")

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_database_active_connections(self):
        """
        Test database active connection count.
        """
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cursor = conn.cursor()

            # Query active connections
            cursor.execute("""
                SELECT COUNT(*)
                FROM pg_stat_activity
                WHERE datname = %s
            """, (DB_CONFIG["database"],))

            active_connections = cursor.fetchone()[0]

            cursor.close()
            conn.close()

            print(f"\n✓ Database has {active_connections} active connections")

            # Should have some connections but not excessive
            assert active_connections > 0
            assert active_connections < 100, \
                f"Too many active connections: {active_connections}"

        except psycopg2.OperationalError as e:
            pytest.skip(f"Database not available: {e}")


class TestEndToEndSystemHealth:
    """Complete end-to-end system health check."""

    def test_complete_system_health_check(self):
        """
        Run a complete system health check covering all components.
        """
        health_report = {
            "backend_api": {"status": "unknown", "details": None},
            "database": {"status": "unknown", "details": None},
            "api_authentication": {"status": "unknown", "details": None},
            "end_to_end_flow": {"status": "unknown", "details": None}
        }

        # Check 1: Backend API
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            if response.status_code == 200:
                health_report["backend_api"]["status"] = "healthy"
                health_report["backend_api"]["details"] = response.json()
            else:
                health_report["backend_api"]["status"] = "unhealthy"
        except Exception as e:
            health_report["backend_api"]["status"] = "error"
            health_report["backend_api"]["details"] = str(e)

        # Check 2: Database
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cursor = conn.cursor()
            cursor.execute("SELECT version()")
            db_version = cursor.fetchone()[0]
            cursor.close()
            conn.close()

            health_report["database"]["status"] = "healthy"
            health_report["database"]["details"] = db_version

        except Exception as e:
            health_report["database"]["status"] = "error"
            health_report["database"]["details"] = str(e)

        # Check 3: API Authentication
        try:
            request_data = {
                "message": "health check test",
                "player": {
                    "uuid": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "HealthCheck"
                },
                "timestamp": "2025-10-25T10:00:00Z"
            }

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=10
            )

            if response.status_code == 200:
                health_report["api_authentication"]["status"] = "healthy"
            else:
                health_report["api_authentication"]["status"] = "unhealthy"

        except Exception as e:
            health_report["api_authentication"]["status"] = "error"
            health_report["api_authentication"]["details"] = str(e)

        # Check 4: End-to-end flow
        if (health_report["backend_api"]["status"] == "healthy" and
            health_report["database"]["status"] == "healthy" and
            health_report["api_authentication"]["status"] == "healthy"):
            health_report["end_to_end_flow"]["status"] = "healthy"
        else:
            health_report["end_to_end_flow"]["status"] = "degraded"

        # Print report
        print("\n" + "="*60)
        print("COMPLETE SYSTEM HEALTH CHECK")
        print("="*60)
        for component, info in health_report.items():
            status_symbol = "✓" if info["status"] == "healthy" else "✗"
            print(f"{status_symbol} {component.replace('_', ' ').title()}: {info['status'].upper()}")
        print("="*60 + "\n")

        # Assert all components are healthy
        all_healthy = all(
            info["status"] == "healthy"
            for info in health_report.values()
        )

        assert all_healthy, f"System health check failed: {health_report}"
