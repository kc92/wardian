"""Tests for health check endpoint."""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime


def test_health_endpoint_success(client: TestClient) -> None:
    """Test that health endpoint returns 200 OK."""
    response = client.get("/health")

    assert response.status_code == 200


def test_health_endpoint_response_structure(client: TestClient) -> None:
    """Test that health endpoint returns correct response structure."""
    response = client.get("/health")
    data = response.json()

    # Check all required fields are present
    assert "status" in data
    assert "timestamp" in data
    assert "version" in data


def test_health_endpoint_status_value(client: TestClient) -> None:
    """Test that health endpoint returns 'healthy' status."""
    response = client.get("/health")
    data = response.json()

    assert data["status"] == "healthy"


def test_health_endpoint_version(client: TestClient) -> None:
    """Test that health endpoint returns correct version."""
    response = client.get("/health")
    data = response.json()

    assert data["version"] == "0.1.0"


def test_health_endpoint_timestamp_format(client: TestClient) -> None:
    """Test that health endpoint returns valid ISO 8601 timestamp."""
    response = client.get("/health")
    data = response.json()

    # Should be able to parse as ISO 8601
    timestamp = data["timestamp"]
    assert timestamp.endswith("Z")

    # Parse to verify it's valid ISO format
    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        pytest.fail("Timestamp is not valid ISO 8601 format")


def test_health_endpoint_no_auth_required(client: TestClient) -> None:
    """Test that health endpoint doesn't require authentication."""
    # Should work without Authorization header
    response = client.get("/health")

    assert response.status_code == 200
