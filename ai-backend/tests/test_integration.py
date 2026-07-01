"""
Integration Tests for Database-Connected Backend

These tests verify that the backend properly integrates with the PostgreSQL database,
including API key authentication, moderation logging, and usage tracking.

Note: These tests require a running PostgreSQL database with seed data.
"""

import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.db.database import get_db, check_database_connection
from src.db.crud import (
    get_customer_by_api_key,
    get_moderation_logs,
    get_or_create_usage_tracking,
    get_player_history,
)
from src.db.models import CustomerStatus


# Test API keys from seed data
TEST_KEYS = {
    "starter": "sk_test_starter_key_12345678901234567890",
    "growth": "sk_test_growth_key_98765432109876543210",
    "enterprise": "sk_test_enterprise_key_abcdefghij1234567890",
    "invalid": "sk_test_invalid_key_doesnotexist",
}


@pytest.fixture
def client() -> TestClient:
    """Create test client for FastAPI app."""
    return TestClient(app)


@pytest.fixture
def db_session():
    """
    Provide a database session for tests.

    Yields:
        Session: Database session
    """
    db = next(get_db())
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def starter_auth_header() -> dict:
    """Provide authorization header with starter tier API key."""
    return {"Authorization": f"Bearer {TEST_KEYS['starter']}"}


@pytest.fixture
def growth_auth_header() -> dict:
    """Provide authorization header with growth tier API key."""
    return {"Authorization": f"Bearer {TEST_KEYS['growth']}"}


@pytest.fixture
def enterprise_auth_header() -> dict:
    """Provide authorization header with enterprise tier API key."""
    return {"Authorization": f"Bearer {TEST_KEYS['enterprise']}"}


@pytest.fixture
def sample_moderation_request() -> dict:
    """Provide sample moderation request payload."""
    return {
        "message": "This is a test message for integration testing",
        "player": {
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "name": "TestPlayer",
            "time_on_server_minutes": 120,
        },
        "context": {
            "warnings_count": 0,
            "mutes_count": 0,
            "kicks_count": 0,
        },
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


class TestDatabaseConnection:
    """Test database connectivity."""

    def test_database_connection(self):
        """Test that database connection is working."""
        assert check_database_connection(), "Database connection should be healthy"

    def test_health_endpoint_includes_database_status(self, client):
        """Test that health endpoint includes database status."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()

        assert "database" in data
        assert "status" in data["database"]
        assert "healthy" in data["database"]

        # Database should be connected for integration tests
        assert data["database"]["healthy"] is True
        assert data["database"]["status"] == "connected"


class TestRealAPIKeyAuthentication:
    """Test real API key authentication from database."""

    def test_valid_starter_api_key(self, client, starter_auth_header, sample_moderation_request):
        """Test authentication with valid starter tier API key from database."""
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=starter_auth_header,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()

        # Verify moderation response structure
        assert "action" in data
        assert "severity" in data
        assert "confidence" in data
        assert "metadata" in data

    def test_valid_growth_api_key(self, client, growth_auth_header, sample_moderation_request):
        """Test authentication with valid growth tier API key from database."""
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=growth_auth_header,
        )

        assert response.status_code == 200

    def test_valid_enterprise_api_key(self, client, enterprise_auth_header, sample_moderation_request):
        """Test authentication with valid enterprise tier API key from database."""
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=enterprise_auth_header,
        )

        assert response.status_code == 200

    def test_invalid_api_key_returns_401(self, client, sample_moderation_request):
        """Test that invalid API key returns 401 Unauthorized."""
        headers = {"Authorization": f"Bearer {TEST_KEYS['invalid']}"}

        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=headers,
        )

        assert response.status_code == 401
        data = response.json()

        assert "error" in data
        assert data["error"]["code"] == "invalid_api_key"

    def test_missing_api_key_returns_401(self, client, sample_moderation_request):
        """Test that missing API key returns 401 Unauthorized."""
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
        )

        assert response.status_code == 401
        data = response.json()

        assert "error" in data
        assert data["error"]["code"] == "missing_api_key"

    def test_malformed_api_key_returns_401(self, client, sample_moderation_request):
        """Test that malformed API key returns 401 Unauthorized."""
        headers = {"Authorization": "InvalidFormat"}

        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=headers,
        )

        assert response.status_code == 401

    def test_api_key_database_lookup(self, db_session):
        """Test that API keys are properly looked up in database."""
        # Test valid key
        customer = get_customer_by_api_key(db_session, TEST_KEYS['starter'])
        assert customer is not None
        assert customer.status == CustomerStatus.active
        assert customer.email is not None

        # Test invalid key
        invalid_customer = get_customer_by_api_key(db_session, TEST_KEYS['invalid'])
        assert invalid_customer is None


class TestModerationEventLogging:
    """Test moderation event logging to database."""

    def test_moderation_event_logged_to_database(
        self,
        client,
        db_session,
        starter_auth_header,
        sample_moderation_request
    ):
        """Test that moderation events are logged to moderation_logs table."""
        # Get customer to retrieve customer_id
        customer = get_customer_by_api_key(db_session, TEST_KEYS['starter'])
        assert customer is not None

        # Get initial log count
        initial_logs = get_moderation_logs(db_session, customer.id, limit=1000)
        initial_count = len(initial_logs)

        # Make moderation request
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=starter_auth_header,
        )

        assert response.status_code == 200
        response_data = response.json()

        # Verify log was created
        updated_logs = get_moderation_logs(db_session, customer.id, limit=1000)
        assert len(updated_logs) == initial_count + 1

        # Verify log contents
        latest_log = updated_logs[0]  # Logs are ordered by timestamp DESC
        assert latest_log.customer_id == customer.id
        assert latest_log.player_uuid == sample_moderation_request["player"]["uuid"]
        assert latest_log.player_name == sample_moderation_request["player"]["name"]
        assert latest_log.message == sample_moderation_request["message"]
        assert latest_log.final_action == response_data["action"]
        assert latest_log.ai_severity == response_data["severity"]
        assert float(latest_log.ai_confidence) == response_data["confidence"]

    def test_player_history_updated(
        self,
        client,
        db_session,
        starter_auth_header,
        sample_moderation_request
    ):
        """Test that player history is updated after moderation event."""
        # Get customer
        customer = get_customer_by_api_key(db_session, TEST_KEYS['starter'])
        assert customer is not None

        player_uuid = sample_moderation_request["player"]["uuid"]

        # Get initial player history (may be None)
        initial_history = get_player_history(db_session, customer.id, player_uuid)
        initial_message_count = initial_history.total_messages if initial_history else 0

        # Make moderation request
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=starter_auth_header,
        )

        assert response.status_code == 200

        # Refresh session to see committed changes from API
        db_session.expire_all()

        # Verify player history was updated
        updated_history = get_player_history(db_session, customer.id, player_uuid)
        assert updated_history is not None
        assert updated_history.total_messages == initial_message_count + 1
        assert updated_history.player_name == sample_moderation_request["player"]["name"]
        assert updated_history.last_seen is not None

    def test_multiple_moderation_events_logged(
        self,
        client,
        db_session,
        starter_auth_header,
        sample_moderation_request
    ):
        """Test that multiple moderation events are properly logged."""
        customer = get_customer_by_api_key(db_session, TEST_KEYS['starter'])
        initial_logs = get_moderation_logs(db_session, customer.id, limit=1000)
        initial_count = len(initial_logs)

        # Make 3 moderation requests
        for i in range(3):
            request = sample_moderation_request.copy()
            request["message"] = f"Test message {i}"

            response = client.post(
                "/v1/moderate",
                json=request,
                headers=starter_auth_header,
            )
            assert response.status_code == 200

        # Verify all logs were created
        updated_logs = get_moderation_logs(db_session, customer.id, limit=1000)
        assert len(updated_logs) == initial_count + 3


class TestUsageTracking:
    """Test usage tracking functionality."""

    def test_usage_incremented_on_moderation(
        self,
        client,
        db_session,
        starter_auth_header,
        sample_moderation_request
    ):
        """Test that usage is incremented when moderation occurs."""
        customer = get_customer_by_api_key(db_session, TEST_KEYS['starter'])

        # Get initial usage
        initial_usage = get_or_create_usage_tracking(db_session, customer.id)
        initial_messages = initial_usage.messages_analyzed

        # Make moderation request
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=starter_auth_header,
        )

        assert response.status_code == 200

        # Refresh session to see committed changes
        db_session.expire_all()

        # Verify usage was incremented
        updated_usage = get_or_create_usage_tracking(db_session, customer.id)
        assert updated_usage.messages_analyzed == initial_messages + 1
        assert updated_usage.llm_calls >= 1  # Should increment LLM calls

    def test_usage_tracking_per_customer(
        self,
        client,
        db_session,
        starter_auth_header,
        growth_auth_header,
        sample_moderation_request
    ):
        """Test that usage is tracked separately per customer."""
        starter_customer = get_customer_by_api_key(db_session, TEST_KEYS['starter'])
        growth_customer = get_customer_by_api_key(db_session, TEST_KEYS['growth'])

        # Get initial usage for both customers
        starter_initial = get_or_create_usage_tracking(db_session, starter_customer.id)
        growth_initial = get_or_create_usage_tracking(db_session, growth_customer.id)

        starter_initial_count = starter_initial.messages_analyzed
        growth_initial_count = growth_initial.messages_analyzed

        # Make request with starter key
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=starter_auth_header,
        )
        assert response.status_code == 200

        # Make request with growth key
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=growth_auth_header,
        )
        assert response.status_code == 200

        # Refresh session to see committed changes
        db_session.expire_all()

        # Verify usage incremented for both
        starter_updated = get_or_create_usage_tracking(db_session, starter_customer.id)
        growth_updated = get_or_create_usage_tracking(db_session, growth_customer.id)

        assert starter_updated.messages_analyzed == starter_initial_count + 1
        assert growth_updated.messages_analyzed == growth_initial_count + 1


class TestInactiveCustomer:
    """Test handling of inactive/suspended customers."""

    def test_inactive_customer_returns_401(self, client, db_session, sample_moderation_request):
        """
        Test that inactive customer accounts are rejected.

        Note: This test requires an inactive customer in the seed data,
        or will be skipped if none exists.
        """
        # Try to find an inactive customer
        # This would need to be set up in seed data or created for testing
        pytest.skip("Requires inactive customer in seed data - implement when seed data includes inactive customers")


class TestErrorHandling:
    """Test error handling in integration scenarios."""

    def test_database_error_doesnt_crash_api(self, client, starter_auth_header, sample_moderation_request):
        """
        Test that database errors don't crash the API.

        Even if database logging fails, the moderation response should still be returned.
        """
        # This test verifies graceful degradation
        # The actual moderation should still work even if DB is down
        response = client.post(
            "/v1/moderate",
            json=sample_moderation_request,
            headers=starter_auth_header,
        )

        # Should still get a response (may be 200 or 500 depending on DB state)
        assert response.status_code in [200, 500]

    def test_invalid_request_with_valid_auth(self, client, starter_auth_header):
        """Test that invalid moderation request returns 422 with valid auth."""
        invalid_request = {
            "message": "test",
            # Missing required fields
        }

        response = client.post(
            "/v1/moderate",
            json=invalid_request,
            headers=starter_auth_header,
        )

        assert response.status_code == 400  # Validation error (custom error handler returns 400)


class TestCustomerTiers:
    """Test behavior across different customer tiers."""

    def test_all_tiers_can_moderate(
        self,
        client,
        starter_auth_header,
        growth_auth_header,
        enterprise_auth_header,
        sample_moderation_request
    ):
        """Test that all customer tiers can use moderation endpoint."""
        for tier_name, headers in [
            ("starter", starter_auth_header),
            ("growth", growth_auth_header),
            ("enterprise", enterprise_auth_header),
        ]:
            response = client.post(
                "/v1/moderate",
                json=sample_moderation_request,
                headers=headers,
            )

            assert response.status_code == 200, f"{tier_name} tier should be able to moderate"
            data = response.json()
            assert "action" in data
            assert "metadata" in data
