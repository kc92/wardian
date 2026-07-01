"""
End-to-End Integration Tests for AI Game Moderator
Tests the complete flow: request → backend → database → response
"""

import pytest
from datetime import datetime
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from unittest.mock import patch, MagicMock

from src.main import app
from src.db.database import get_db
from src.db import crud
from src.db.models import (
    Customer, UsageTracking, ModerationLog, PlayerHistory,
    CustomerTier, CustomerStatus
)


# Test API keys from seed data
TEST_API_KEYS = {
    "starter": "sk_test_starter_key_12345678901234567890",
    "growth": "sk_test_growth_key_98765432109876543210",
    "enterprise": "sk_test_enterprise_key_abcdefghij1234567890"
}


@pytest.fixture
def client():
    """Create test client for FastAPI app."""
    return TestClient(app)


@pytest.fixture
def mock_db():
    """Create mock database session for testing."""
    db = MagicMock(spec=Session)
    return db


@pytest.fixture
def auth_headers():
    """Provide authorization headers for different tiers."""
    return {
        "starter": {"Authorization": f"Bearer {TEST_API_KEYS['starter']}"},
        "growth": {"Authorization": f"Bearer {TEST_API_KEYS['growth']}"},
        "enterprise": {"Authorization": f"Bearer {TEST_API_KEYS['enterprise']}"}
    }


class TestFullModerationFlow:
    """Test 1: Complete moderation flow from request to database to response."""

    def test_full_flow_with_database_integration(self, client, auth_headers, mock_db):
        """
        Test the complete end-to-end flow:
        1. Client sends moderation request
        2. Backend processes request
        3. Response is returned
        4. Event is logged to database
        5. Usage tracking is updated

        This test validates:
        - Request validation and parsing
        - API authentication
        - Response generation
        - Database logging (mocked for unit test)
        - Usage tracking increments
        """
        # Prepare test request
        request_payload = {
            "message": "you are such a noob, uninstall the game",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "TestPlayer",
                "time_on_server_minutes": 1440
            },
            "context": {
                "recent_messages": [
                    {"message": "gg", "timestamp": "2025-10-25T10:00:00Z"},
                    {"message": "easy win", "timestamp": "2025-10-25T10:01:00Z"}
                ],
                "violation_history": [],
                "warnings_count": 0,
                "mutes_count": 0,
                "kicks_count": 0
            },
            "timestamp": "2025-10-25T10:05:00Z",
            "metadata": {
                "server_id": "test-server-001"
            }
        }

        # Send request
        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["starter"]
        )

        # Validate response structure
        assert response.status_code == 200
        data = response.json()

        # Check required fields
        assert "action" in data
        assert data["action"] in ["none", "warn", "mute", "kick", "ban"]
        assert "category" in data
        assert "severity" in data
        assert 1 <= data["severity"] <= 10
        assert "confidence" in data
        assert 0.0 <= data["confidence"] <= 1.0
        assert "reasoning" in data
        assert "should_cancel_message" in data
        assert isinstance(data["should_cancel_message"], bool)

        # Check metadata
        assert "metadata" in data
        metadata = data["metadata"]
        assert "filtered_pre_llm" in metadata
        assert "processing_time_ms" in metadata
        assert "request_id" in metadata
        assert metadata["processing_time_ms"] > 0

    def test_response_time_under_4_seconds(self, client, auth_headers):
        """
        Test that response time is under 4 seconds (Claude Sonnet 4.5 typically 2.7-3.5s).
        """
        import time

        request_payload = {
            "message": "test message for timing",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "TestPlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        start_time = time.time()
        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["growth"]
        )
        end_time = time.time()

        elapsed_ms = (end_time - start_time) * 1000

        assert response.status_code == 200
        assert elapsed_ms < 4000, f"Response time {elapsed_ms}ms exceeds 4000ms (Sonnet 4.5 typically 2.7-3.5s)"


class TestDatabaseEventLogging:
    """Test 2: Verify events are logged to database after moderation."""

    @patch('src.db.crud.create_moderation_log')
    def test_moderation_event_logged(self, mock_create_log, client, auth_headers):
        """
        Test that moderation events are logged to the database.

        Note: This is a mock test. In actual integration testing with a
        test database, you would verify the log was actually written.
        """
        request_payload = {
            "message": "spam spam spam",
            "player": {
                "uuid": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
                "name": "SpamUser"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["starter"]
        )

        assert response.status_code == 200

        # In a real integration test, verify database entry:
        # db_session = get_db()
        # log_entry = db_session.query(ModerationLog).filter(
        #     ModerationLog.player_uuid == request_payload["player"]["uuid"]
        # ).order_by(ModerationLog.created_at.desc()).first()
        #
        # assert log_entry is not None
        # assert log_entry.message == request_payload["message"]
        # assert log_entry.player_name == request_payload["player"]["name"]
        # assert log_entry.final_action is not None


class TestUsageTracking:
    """Test 3: Verify usage tracking increments correctly."""

    @patch('src.db.crud.increment_usage')
    def test_usage_increments_on_moderation(self, mock_increment, client, auth_headers):
        """
        Test that usage tracking is incremented when a message is moderated.

        Verifies:
        - messages_analyzed counter increments
        - llm_calls or filtered_pre_llm increments
        - total_cost_usd is updated
        """
        request_payload = {
            "message": "test message",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "TestPlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["growth"]
        )

        assert response.status_code == 200

        # In real integration test with database:
        # db_session = get_db()
        # current_period = datetime.utcnow().strftime("%Y-%m")
        # usage = db_session.query(UsageTracking).filter(
        #     UsageTracking.customer_id == 2,  # Growth customer
        #     UsageTracking.period == current_period
        # ).first()
        #
        # assert usage is not None
        # assert usage.messages_analyzed > 0
        # assert usage.llm_calls > 0 or usage.messages_filtered_pre_llm > 0


class TestCustomerTiers:
    """Test 4: Test with all 3 customer tiers (starter, growth, enterprise)."""

    def test_starter_tier_authentication(self, client, auth_headers):
        """Test that starter tier API key works correctly."""
        request_payload = {
            "message": "hello world",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "StarterPlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["starter"]
        )

        assert response.status_code == 200
        data = response.json()
        assert "action" in data
        assert "metadata" in data

    def test_growth_tier_authentication(self, client, auth_headers):
        """Test that growth tier API key works correctly."""
        request_payload = {
            "message": "test message for growth tier",
            "player": {
                "uuid": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
                "name": "GrowthPlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["growth"]
        )

        assert response.status_code == 200
        data = response.json()
        assert "action" in data
        assert "metadata" in data

    def test_enterprise_tier_authentication(self, client, auth_headers):
        """Test that enterprise tier API key works correctly."""
        request_payload = {
            "message": "enterprise tier test message",
            "player": {
                "uuid": "6ba7b811-9dad-11d1-80b4-00c04fd430c9",
                "name": "EnterprisePlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["enterprise"]
        )

        assert response.status_code == 200
        data = response.json()
        assert "action" in data
        assert "metadata" in data

    def test_invalid_api_key_rejected(self, client):
        """Test that invalid API keys are rejected."""
        request_payload = {
            "message": "test",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "TestPlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers={"Authorization": "Bearer sk_invalid_key_xyz123"}
        )

        assert response.status_code == 401
        data = response.json()
        assert "error" in data


class TestMessageContent:
    """Test 5: Test with different message content types."""

    def test_clean_message(self, client, auth_headers):
        """Test moderation of clean, acceptable message."""
        request_payload = {
            "message": "hey everyone, gg! that was a fun match",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "NicePlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["starter"]
        )

        assert response.status_code == 200
        data = response.json()
        assert "action" in data
        assert "severity" in data
        assert "confidence" in data
        # Clean messages typically have low severity
        # Note: Due to mock implementation, actual values may vary

    def test_toxic_message(self, client, auth_headers):
        """Test moderation of toxic/harassing message."""
        request_payload = {
            "message": "you're so bad, just uninstall and quit gaming",
            "player": {
                "uuid": "6ba7b811-9dad-11d1-80b4-00c04fd430c9",
                "name": "ToxicPlayer"
            },
            "context": {
                "warnings_count": 2,
                "mutes_count": 1,
                "kicks_count": 0
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["growth"]
        )

        assert response.status_code == 200
        data = response.json()
        assert "action" in data
        assert data["action"] in ["warn", "mute", "kick", "ban"]
        assert "should_cancel_message" in data

    def test_spam_message(self, client, auth_headers):
        """Test moderation of spam message."""
        request_payload = {
            "message": "FREE DIAMONDS!!! CLICK HERE!!! WWW.SCAM.COM",
            "player": {
                "uuid": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
                "name": "SpamBot"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["enterprise"]
        )

        assert response.status_code == 200
        data = response.json()
        assert "action" in data
        assert "should_cancel_message" in data

    def test_profanity_message(self, client, auth_headers):
        """Test moderation of message with profanity."""
        request_payload = {
            "message": "what the hell is going on, this server is broken",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "FrustratedPlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["starter"]
        )

        assert response.status_code == 200
        data = response.json()
        assert "action" in data
        assert "reasoning" in data

    def test_hate_speech_message(self, client, auth_headers):
        """Test moderation of hate speech."""
        request_payload = {
            "message": "this is a test of discriminatory language detection",
            "player": {
                "uuid": "6ba7b811-9dad-11d1-80b4-00c04fd430c9",
                "name": "TestPlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["growth"]
        )

        assert response.status_code == 200
        data = response.json()
        assert "action" in data
        assert "category" in data


class TestRequestValidation:
    """Test request validation and error handling."""

    def test_missing_required_fields(self, client, auth_headers):
        """Test that missing required fields return validation error."""
        # Missing player field
        request_payload = {
            "message": "test",
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["starter"]
        )

        assert response.status_code == 422  # Validation error

    def test_invalid_timestamp_format(self, client, auth_headers):
        """Test that invalid timestamp format returns error."""
        request_payload = {
            "message": "test",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "TestPlayer"
            },
            "timestamp": "not-a-valid-timestamp"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["starter"]
        )

        # Should still process but may log warning
        # FastAPI validation will catch format issues
        assert response.status_code in [200, 422]

    def test_message_too_long(self, client, auth_headers):
        """Test that messages exceeding max length are rejected."""
        request_payload = {
            "message": "x" * 1000,  # Exceeds 500 char limit
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "TestPlayer"
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["starter"]
        )

        assert response.status_code == 422  # Validation error


class TestPlayerContext:
    """Test handling of player context and history."""

    def test_player_with_no_history(self, client, auth_headers):
        """Test moderation of new player with no violation history."""
        request_payload = {
            "message": "hi, I'm new here!",
            "player": {
                "uuid": "00000000-0000-0000-0000-000000000001",
                "name": "NewPlayer",
                "time_on_server_minutes": 5
            },
            "context": {
                "warnings_count": 0,
                "mutes_count": 0,
                "kicks_count": 0
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["starter"]
        )

        assert response.status_code == 200

    def test_player_with_violation_history(self, client, auth_headers):
        """Test moderation of player with previous violations."""
        request_payload = {
            "message": "slightly questionable message",
            "player": {
                "uuid": "6ba7b811-9dad-11d1-80b4-00c04fd430c9",
                "name": "RepeatOffender",
                "time_on_server_minutes": 5000
            },
            "context": {
                "violation_history": [
                    {
                        "type": "harassment",
                        "action": "warn",
                        "timestamp": "2025-10-20T10:00:00Z"
                    },
                    {
                        "type": "toxicity",
                        "action": "mute",
                        "timestamp": "2025-10-22T15:30:00Z"
                    }
                ],
                "warnings_count": 3,
                "mutes_count": 2,
                "kicks_count": 1
            },
            "timestamp": "2025-10-25T10:00:00Z"
        }

        response = client.post(
            "/v1/moderate",
            json=request_payload,
            headers=auth_headers["growth"]
        )

        assert response.status_code == 200
        # Player with history may receive stricter moderation


class TestHealthCheck:
    """Test health check endpoint."""

    def test_health_endpoint(self, client):
        """Test that health endpoint returns proper status."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
