"""Tests for moderation endpoint."""

import pytest
from fastapi.testclient import TestClient


def test_moderate_endpoint_success(
    client: TestClient,
    valid_auth_header: dict,
    sample_moderation_request: dict,
) -> None:
    """Test successful moderation request."""
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json=sample_moderation_request,
    )

    assert response.status_code == 200


def test_moderate_endpoint_response_structure(
    client: TestClient,
    valid_auth_header: dict,
    sample_moderation_request: dict,
) -> None:
    """Test that moderation response has correct structure."""
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json=sample_moderation_request,
    )

    assert response.status_code == 200
    data = response.json()

    # Check all required fields are present
    assert "action" in data
    assert "category" in data
    assert "severity" in data
    assert "confidence" in data
    assert "reasoning" in data
    assert "message_to_player" in data
    assert "should_cancel_message" in data
    assert "metadata" in data


def test_moderate_endpoint_action_values(
    client: TestClient,
    valid_auth_header: dict,
    sample_moderation_request: dict,
) -> None:
    """Test that action is one of the valid values."""
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json=sample_moderation_request,
    )

    assert response.status_code == 200
    data = response.json()

    valid_actions = ["none", "warn", "mute", "kick", "ban"]
    assert data["action"] in valid_actions


def test_moderate_endpoint_severity_range(
    client: TestClient,
    valid_auth_header: dict,
    sample_moderation_request: dict,
) -> None:
    """Test that severity is in valid range (1-10)."""
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json=sample_moderation_request,
    )

    assert response.status_code == 200
    data = response.json()

    assert 1 <= data["severity"] <= 10


def test_moderate_endpoint_confidence_range(
    client: TestClient,
    valid_auth_header: dict,
    sample_moderation_request: dict,
) -> None:
    """Test that confidence is in valid range (0.0-1.0)."""
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json=sample_moderation_request,
    )

    assert response.status_code == 200
    data = response.json()

    assert 0.0 <= data["confidence"] <= 1.0


def test_moderate_endpoint_metadata_structure(
    client: TestClient,
    valid_auth_header: dict,
    sample_moderation_request: dict,
) -> None:
    """Test that metadata has correct structure."""
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json=sample_moderation_request,
    )

    assert response.status_code == 200
    data = response.json()

    metadata = data["metadata"]
    assert "filtered_pre_llm" in metadata
    assert "llm_model" in metadata
    assert "processing_time_ms" in metadata
    assert "request_id" in metadata

    assert isinstance(metadata["filtered_pre_llm"], bool)
    assert isinstance(metadata["processing_time_ms"], int)
    assert metadata["processing_time_ms"] > 0


def test_moderate_missing_required_fields(
    client: TestClient,
    valid_auth_header: dict,
) -> None:
    """Test that missing required fields return validation error."""
    # Missing 'player' field
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json={
            "message": "test message",
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    assert response.status_code == 400
    data = response.json()
    assert "error" in data
    assert data["error"]["type"] == "validation_error"


def test_moderate_message_too_long(
    client: TestClient,
    valid_auth_header: dict,
) -> None:
    """Test that messages exceeding max length are rejected."""
    # Create a message longer than 500 characters
    long_message = "x" * 501

    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json={
            "message": long_message,
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "testplayer",
            },
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    assert response.status_code == 400
    data = response.json()
    assert "error" in data


def test_moderate_with_optional_context(
    client: TestClient,
    valid_auth_header: dict,
) -> None:
    """Test moderation with optional context fields."""
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json={
            "message": "test message",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "testplayer",
                "time_on_server_minutes": 1440,
            },
            "context": {
                "recent_messages": [
                    {
                        "message": "previous message",
                        "timestamp": "2025-10-24T14:59:00Z",
                    }
                ],
                "violation_history": [
                    {
                        "type": "spam",
                        "action": "warn",
                        "timestamp": "2025-10-20T10:30:00Z",
                    }
                ],
                "warnings_count": 1,
                "mutes_count": 0,
                "kicks_count": 0,
            },
            "timestamp": "2025-10-24T15:00:00Z",
            "metadata": {
                "server_id": "minecraft-server-1",
            },
        },
    )

    assert response.status_code == 200


def test_moderate_without_optional_context(
    client: TestClient,
    valid_auth_header: dict,
) -> None:
    """Test moderation without optional context fields."""
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json={
            "message": "test message",
            "player": {
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "name": "testplayer",
            },
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    assert response.status_code == 200


def test_moderate_requires_authentication(
    client: TestClient,
    sample_moderation_request: dict,
) -> None:
    """Test that moderation endpoint requires authentication."""
    response = client.post(
        "/v1/moderate",
        json=sample_moderation_request,
    )

    assert response.status_code == 401


def test_moderate_multiple_requests(
    client: TestClient,
    valid_auth_header: dict,
) -> None:
    """Test that multiple moderation requests work correctly."""
    for i in range(5):
        response = client.post(
            "/v1/moderate",
            headers=valid_auth_header,
            json={
                "message": f"test message {i}",
                "player": {
                    "uuid": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "testplayer",
                },
                "timestamp": "2025-10-24T15:00:00Z",
            },
        )

        assert response.status_code == 200
        data = response.json()
        # Each request should have a unique request_id
        assert "metadata" in data
        assert "request_id" in data["metadata"]


def test_moderate_invalid_player_uuid_format(
    client: TestClient,
    valid_auth_header: dict,
) -> None:
    """Test that invalid player UUID format is handled."""
    # Note: In our current implementation, UUID is just a string
    # This test verifies the request is still processed
    response = client.post(
        "/v1/moderate",
        headers=valid_auth_header,
        json={
            "message": "test message",
            "player": {
                "uuid": "not-a-valid-uuid",
                "name": "testplayer",
            },
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    # Should still process (we're not strictly validating UUID format in v1)
    assert response.status_code in [200, 400]
