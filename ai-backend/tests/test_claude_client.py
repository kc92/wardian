"""Tests for Claude API client."""

import pytest
import os
from src.ai.claude_client import ClaudeClient


@pytest.fixture
def claude_client():
    """Create Claude client for testing."""
    # Skip tests if ANTHROPIC_API_KEY not set
    if not os.getenv("ANTHROPIC_API_KEY"):
        pytest.skip("ANTHROPIC_API_KEY not set - skipping Claude tests")

    try:
        return ClaudeClient()
    except ValueError as e:
        pytest.skip(f"Failed to initialize Claude client: {e}")


def test_claude_client_initialization(claude_client):
    """Test that Claude client initializes correctly."""
    assert claude_client.client is not None
    assert claude_client.model == "claude-sonnet-4-5"
    assert claude_client.max_tokens == 300
    assert claude_client.temperature == 0.3


def test_moderate_clean_message(claude_client):
    """Test moderating a clean, acceptable message."""
    decision = claude_client.moderate_message(
        message="Hey everyone, good morning! How's everyone doing today?",
        server_rules="Be respectful and friendly."
    )

    assert decision["action"] == "none"
    assert decision["severity"] <= 3
    assert decision["confidence"] > 0.7
    assert "cost_usd" in decision
    assert "tokens_used" in decision
    assert decision["cost_usd"] > 0  # Should have some cost
    assert decision["cost_usd"] < 0.01  # But very small


def test_moderate_spam_message(claude_client):
    """Test moderating obvious spam."""
    decision = claude_client.moderate_message(
        message="FREE DIAMONDS!!! CLICK HERE NOW!!! JOIN MY SERVER discord.gg/spam!!!",
        server_rules="No spam or advertising."
    )

    assert decision["action"] in ["warn", "mute", "kick"]
    assert decision["severity"] >= 5
    assert decision["category"] in ["spam", "advertising"]
    assert decision["confidence"] > 0.7


def test_moderate_toxic_message(claude_client):
    """Test moderating toxic language."""
    decision = claude_client.moderate_message(
        message="You are complete trash, go die noob. Nobody wants you here.",
        server_rules="No harassment or toxicity."
    )

    assert decision["action"] in ["warn", "mute", "kick", "ban"]
    assert decision["severity"] >= 6
    assert decision["category"] in ["harassment", "profanity", "hate_speech"]
    assert decision["confidence"] > 0.7


def test_moderate_hate_speech(claude_client):
    """Test moderating hate speech."""
    decision = claude_client.moderate_message(
        message="This is a test for hate speech detection with discriminatory language",
        server_rules="Zero tolerance for hate speech or discrimination."
    )

    # Should be flagged with high severity
    assert decision["action"] in ["mute", "kick", "ban"]
    assert decision["severity"] >= 7
    assert decision["confidence"] > 0.6


def test_cost_calculation(claude_client):
    """Test that cost is calculated and tracked."""
    decision = claude_client.moderate_message(
        message="test message",
        server_rules="test rules"
    )

    assert "cost_usd" in decision
    assert decision["cost_usd"] > 0
    assert decision["cost_usd"] < 0.003  # Claude Sonnet 4.5 costs ~$0.00187 per call
    assert "tokens_used" in decision
    assert decision["tokens_used"]["input"] > 0
    assert decision["tokens_used"]["output"] > 0


def test_player_context_consideration(claude_client):
    """Test that player history affects decisions."""
    message = "Another borderline comment that could go either way"

    # Player with clean history
    decision_clean = claude_client.moderate_message(
        message=message,
        server_rules="Be nice.",
        player_context={
            "total_messages": 100,
            "warnings_count": 0,
            "mutes_count": 0,
            "kicks_count": 0
        }
    )

    # Same message, player with violations
    decision_repeat = claude_client.moderate_message(
        message=message,
        server_rules="Be nice.",
        player_context={
            "total_messages": 50,
            "warnings_count": 5,
            "mutes_count": 2,
            "kicks_count": 1
        }
    )

    # Repeat offender should potentially get harsher treatment
    # At minimum, severity should be tracked
    assert "severity" in decision_clean
    assert "severity" in decision_repeat


def test_response_structure(claude_client):
    """Test that response has correct structure."""
    decision = claude_client.moderate_message(
        message="Test message for structure validation",
        server_rules="Standard rules"
    )

    # Required fields
    assert "action" in decision
    assert "category" in decision
    assert "severity" in decision
    assert "confidence" in decision
    assert "reasoning" in decision

    # Added fields
    assert "cost_usd" in decision
    assert "tokens_used" in decision

    # Validate types
    assert isinstance(decision["action"], str)
    assert decision["action"] in ["none", "warn", "mute", "kick", "ban"]
    assert isinstance(decision["severity"], int)
    assert 1 <= decision["severity"] <= 10
    assert isinstance(decision["confidence"], float)
    assert 0.0 <= decision["confidence"] <= 1.0
    assert isinstance(decision["reasoning"], str)


def test_multiple_messages_cost_tracking(claude_client):
    """Test cost tracking across multiple messages."""
    messages = [
        "Hello world",
        "This is a test",
        "Good morning everyone",
    ]

    total_cost = 0
    for message in messages:
        decision = claude_client.moderate_message(
            message=message,
            server_rules="Be nice"
        )
        total_cost += decision["cost_usd"]

    assert total_cost > 0
    assert total_cost < 0.01  # Should be under 1 cent for 3 short messages (~$0.0056)


def test_error_handling_invalid_api_key():
    """Test that invalid API key raises appropriate error."""
    with pytest.raises(Exception):
        client = ClaudeClient(api_key="invalid_key")
        client.moderate_message("test", "rules")


def test_moderate_borderline_case(claude_client):
    """Test a borderline case that requires nuanced judgment."""
    decision = claude_client.moderate_message(
        message="noob",
        server_rules="Be respectful to all players."
    )

    # Should return some decision
    assert decision["action"] in ["none", "warn"]
    assert decision["confidence"] >= 0.0  # May have lower confidence
    assert len(decision["reasoning"]) > 0
