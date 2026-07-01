"""Pytest configuration and fixtures."""

import pytest
from fastapi.testclient import TestClient
from src.main import app
from dotenv import load_dotenv
import os

# Load environment variables from .env file
env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(env_path)


@pytest.fixture
def client() -> TestClient:
    """
    Create a test client for the FastAPI app.

    Returns:
        TestClient instance for making test requests
    """
    return TestClient(app)


@pytest.fixture
def valid_api_key() -> str:
    """
    Provide a valid test API key.

    This uses the actual API key from the database seed data (Customer 1 - Starter tier).
    Corresponds to: sk_test_starter_key_12345678901234567890

    Returns:
        A valid API key for testing
    """
    return "sk_test_starter_key_12345678901234567890"


@pytest.fixture
def valid_auth_header(valid_api_key: str) -> dict:
    """
    Provide valid authorization headers.

    Args:
        valid_api_key: Valid API key fixture

    Returns:
        Dictionary with Authorization header
    """
    return {"Authorization": f"Bearer {valid_api_key}"}


@pytest.fixture
def sample_moderation_request() -> dict:
    """
    Provide a sample moderation request payload.

    Returns:
        Dictionary with sample moderation request data
    """
    return {
        "message": "test message",
        "player": {
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "name": "testplayer",
            "time_on_server_minutes": 100,
        },
        "context": {
            "warnings_count": 0,
            "mutes_count": 0,
            "kicks_count": 0,
        },
        "timestamp": "2025-10-24T15:00:00Z",
    }
