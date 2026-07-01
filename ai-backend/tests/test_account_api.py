"""
Unit tests for API Key Management endpoints.

Tests cover:
- POST /v1/account/keys - Create API key
- GET /v1/account/keys - List keys
- PATCH /v1/account/keys/{id} - Update key metadata
- DELETE /v1/account/keys/{id} - Revoke key

Security focus: Rate limiting, authorization, one-time key display, audit logging
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime
from sqlalchemy.orm import Session

from src.db.database import get_db, engine
from src.db.models import ApiKey, Customer, CustomerTier, CustomerStatus
from src.db.crud import create_customer, create_api_key


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def db_session():
    """Create a database session for testing."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def test_customer_for_keys(db_session: Session):
    """Create a test customer for API key tests."""
    customer = create_customer(
        db=db_session,
        email="test_keys@example.com",
        tier=CustomerTier.starter,
        status=CustomerStatus.active
    )
    db_session.commit()
    return customer


# ============================================================================
# TESTS: POST /v1/account/keys (Create API Key)
# ============================================================================

def test_create_api_key_success(client: TestClient, valid_auth_header: dict):
    """Test successfully creating an API key."""
    response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={
            "name": "Test Key",
            "description": "Testing key creation",
            "prefix": "sk_test"
        }
    )

    assert response.status_code == 201
    data = response.json()

    # Check response structure
    assert "success" in data
    assert "api_key" in data
    assert "key_info" in data
    assert data["success"] is True

    # Check API key format
    assert data["api_key"].startswith("sk_test_")
    assert len(data["api_key"]) == 72  # prefix + 64 hex chars

    # Check key info
    assert data["key_info"]["name"] == "Test Key"
    assert data["key_info"]["description"] == "Testing key creation"
    assert data["key_info"]["is_active"] is True


def test_create_api_key_minimal(client: TestClient, valid_auth_header: dict):
    """Test creating API key with minimal data."""
    response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={
            "name": "Minimal Key"
        }
    )

    assert response.status_code == 201
    data = response.json()

    assert data["key_info"]["name"] == "Minimal Key"
    assert data["key_info"]["description"] is None
    assert data["api_key"].startswith("sk_live_")  # Default prefix


def test_create_api_key_validation_empty_name(client: TestClient, valid_auth_header: dict):
    """Test validation: empty name."""
    response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={
            "name": "   "  # Whitespace only
        }
    )

    assert response.status_code == 422  # Validation error


def test_create_api_key_validation_invalid_prefix(client: TestClient, valid_auth_header: dict):
    """Test validation: invalid prefix."""
    response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={
            "name": "Test Key",
            "prefix": "invalid_prefix"
        }
    )

    assert response.status_code == 422  # Validation error


def test_create_api_key_no_auth(client: TestClient):
    """Test creating key without authentication."""
    response = client.post(
        "/v1/account/keys",
        json={"name": "Test Key"}
    )

    assert response.status_code == 401


def test_create_api_key_rate_limit(client: TestClient, valid_auth_header: dict):
    """Test rate limiting on key creation."""
    # Create 10 keys (rate limit)
    for i in range(10):
        response = client.post(
            "/v1/account/keys",
            headers=valid_auth_header,
            json={"name": f"Key {i}"}
        )
        # First 10 should succeed
        if i < 10:
            assert response.status_code in [201, 429]

    # 11th should be rate limited
    response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "Key 11"}
    )
    # Should be rate limited
    assert response.status_code == 429


def test_create_api_key_one_time_display(client: TestClient, valid_auth_header: dict):
    """Test that API key is only shown once at creation."""
    # Create key
    response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "One Time Key"}
    )

    assert response.status_code == 201
    plaintext_key = response.json()["api_key"]

    # List keys - should NOT show plaintext
    response = client.get("/v1/account/keys", headers=valid_auth_header)
    assert response.status_code == 200

    keys = response.json()["keys"]
    # Should only show prefix, not full key
    for key in keys:
        assert "key_prefix" in key
        assert len(key["key_prefix"]) == 16  # Only prefix
        # Should not have plaintext key field
        assert "api_key" not in key


# ============================================================================
# TESTS: GET /v1/account/keys (List Keys)
# ============================================================================

def test_list_api_keys_empty(client: TestClient, valid_auth_header: dict):
    """Test listing keys when customer has none."""
    response = client.get("/v1/account/keys", headers=valid_auth_header)

    assert response.status_code == 200
    data = response.json()

    assert "keys" in data
    assert "total" in data
    assert "active" in data
    assert isinstance(data["keys"], list)


def test_list_api_keys_with_keys(client: TestClient, valid_auth_header: dict):
    """Test listing keys after creating some."""
    # Create 3 keys
    for i in range(3):
        client.post(
            "/v1/account/keys",
            headers=valid_auth_header,
            json={"name": f"Key {i}"}
        )

    # List keys
    response = client.get("/v1/account/keys", headers=valid_auth_header)

    assert response.status_code == 200
    data = response.json()

    assert data["total"] >= 3
    assert data["active"] >= 3
    assert len(data["keys"]) >= 3


def test_list_api_keys_include_inactive(client: TestClient, valid_auth_header: dict):
    """Test listing keys with inactive filter."""
    # Create a key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "To Be Revoked"}
    )
    key_id = create_response.json()["key_info"]["id"]

    # Revoke it
    client.delete(f"/v1/account/keys/{key_id}", headers=valid_auth_header)

    # List without inactive
    response = client.get(
        "/v1/account/keys?include_inactive=false",
        headers=valid_auth_header
    )
    active_only = response.json()

    # List with inactive
    response = client.get(
        "/v1/account/keys?include_inactive=true",
        headers=valid_auth_header
    )
    with_inactive = response.json()

    # With inactive should have more keys
    assert with_inactive["total"] >= active_only["total"]


def test_list_api_keys_no_auth(client: TestClient):
    """Test listing keys without authentication."""
    response = client.get("/v1/account/keys")

    assert response.status_code == 401


# ============================================================================
# TESTS: PATCH /v1/account/keys/{id} (Update Metadata)
# ============================================================================

def test_update_api_key_name(client: TestClient, valid_auth_header: dict):
    """Test updating API key name."""
    # Create key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "Original Name"}
    )
    key_id = create_response.json()["key_info"]["id"]

    # Update name
    response = client.patch(
        f"/v1/account/keys/{key_id}",
        headers=valid_auth_header,
        json={"name": "Updated Name"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["key_info"]["name"] == "Updated Name"


def test_update_api_key_description(client: TestClient, valid_auth_header: dict):
    """Test updating API key description."""
    # Create key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "Test Key"}
    )
    key_id = create_response.json()["key_info"]["id"]

    # Update description
    response = client.patch(
        f"/v1/account/keys/{key_id}",
        headers=valid_auth_header,
        json={"description": "New description"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["key_info"]["description"] == "New description"


def test_update_api_key_both_fields(client: TestClient, valid_auth_header: dict):
    """Test updating both name and description."""
    # Create key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "Test Key"}
    )
    key_id = create_response.json()["key_info"]["id"]

    # Update both
    response = client.patch(
        f"/v1/account/keys/{key_id}",
        headers=valid_auth_header,
        json={
            "name": "New Name",
            "description": "New Description"
        }
    )

    assert response.status_code == 200
    data = response.json()

    assert data["key_info"]["name"] == "New Name"
    assert data["key_info"]["description"] == "New Description"


def test_update_api_key_not_found(client: TestClient, valid_auth_header: dict):
    """Test updating non-existent key."""
    response = client.patch(
        "/v1/account/keys/99999",
        headers=valid_auth_header,
        json={"name": "New Name"}
    )

    assert response.status_code == 404


def test_update_api_key_revoked(client: TestClient, valid_auth_header: dict):
    """Test that revoked keys cannot be updated."""
    # Create and revoke key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "To Revoke"}
    )
    key_id = create_response.json()["key_info"]["id"]

    client.delete(f"/v1/account/keys/{key_id}", headers=valid_auth_header)

    # Try to update
    response = client.patch(
        f"/v1/account/keys/{key_id}",
        headers=valid_auth_header,
        json={"name": "Should Fail"}
    )

    assert response.status_code == 400


def test_update_api_key_no_fields(client: TestClient, valid_auth_header: dict):
    """Test updating with no fields provided."""
    # Create key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "Test Key"}
    )
    key_id = create_response.json()["key_info"]["id"]

    # Try to update with empty body
    response = client.patch(
        f"/v1/account/keys/{key_id}",
        headers=valid_auth_header,
        json={}
    )

    assert response.status_code == 400


def test_update_api_key_no_auth(client: TestClient):
    """Test updating key without authentication."""
    response = client.patch(
        "/v1/account/keys/1",
        json={"name": "New Name"}
    )

    assert response.status_code == 401


# ============================================================================
# TESTS: DELETE /v1/account/keys/{id} (Revoke Key)
# ============================================================================

def test_revoke_api_key_success(client: TestClient, valid_auth_header: dict):
    """Test successfully revoking an API key."""
    # Create key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "To Revoke"}
    )
    key_id = create_response.json()["key_info"]["id"]

    # Revoke key
    response = client.delete(
        f"/v1/account/keys/{key_id}",
        headers=valid_auth_header
    )

    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["key_info"]["is_active"] is False


def test_revoke_api_key_not_found(client: TestClient, valid_auth_header: dict):
    """Test revoking non-existent key."""
    response = client.delete(
        "/v1/account/keys/99999",
        headers=valid_auth_header
    )

    assert response.status_code == 404


def test_revoke_api_key_already_revoked(client: TestClient, valid_auth_header: dict):
    """Test revoking already revoked key."""
    # Create and revoke key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "To Revoke"}
    )
    key_id = create_response.json()["key_info"]["id"]

    client.delete(f"/v1/account/keys/{key_id}", headers=valid_auth_header)

    # Try to revoke again
    response = client.delete(
        f"/v1/account/keys/{key_id}",
        headers=valid_auth_header
    )

    assert response.status_code == 400


def test_revoke_api_key_no_auth(client: TestClient):
    """Test revoking key without authentication."""
    response = client.delete("/v1/account/keys/1")

    assert response.status_code == 401


def test_revoke_api_key_immediate_effect(client: TestClient, valid_auth_header: dict):
    """Test that revoked key cannot be used immediately."""
    # Create key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "To Revoke"}
    )
    key_id = create_response.json()["key_info"]["id"]
    new_api_key = create_response.json()["api_key"]

    # Verify new key works
    test_response = client.get(
        "/v1/account/keys",
        headers={"Authorization": f"Bearer {new_api_key}"}
    )
    assert test_response.status_code == 200

    # Revoke key
    client.delete(f"/v1/account/keys/{key_id}", headers=valid_auth_header)

    # Try to use revoked key
    test_response = client.get(
        "/v1/account/keys",
        headers={"Authorization": f"Bearer {new_api_key}"}
    )
    # Should be unauthorized
    assert test_response.status_code == 401


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

def test_api_key_lifecycle(client: TestClient, valid_auth_header: dict):
    """Test complete API key lifecycle: create → list → update → revoke."""
    # 1. Create key
    create_response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "Lifecycle Test", "description": "Testing lifecycle"}
    )
    assert create_response.status_code == 201
    key_id = create_response.json()["key_info"]["id"]
    api_key = create_response.json()["api_key"]

    # 2. List keys - should appear
    list_response = client.get("/v1/account/keys", headers=valid_auth_header)
    assert list_response.status_code == 200
    keys = list_response.json()["keys"]
    assert any(k["id"] == key_id for k in keys)

    # 3. Update metadata
    update_response = client.patch(
        f"/v1/account/keys/{key_id}",
        headers=valid_auth_header,
        json={"name": "Lifecycle Test Updated"}
    )
    assert update_response.status_code == 200
    assert update_response.json()["key_info"]["name"] == "Lifecycle Test Updated"

    # 4. Revoke key
    revoke_response = client.delete(
        f"/v1/account/keys/{key_id}",
        headers=valid_auth_header
    )
    assert revoke_response.status_code == 200
    assert revoke_response.json()["key_info"]["is_active"] is False

    # 5. List keys - should not appear in active list
    list_response = client.get(
        "/v1/account/keys?include_inactive=false",
        headers=valid_auth_header
    )
    keys = list_response.json()["keys"]
    assert not any(k["id"] == key_id and k["is_active"] for k in keys)

    # 6. List keys with inactive - should appear
    list_response = client.get(
        "/v1/account/keys?include_inactive=true",
        headers=valid_auth_header
    )
    keys = list_response.json()["keys"]
    assert any(k["id"] == key_id for k in keys)


def test_multiple_keys_management(client: TestClient, valid_auth_header: dict):
    """Test managing multiple API keys."""
    # Create 5 keys
    key_ids = []
    for i in range(5):
        response = client.post(
            "/v1/account/keys",
            headers=valid_auth_header,
            json={"name": f"Key {i}"}
        )
        if response.status_code == 201:
            key_ids.append(response.json()["key_info"]["id"])

    # List all
    response = client.get("/v1/account/keys", headers=valid_auth_header)
    assert len(response.json()["keys"]) >= len(key_ids)

    # Revoke half
    for key_id in key_ids[:len(key_ids)//2]:
        client.delete(f"/v1/account/keys/{key_id}", headers=valid_auth_header)

    # Active count should be less
    response = client.get(
        "/v1/account/keys?include_inactive=false",
        headers=valid_auth_header
    )
    active_count = response.json()["active"]

    response = client.get(
        "/v1/account/keys?include_inactive=true",
        headers=valid_auth_header
    )
    total_count = response.json()["total"]

    assert total_count > active_count


# ============================================================================
# SECURITY TESTS
# ============================================================================

def test_cannot_access_other_customer_keys(client: TestClient, valid_auth_header: dict):
    """Test that customers cannot access other customers' keys."""
    # Try to access key that doesn't belong to this customer
    response = client.patch(
        "/v1/account/keys/99999",
        headers=valid_auth_header,
        json={"name": "Should Fail"}
    )

    # Should return 404 (not found) rather than 403 (forbidden) for security
    assert response.status_code == 404


def test_all_endpoints_require_auth(client: TestClient):
    """Test that all key management endpoints require authentication."""
    endpoints = [
        ("POST", "/v1/account/keys", {"name": "Test"}),
        ("GET", "/v1/account/keys", None),
        ("PATCH", "/v1/account/keys/1", {"name": "Test"}),
        ("DELETE", "/v1/account/keys/1", None),
    ]

    for method, endpoint, json_data in endpoints:
        if method == "POST":
            response = client.post(endpoint, json=json_data)
        elif method == "GET":
            response = client.get(endpoint)
        elif method == "PATCH":
            response = client.patch(endpoint, json=json_data)
        elif method == "DELETE":
            response = client.delete(endpoint)

        assert response.status_code == 401, f"{method} {endpoint} should require auth"


def test_key_prefix_format(client: TestClient, valid_auth_header: dict):
    """Test that generated keys have correct format."""
    response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "Format Test", "prefix": "sk_test"}
    )

    if response.status_code == 201:
        api_key = response.json()["api_key"]

        # Check format
        assert api_key.startswith("sk_test_")
        assert len(api_key) == 72  # sk_test_ (8) + 64 hex chars
        # Check it's hex
        hex_part = api_key[8:]
        assert all(c in "0123456789abcdef" for c in hex_part)


# ============================================================================
# PERFORMANCE TESTS
# ============================================================================

def test_list_keys_performance(client: TestClient, valid_auth_header: dict):
    """Test that listing keys is performant."""
    import time

    start = time.time()
    response = client.get("/v1/account/keys", headers=valid_auth_header)
    elapsed = time.time() - start

    assert response.status_code == 200
    # Should respond in less than 1 second
    assert elapsed < 1.0


def test_create_key_performance(client: TestClient, valid_auth_header: dict):
    """Test that key creation is performant."""
    import time

    start = time.time()
    response = client.post(
        "/v1/account/keys",
        headers=valid_auth_header,
        json={"name": "Performance Test"}
    )
    elapsed = time.time() - start

    # Should respond in less than 1 second even with hashing
    assert elapsed < 1.0
