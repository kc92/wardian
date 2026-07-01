"""Tests for API key authentication."""

import pytest
from fastapi.testclient import TestClient


def test_missing_api_key(client: TestClient) -> None:
    """Test that requests without API key are rejected."""
    response = client.post(
        "/v1/moderate",
        json={
            "message": "test",
            "player": {"uuid": "test-uuid", "name": "test"},
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    assert response.status_code == 401
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "missing_api_key"
    assert data["error"]["type"] == "authentication_error"


def test_invalid_api_key_format(client: TestClient) -> None:
    """Test that invalid API key format is rejected."""
    response = client.post(
        "/v1/moderate",
        headers={"Authorization": "Bearer invalid_key"},
        json={
            "message": "test",
            "player": {"uuid": "test-uuid", "name": "test"},
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    assert response.status_code == 401
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "invalid_api_key"


def test_invalid_api_key_value(client: TestClient) -> None:
    """Test that non-existent API key is rejected."""
    response = client.post(
        "/v1/moderate",
        headers={"Authorization": "Bearer sk_test_invalid123"},
        json={
            "message": "test",
            "player": {"uuid": "test-uuid", "name": "test"},
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    assert response.status_code == 401
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "invalid_api_key"


def test_valid_api_key(client: TestClient, valid_auth_header: dict) -> None:
    """Test that valid API key is accepted."""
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

    # Should not be 401
    assert response.status_code != 401
    # Should be 200 (success) or 400 (other validation error, but not auth)
    assert response.status_code in [200, 400, 422]


def test_invalid_authorization_scheme(client: TestClient) -> None:
    """Test that non-Bearer authorization scheme is rejected."""
    response = client.post(
        "/v1/moderate",
        headers={"Authorization": "Basic sk_test_abc123"},
        json={
            "message": "test",
            "player": {"uuid": "test-uuid", "name": "test"},
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    assert response.status_code == 401
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "invalid_api_key"


def test_malformed_authorization_header(client: TestClient) -> None:
    """Test that malformed authorization header is rejected."""
    response = client.post(
        "/v1/moderate",
        headers={"Authorization": "sk_test_abc123"},  # Missing "Bearer"
        json={
            "message": "test",
            "player": {"uuid": "test-uuid", "name": "test"},
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    assert response.status_code == 401
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "invalid_api_key"


def test_multiple_valid_api_keys(client: TestClient) -> None:
    """Test that different valid API keys work."""
    # Use the actual API keys from database seed data
    valid_keys = [
        "sk_test_starter_key_12345678901234567890",  # Customer 1 - Starter
        "sk_test_growth_key_98765432109876543210",   # Customer 2 - Growth
        "sk_test_enterprise_key_abcdefghij1234567890",  # Customer 3 - Enterprise
    ]

    for api_key in valid_keys:
        response = client.post(
            "/v1/moderate",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "message": "test message",
                "player": {
                    "uuid": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "testplayer",
                },
                "timestamp": "2025-10-24T15:00:00Z",
            },
        )

        # Should not be 401 for valid keys
        assert response.status_code != 401, f"Failed for key: {api_key}"


def test_error_response_structure(client: TestClient) -> None:
    """Test that authentication errors return proper error structure."""
    response = client.post(
        "/v1/moderate",
        json={
            "message": "test",
            "player": {"uuid": "test-uuid", "name": "test"},
            "timestamp": "2025-10-24T15:00:00Z",
        },
    )

    assert response.status_code == 401
    data = response.json()

    # Verify error response structure
    assert "error" in data
    error = data["error"]
    assert "code" in error
    assert "message" in error
    assert "type" in error
    assert error["type"] == "authentication_error"
