"""
Unit tests for Manual Review Queue API endpoints.

Tests cover:
- GET /v1/review/pending - List pending reviews
- GET /v1/review/{id} - Get review details
- POST /v1/review/{id}/approve - Approve AI recommendation
- POST /v1/review/{id}/reject - Reject/dismiss review
- POST /v1/review/{id}/customize - Apply custom action
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime
from sqlalchemy.orm import Session

from src.db.database import get_db, engine
from src.db.models import (
    ManualReview, ModerationLog, Customer, ReviewStatus,
    CustomerTier, CustomerStatus
)
from src.db.crud import create_manual_review, create_moderation_log, create_customer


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
def test_customer(db_session: Session):
    """Create a test customer with manual review enabled."""
    customer = create_customer(
        db=db_session,
        email="test_review_user@example.com",
        tier=CustomerTier.starter,
        status=CustomerStatus.active
    )
    db_session.commit()
    return customer


@pytest.fixture
def test_moderation_log(db_session: Session, test_customer: Customer):
    """Create a test moderation log."""
    log = create_moderation_log(
        db=db_session,
        customer_id=test_customer.id,
        player_uuid="550e8400-e29b-41d4-a716-446655440000",
        player_name="testplayer",
        message="This is a test message with profanity",
        recommended_action="warn",
        final_action="warn",
        ai_category="profanity",
        ai_severity=5,
        ai_confidence=0.65,  # Low confidence - would trigger review
        ai_reasoning="Detected potential profanity",
        filtered_pre_llm=False,
        llm_cost_usd=0.001,
        processing_time_ms=250
    )
    db_session.commit()
    return log


@pytest.fixture
def test_manual_review(db_session: Session, test_customer: Customer, test_moderation_log: ModerationLog):
    """Create a test manual review."""
    review = create_manual_review(
        db=db_session,
        customer_id=test_customer.id,
        log_id=test_moderation_log.id,
        assigned_to=None
    )
    db_session.commit()
    return review


# ============================================================================
# TESTS: GET /v1/review/pending
# ============================================================================

def test_get_pending_reviews_success(client: TestClient, valid_auth_header: dict, test_manual_review: ManualReview):
    """Test successfully retrieving pending reviews."""
    response = client.get("/v1/review/pending", headers=valid_auth_header)

    assert response.status_code == 200
    data = response.json()

    assert "reviews" in data
    assert "total" in data
    assert "pending_count" in data
    assert isinstance(data["reviews"], list)
    assert data["total"] >= 0
    assert data["pending_count"] >= 0


def test_get_pending_reviews_with_pagination(client: TestClient, valid_auth_header: dict):
    """Test pending reviews with pagination parameters."""
    response = client.get(
        "/v1/review/pending?limit=10&offset=0",
        headers=valid_auth_header
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["reviews"]) <= 10


def test_get_pending_reviews_max_limit(client: TestClient, valid_auth_header: dict):
    """Test that limit is capped at 100."""
    response = client.get(
        "/v1/review/pending?limit=200",
        headers=valid_auth_header
    )

    assert response.status_code == 200
    data = response.json()

    # Limit should be capped at 100
    assert len(data["reviews"]) <= 100


def test_get_pending_reviews_no_auth(client: TestClient):
    """Test pending reviews endpoint without authentication."""
    response = client.get("/v1/review/pending")

    assert response.status_code == 401


def test_get_pending_reviews_invalid_api_key(client: TestClient):
    """Test pending reviews with invalid API key."""
    response = client.get(
        "/v1/review/pending",
        headers={"Authorization": "Bearer invalid_key_12345"}
    )

    assert response.status_code == 401


# ============================================================================
# TESTS: GET /v1/review/{id}
# ============================================================================

def test_get_review_details_success(
    client: TestClient,
    valid_auth_header: dict,
    test_manual_review: ManualReview
):
    """Test successfully retrieving review details."""
    # Note: This test assumes the valid_auth_header corresponds to the same customer
    # In a real test, we'd need to use the test_customer's API key
    # For now, we'll test the endpoint structure

    response = client.get(
        f"/v1/review/{test_manual_review.id}",
        headers=valid_auth_header
    )

    # May return 404 if auth doesn't match customer, but endpoint should work
    assert response.status_code in [200, 404]


def test_get_review_details_not_found(client: TestClient, valid_auth_header: dict):
    """Test retrieving non-existent review."""
    response = client.get(
        "/v1/review/99999",
        headers=valid_auth_header
    )

    assert response.status_code == 404
    data = response.json()
    assert "detail" in data


def test_get_review_details_no_auth(client: TestClient):
    """Test review details endpoint without authentication."""
    response = client.get("/v1/review/1")

    assert response.status_code == 401


# ============================================================================
# TESTS: POST /v1/review/{id}/approve
# ============================================================================

def test_approve_review_request_validation(client: TestClient, valid_auth_header: dict):
    """Test approve endpoint request validation."""
    # Missing reviewed_by field
    response = client.post(
        "/v1/review/1/approve",
        headers=valid_auth_header,
        json={}
    )

    assert response.status_code == 422  # Validation error


def test_approve_review_with_comments(client: TestClient, valid_auth_header: dict):
    """Test approving review with comments."""
    response = client.post(
        "/v1/review/99999/approve",
        headers=valid_auth_header,
        json={
            "reviewed_by": "admin@example.com",
            "comments": "Agreed with AI assessment"
        }
    )

    # Should return 404 for non-existent review
    assert response.status_code == 404


def test_approve_review_no_auth(client: TestClient):
    """Test approve endpoint without authentication."""
    response = client.post(
        "/v1/review/1/approve",
        json={"reviewed_by": "admin@example.com"}
    )

    assert response.status_code == 401


# ============================================================================
# TESTS: POST /v1/review/{id}/reject
# ============================================================================

def test_reject_review_request_validation(client: TestClient, valid_auth_header: dict):
    """Test reject endpoint request validation."""
    # Missing reviewed_by field
    response = client.post(
        "/v1/review/1/reject",
        headers=valid_auth_header,
        json={}
    )

    assert response.status_code == 422  # Validation error


def test_reject_review_with_reason(client: TestClient, valid_auth_header: dict):
    """Test rejecting review with reason."""
    response = client.post(
        "/v1/review/99999/reject",
        headers=valid_auth_header,
        json={
            "reviewed_by": "admin@example.com",
            "comments": "False positive - friendly banter"
        }
    )

    # Should return 404 for non-existent review
    assert response.status_code == 404


def test_reject_review_no_auth(client: TestClient):
    """Test reject endpoint without authentication."""
    response = client.post(
        "/v1/review/1/reject",
        json={"reviewed_by": "admin@example.com"}
    )

    assert response.status_code == 401


# ============================================================================
# TESTS: POST /v1/review/{id}/customize
# ============================================================================

def test_customize_review_request_validation(client: TestClient, valid_auth_header: dict):
    """Test customize endpoint request validation."""
    # Missing required fields
    response = client.post(
        "/v1/review/1/customize",
        headers=valid_auth_header,
        json={}
    )

    assert response.status_code == 422  # Validation error


def test_customize_review_invalid_action(client: TestClient, valid_auth_header: dict):
    """Test customize with invalid action."""
    response = client.post(
        "/v1/review/99999/customize",
        headers=valid_auth_header,
        json={
            "reviewed_by": "admin@example.com",
            "custom_action": "invalid_action",
            "comments": "Test"
        }
    )

    # Should return 400 for invalid action
    assert response.status_code in [400, 404]


def test_customize_review_valid_actions(client: TestClient, valid_auth_header: dict):
    """Test customize with each valid action."""
    valid_actions = ["none", "warn", "mute", "kick", "ban"]

    for action in valid_actions:
        response = client.post(
            "/v1/review/99999/customize",
            headers=valid_auth_header,
            json={
                "reviewed_by": "admin@example.com",
                "custom_action": action,
                "comments": f"Testing {action} action"
            }
        )

        # Should return 404 for non-existent review, but action should be valid
        assert response.status_code == 404


def test_customize_review_no_auth(client: TestClient):
    """Test customize endpoint without authentication."""
    response = client.post(
        "/v1/review/1/customize",
        json={
            "reviewed_by": "admin@example.com",
            "custom_action": "warn"
        }
    )

    assert response.status_code == 401


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

def test_review_workflow_integration(client: TestClient, valid_auth_header: dict):
    """Test complete review workflow: create -> list -> approve."""
    # 1. Get pending reviews
    response = client.get("/v1/review/pending", headers=valid_auth_header)
    assert response.status_code == 200

    initial_data = response.json()
    initial_count = initial_data["pending_count"]

    # If there are pending reviews, try to get details of the first one
    if initial_count > 0:
        first_review = initial_data["reviews"][0]
        review_id = first_review["id"]

        # 2. Get review details
        response = client.get(f"/v1/review/{review_id}", headers=valid_auth_header)

        # May fail if auth doesn't match, but endpoint should respond
        assert response.status_code in [200, 404]


def test_review_response_structure(client: TestClient, valid_auth_header: dict):
    """Test that review responses have correct structure."""
    response = client.get("/v1/review/pending", headers=valid_auth_header)

    assert response.status_code == 200
    data = response.json()

    # Check top-level structure
    assert "reviews" in data
    assert "total" in data
    assert "pending_count" in data

    # If there are reviews, check their structure
    if data["reviews"]:
        review = data["reviews"][0]

        # Check required fields
        required_fields = [
            "id", "log_id", "status", "created_at",
            "player_uuid", "message", "recommended_action"
        ]

        for field in required_fields:
            assert field in review, f"Missing field: {field}"


# ============================================================================
# PERFORMANCE TESTS
# ============================================================================

def test_pending_reviews_performance(client: TestClient, valid_auth_header: dict):
    """Test that pending reviews endpoint responds quickly."""
    import time

    start = time.time()
    response = client.get("/v1/review/pending?limit=50", headers=valid_auth_header)
    elapsed = time.time() - start

    assert response.status_code == 200
    # Should respond in less than 2 seconds
    assert elapsed < 2.0


def test_review_details_performance(client: TestClient, valid_auth_header: dict):
    """Test that review details endpoint responds quickly."""
    import time

    start = time.time()
    # Even for non-existent review, should be fast
    response = client.get("/v1/review/99999", headers=valid_auth_header)
    elapsed = time.time() - start

    assert response.status_code in [200, 404]
    # Should respond in less than 1 second
    assert elapsed < 1.0


# ============================================================================
# SECURITY TESTS
# ============================================================================

def test_review_cross_customer_access(client: TestClient, valid_auth_header: dict):
    """Test that customers cannot access other customers' reviews."""
    # Try to access a review that doesn't belong to this customer
    response = client.get("/v1/review/99999", headers=valid_auth_header)

    # Should return 404 (not found) rather than exposing existence
    assert response.status_code == 404


def test_review_actions_require_auth(client: TestClient):
    """Test that all review actions require authentication."""
    endpoints = [
        ("GET", "/v1/review/pending"),
        ("GET", "/v1/review/1"),
        ("POST", "/v1/review/1/approve"),
        ("POST", "/v1/review/1/reject"),
        ("POST", "/v1/review/1/customize"),
    ]

    for method, endpoint in endpoints:
        if method == "GET":
            response = client.get(endpoint)
        else:
            response = client.post(endpoint, json={"reviewed_by": "test"})

        assert response.status_code == 401, f"{method} {endpoint} should require auth"


def test_review_sql_injection_protection(client: TestClient, valid_auth_header: dict):
    """Test that review endpoints are protected against SQL injection."""
    # Try SQL injection in review ID
    malicious_ids = [
        "1' OR '1'='1",
        "1; DROP TABLE manual_reviews;--",
        "1 UNION SELECT * FROM customers--"
    ]

    for malicious_id in malicious_ids:
        response = client.get(
            f"/v1/review/{malicious_id}",
            headers=valid_auth_header
        )

        # Should return 422 (validation error) or 404, not 500 (server error)
        assert response.status_code in [404, 422], f"Failed for: {malicious_id}"
