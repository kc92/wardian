"""
Database Tests for AI Game Moderator
Version: 1.0.0
Created: 2025-10-24

Tests for database connection, models, and CRUD operations.
"""

import pytest
from datetime import datetime
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.db.models import (
    Base, Customer, ApiKey, CustomerConfig, UsageTracking,
    ModerationLog, PlayerHistory, AdminUser, ManualReview,
    CustomerStatus, CustomerTier, AutomationLevel, AdminRole
)
from src.db.database import (
    check_database_connection,
    get_database_info,
    check_required_extensions
)
from src.db.crud import (
    create_customer, get_customer_by_id, get_customer_by_email,
    get_customer_by_api_key, create_api_key, verify_api_key,
    get_customer_config, update_customer_config,
    increment_usage, create_moderation_log, get_moderation_logs,
    update_player_history, get_player_history,
    create_admin_user, verify_admin_credentials,
    create_manual_review, get_pending_reviews, complete_manual_review
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture(scope="function")
def test_db():
    """
    Create a test database session.
    Uses in-memory SQLite for fast testing.
    """
    # Create in-memory SQLite database for testing
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()

    yield session

    session.close()
    Base.metadata.drop_all(engine)


@pytest.fixture
def sample_customer(test_db):
    """Create a sample customer for testing."""
    customer = create_customer(
        test_db,
        email="test@example.com",
        tier=CustomerTier.starter,
        tier_limit_messages=10000,
        status=CustomerStatus.trial
    )
    return customer


@pytest.fixture
def sample_api_key(test_db, sample_customer):
    """Create a sample API key for testing."""
    api_key_obj, plaintext_key = create_api_key(
        test_db,
        customer_id=sample_customer.id,
        name="Test API Key",
        prefix="sk_test"
    )
    # Store plaintext key on the object for testing
    api_key_obj.plaintext_key = plaintext_key
    return api_key_obj


# ============================================================================
# DATABASE CONNECTION TESTS
# ============================================================================

def test_database_connection():
    """Test database connection health check."""
    is_healthy = check_database_connection()
    assert isinstance(is_healthy, bool)


def test_database_info():
    """Test retrieving database information."""
    info = get_database_info()
    assert isinstance(info, dict)
    assert "healthy" in info


def test_required_extensions():
    """Test checking for required PostgreSQL extensions."""
    extensions = check_required_extensions()
    assert isinstance(extensions, dict)


# ============================================================================
# CUSTOMER CRUD TESTS
# ============================================================================

def test_create_customer(test_db):
    """Test creating a new customer."""
    customer = create_customer(
        test_db,
        email="newcustomer@example.com",
        tier=CustomerTier.growth,
        tier_limit_messages=50000,
        status=CustomerStatus.active
    )

    assert customer.id is not None
    assert customer.email == "newcustomer@example.com"
    assert customer.tier == CustomerTier.growth
    assert customer.tier_limit_messages == 50000
    assert customer.status == CustomerStatus.active
    assert customer.created_at is not None


def test_create_duplicate_customer(test_db, sample_customer):
    """Test that creating a customer with duplicate email fails."""
    with pytest.raises(ValueError, match="already exists"):
        create_customer(
            test_db,
            email=sample_customer.email,
            tier=CustomerTier.starter
        )


def test_get_customer_by_id(test_db, sample_customer):
    """Test retrieving customer by ID."""
    customer = get_customer_by_id(test_db, sample_customer.id)
    assert customer is not None
    assert customer.id == sample_customer.id
    assert customer.email == sample_customer.email


def test_get_customer_by_email(test_db, sample_customer):
    """Test retrieving customer by email."""
    customer = get_customer_by_email(test_db, sample_customer.email)
    assert customer is not None
    assert customer.id == sample_customer.id
    assert customer.email == sample_customer.email


def test_get_customer_by_nonexistent_email(test_db):
    """Test retrieving customer with nonexistent email returns None."""
    customer = get_customer_by_email(test_db, "nonexistent@example.com")
    assert customer is None


# ============================================================================
# API KEY CRUD TESTS
# ============================================================================

def test_create_api_key(test_db, sample_customer):
    """Test creating an API key."""
    api_key_obj, plaintext_key = create_api_key(
        test_db,
        customer_id=sample_customer.id,
        name="Test Key",
        description="A test API key"
    )

    assert api_key_obj.id is not None
    assert api_key_obj.customer_id == sample_customer.id
    assert api_key_obj.name == "Test Key"
    assert api_key_obj.is_active is True
    assert plaintext_key.startswith("sk_test_")
    assert len(plaintext_key) > 20


def test_verify_api_key(test_db, sample_api_key):
    """Test verifying an API key."""
    is_valid = verify_api_key(sample_api_key.plaintext_key, sample_api_key.key_hash)
    assert is_valid is True

    # Test with wrong key
    is_valid = verify_api_key("wrong_key", sample_api_key.key_hash)
    assert is_valid is False


def test_get_customer_by_api_key(test_db, sample_customer, sample_api_key):
    """Test retrieving customer by API key."""
    customer = get_customer_by_api_key(test_db, sample_api_key.plaintext_key)
    assert customer is not None
    assert customer.id == sample_customer.id


def test_get_customer_by_invalid_api_key(test_db):
    """Test that invalid API key returns None."""
    customer = get_customer_by_api_key(test_db, "invalid_key_12345")
    assert customer is None


# ============================================================================
# CUSTOMER CONFIG TESTS
# ============================================================================

def test_get_customer_config(test_db, sample_customer):
    """Test retrieving customer configuration."""
    # Note: In SQLite, the trigger won't work, so we need to create config manually
    config = CustomerConfig(
        customer_id=sample_customer.id,
        automation_level=AutomationLevel.auto_warn
    )
    test_db.add(config)
    test_db.commit()

    retrieved_config = get_customer_config(test_db, sample_customer.id)
    assert retrieved_config is not None
    assert retrieved_config.customer_id == sample_customer.id
    assert retrieved_config.automation_level == AutomationLevel.auto_warn


def test_update_customer_config(test_db, sample_customer):
    """Test updating customer configuration."""
    # Create config first
    config = CustomerConfig(
        customer_id=sample_customer.id,
        automation_level=AutomationLevel.auto_warn,
        confidence_threshold=Decimal("0.70")
    )
    test_db.add(config)
    test_db.commit()

    # Update config
    updated_config = update_customer_config(
        test_db,
        sample_customer.id,
        automation_level=AutomationLevel.full_auto,
        confidence_threshold=Decimal("0.80")
    )

    assert updated_config.automation_level == AutomationLevel.full_auto
    assert updated_config.confidence_threshold == Decimal("0.80")


# ============================================================================
# USAGE TRACKING TESTS
# ============================================================================

def test_increment_usage(test_db, sample_customer):
    """Test incrementing usage metrics."""
    usage = increment_usage(
        test_db,
        customer_id=sample_customer.id,
        messages_analyzed=1,
        filtered_pre_llm=False,
        llm_cost=Decimal("0.00002")
    )

    assert usage.customer_id == sample_customer.id
    assert usage.messages_analyzed == 1
    assert usage.llm_calls == 1
    assert usage.messages_filtered_pre_llm == 0
    assert usage.total_cost_usd == Decimal("0.00002")


def test_increment_usage_multiple_times(test_db, sample_customer):
    """Test incrementing usage multiple times accumulates correctly."""
    # First increment
    increment_usage(test_db, sample_customer.id, llm_cost=Decimal("0.00001"))

    # Second increment
    usage = increment_usage(test_db, sample_customer.id, llm_cost=Decimal("0.00002"))

    assert usage.messages_analyzed == 2
    assert usage.llm_calls == 2
    assert usage.total_cost_usd == Decimal("0.00003")


# ============================================================================
# MODERATION LOG TESTS
# ============================================================================

def test_create_moderation_log(test_db, sample_customer):
    """Test creating a moderation log entry."""
    log = create_moderation_log(
        test_db,
        customer_id=sample_customer.id,
        player_uuid="550e8400-e29b-41d4-a716-446655440000",
        player_name="TestPlayer",
        message="Hello world!",
        ai_category="clean",
        ai_severity=1,
        ai_confidence=Decimal("0.95"),
        recommended_action="none",
        final_action="none",
        filtered_pre_llm=False
    )

    assert log.id is not None
    assert log.customer_id == sample_customer.id
    assert log.player_uuid == "550e8400-e29b-41d4-a716-446655440000"
    assert log.message == "Hello world!"
    assert log.ai_category == "clean"


def test_get_moderation_logs(test_db, sample_customer):
    """Test retrieving moderation logs."""
    # Create multiple logs
    for i in range(5):
        create_moderation_log(
            test_db,
            customer_id=sample_customer.id,
            player_uuid=f"550e8400-e29b-41d4-a716-44665544000{i}",
            player_name=f"Player{i}",
            message=f"Message {i}"
        )

    logs = get_moderation_logs(test_db, sample_customer.id, limit=10)
    assert len(logs) == 5


def test_get_moderation_logs_by_player(test_db, sample_customer):
    """Test retrieving moderation logs filtered by player."""
    player_uuid = "550e8400-e29b-41d4-a716-446655440000"

    # Create logs for specific player
    create_moderation_log(
        test_db,
        customer_id=sample_customer.id,
        player_uuid=player_uuid,
        player_name="SpecificPlayer",
        message="Message 1"
    )

    # Create log for different player
    create_moderation_log(
        test_db,
        customer_id=sample_customer.id,
        player_uuid="different-uuid",
        player_name="OtherPlayer",
        message="Message 2"
    )

    logs = get_moderation_logs(
        test_db,
        sample_customer.id,
        player_uuid=player_uuid
    )
    assert len(logs) == 1
    assert logs[0].player_uuid == player_uuid


# ============================================================================
# PLAYER HISTORY TESTS
# ============================================================================

def test_update_player_history(test_db, sample_customer):
    """Test updating player history."""
    history = update_player_history(
        test_db,
        customer_id=sample_customer.id,
        player_uuid="550e8400-e29b-41d4-a716-446655440000",
        player_name="TestPlayer",
        action="warn"
    )

    assert history.customer_id == sample_customer.id
    assert history.player_uuid == "550e8400-e29b-41d4-a716-446655440000"
    assert history.total_messages == 1
    assert history.total_violations == 1
    assert history.warnings_count == 1


def test_update_player_history_multiple_times(test_db, sample_customer):
    """Test that player history accumulates correctly."""
    player_uuid = "550e8400-e29b-41d4-a716-446655440000"

    # First action
    update_player_history(test_db, sample_customer.id, player_uuid, "TestPlayer", "warn")

    # Second action
    history = update_player_history(test_db, sample_customer.id, player_uuid, "TestPlayer", "mute")

    assert history.total_messages == 2
    assert history.total_violations == 2
    assert history.warnings_count == 1
    assert history.mutes_count == 1


def test_get_player_history(test_db, sample_customer):
    """Test retrieving player history."""
    player_uuid = "550e8400-e29b-41d4-a716-446655440000"

    # Create history
    update_player_history(test_db, sample_customer.id, player_uuid, "TestPlayer")

    # Retrieve history
    history = get_player_history(test_db, sample_customer.id, player_uuid)
    assert history is not None
    assert history.player_uuid == player_uuid


# ============================================================================
# ADMIN USER TESTS
# ============================================================================

def test_create_admin_user(test_db, sample_customer):
    """Test creating an admin user."""
    admin = create_admin_user(
        test_db,
        customer_id=sample_customer.id,
        email="admin@example.com",
        password="password123",
        name="Test Admin",
        role=AdminRole.owner
    )

    assert admin.id is not None
    assert admin.email == "admin@example.com"
    assert admin.name == "Test Admin"
    assert admin.role == AdminRole.owner
    assert admin.password_hash is not None
    assert admin.password_hash != "password123"  # Should be hashed


def test_verify_admin_credentials(test_db, sample_customer):
    """Test verifying admin credentials."""
    # Create admin
    create_admin_user(
        test_db,
        customer_id=sample_customer.id,
        email="admin@example.com",
        password="password123",
        name="Test Admin"
    )

    # Verify correct credentials
    admin = verify_admin_credentials(test_db, "admin@example.com", "password123")
    assert admin is not None
    assert admin.email == "admin@example.com"

    # Verify incorrect password
    admin = verify_admin_credentials(test_db, "admin@example.com", "wrongpassword")
    assert admin is None


# ============================================================================
# MANUAL REVIEW TESTS
# ============================================================================

def test_create_manual_review(test_db, sample_customer):
    """Test creating a manual review."""
    # Create a moderation log first
    log = create_moderation_log(
        test_db,
        customer_id=sample_customer.id,
        player_uuid="550e8400-e29b-41d4-a716-446655440000",
        player_name="TestPlayer",
        message="Borderline message",
        manual_review_required=True
    )

    # Create manual review
    review = create_manual_review(
        test_db,
        customer_id=sample_customer.id,
        log_id=log.id,
        assigned_to="admin@example.com"
    )

    assert review.id is not None
    assert review.customer_id == sample_customer.id
    assert review.log_id == log.id
    assert review.assigned_to == "admin@example.com"


def test_get_pending_reviews(test_db, sample_customer):
    """Test retrieving pending manual reviews."""
    # Create logs and reviews
    for i in range(3):
        log = create_moderation_log(
            test_db,
            customer_id=sample_customer.id,
            player_uuid=f"550e8400-e29b-41d4-a716-44665544000{i}",
            player_name=f"Player{i}",
            message=f"Message {i}",
            manual_review_required=True
        )
        create_manual_review(test_db, sample_customer.id, log.id)

    pending = get_pending_reviews(test_db, sample_customer.id)
    assert len(pending) == 3


def test_complete_manual_review(test_db, sample_customer):
    """Test completing a manual review."""
    # Create log and review
    log = create_moderation_log(
        test_db,
        customer_id=sample_customer.id,
        player_uuid="550e8400-e29b-41d4-a716-446655440000",
        player_name="TestPlayer",
        message="Test message",
        manual_review_required=True
    )
    review = create_manual_review(test_db, sample_customer.id, log.id)

    # Complete review
    completed = complete_manual_review(
        test_db,
        review_id=review.id,
        reviewed_by="admin@example.com",
        comments="Approved after review",
        custom_action="warn"
    )

    assert completed is not None
    assert completed.review_comments == "Approved after review"
    assert completed.custom_action == "warn"
    assert completed.reviewed_at is not None


# ============================================================================
# FOREIGN KEY CONSTRAINT TESTS
# ============================================================================

def test_cascade_delete_customer(test_db, sample_customer):
    """Test that deleting a customer cascades to related records."""
    # Create related records
    create_api_key(test_db, sample_customer.id, "Test Key")

    config = CustomerConfig(customer_id=sample_customer.id)
    test_db.add(config)
    test_db.commit()

    # Delete customer
    test_db.delete(sample_customer)
    test_db.commit()

    # Verify cascade delete
    api_keys = test_db.query(ApiKey).filter(
        ApiKey.customer_id == sample_customer.id
    ).all()
    assert len(api_keys) == 0

    config = test_db.query(CustomerConfig).filter(
        CustomerConfig.customer_id == sample_customer.id
    ).first()
    assert config is None


# ============================================================================
# RELATIONSHIP TESTS
# ============================================================================

def test_customer_relationships(test_db, sample_customer):
    """Test that customer relationships are properly set up."""
    # Create related records
    api_key_obj, _ = create_api_key(test_db, sample_customer.id, "Test Key")

    config = CustomerConfig(customer_id=sample_customer.id)
    test_db.add(config)
    test_db.commit()

    # Refresh customer to load relationships
    test_db.refresh(sample_customer)

    # Test relationships
    assert len(sample_customer.api_keys) > 0
    assert sample_customer.config is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
