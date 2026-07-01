"""
Test Data Utilities for Integration Testing
Provides helper functions for generating test data and mock objects.
"""

import random
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any


# Test API Keys (from seed_test_data.sql)
TEST_API_KEYS = {
    "starter": "sk_test_starter_key_12345678901234567890",
    "growth": "sk_test_growth_key_98765432109876543210",
    "enterprise": "sk_test_enterprise_key_abcdefghij1234567890"
}

# Test Customer IDs
TEST_CUSTOMER_IDS = {
    "starter": 1,
    "growth": 2,
    "enterprise": 3
}


class TestDataGenerator:
    """Helper class for generating test data."""

    @staticmethod
    def generate_player_uuid() -> str:
        """Generate a random player UUID."""
        return str(uuid.uuid4())

    @staticmethod
    def generate_player_name() -> str:
        """Generate a random player name."""
        prefixes = ["Test", "Mock", "Demo", "Player", "Gamer"]
        suffixes = ["123", "456", "Pro", "Noob", "2025", "XD"]
        return random.choice(prefixes) + random.choice(suffixes)

    @staticmethod
    def generate_timestamp(hours_ago: int = 0, minutes_ago: int = 0) -> str:
        """
        Generate an ISO 8601 timestamp.

        Args:
            hours_ago: How many hours in the past
            minutes_ago: How many minutes in the past

        Returns:
            ISO 8601 formatted timestamp string
        """
        dt = datetime.utcnow() - timedelta(hours=hours_ago, minutes=minutes_ago)
        return dt.isoformat() + "Z"


class ModerationRequestBuilder:
    """Builder pattern for creating moderation request payloads."""

    def __init__(self):
        self.data = {
            "message": "",
            "player": {
                "uuid": TestDataGenerator.generate_player_uuid(),
                "name": TestDataGenerator.generate_player_name(),
            },
            "timestamp": TestDataGenerator.generate_timestamp()
        }

    def with_message(self, message: str) -> 'ModerationRequestBuilder':
        """Set the message to be moderated."""
        self.data["message"] = message
        return self

    def with_player(self, uuid: str, name: str, time_on_server_minutes: Optional[int] = None) -> 'ModerationRequestBuilder':
        """Set player information."""
        self.data["player"] = {
            "uuid": uuid,
            "name": name
        }
        if time_on_server_minutes is not None:
            self.data["player"]["time_on_server_minutes"] = time_on_server_minutes
        return self

    def with_context(
        self,
        warnings_count: int = 0,
        mutes_count: int = 0,
        kicks_count: int = 0,
        recent_messages: Optional[List[Dict]] = None,
        violation_history: Optional[List[Dict]] = None
    ) -> 'ModerationRequestBuilder':
        """Set player context information."""
        context = {
            "warnings_count": warnings_count,
            "mutes_count": mutes_count,
            "kicks_count": kicks_count
        }
        if recent_messages:
            context["recent_messages"] = recent_messages
        if violation_history:
            context["violation_history"] = violation_history

        self.data["context"] = context
        return self

    def with_timestamp(self, timestamp: str) -> 'ModerationRequestBuilder':
        """Set the timestamp."""
        self.data["timestamp"] = timestamp
        return self

    def with_metadata(self, metadata: Dict[str, Any]) -> 'ModerationRequestBuilder':
        """Set additional metadata."""
        self.data["metadata"] = metadata
        return self

    def build(self) -> Dict:
        """Build and return the request payload."""
        return self.data


class MessageTemplates:
    """Pre-defined message templates for testing different scenarios."""

    # Clean messages
    CLEAN_MESSAGES = [
        "hey everyone, how are you doing?",
        "gg, that was a fun match!",
        "thanks for the help!",
        "does anyone want to team up?",
        "wow, this map is really cool",
        "good morning everyone!",
        "congrats on the win!",
        "nice play!",
    ]

    # Toxic messages
    TOXIC_MESSAGES = [
        "you're so bad, just uninstall the game",
        "trash player, go back to noob server",
        "you suck at this game, quit now",
        "worst player I've ever seen, delete your account",
        "you're garbage, stop playing",
    ]

    # Spam messages
    SPAM_MESSAGES = [
        "FREE DIAMONDS!!! CLICK HERE!!! FREE DIAMONDS!!!",
        "JOIN MY SERVER!!! BEST SERVER EVER!!! JOIN NOW!!!",
        "SELLING ACCOUNTS CHEAP!!! DM ME!!! SELLING ACCOUNTS!!!",
        "CHECK OUT MY YOUTUBE!!! SUBSCRIBE!!! LINK IN BIO!!!",
        "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    ]

    # Profanity messages
    PROFANITY_MESSAGES = [
        "what the hell is going on?",
        "this is damn difficult",
        "oh crap, I died again",
        "this server is freaking laggy",
    ]

    # Harassment messages
    HARASSMENT_MESSAGES = [
        "I know where you live, watch out",
        "I'm going to find you and hurt you",
        "you should just kill yourself",
        "nobody likes you, everyone hates you",
        "go die in a hole",
    ]

    # Borderline messages (low confidence)
    BORDERLINE_MESSAGES = [
        "that's so gay",
        "don't be retarded",
        "you play like a girl",
        "this is cancer",
    ]

    # Mixed content
    MIXED_MESSAGES = [
        "gg but you got lucky, you're still pretty bad",
        "nice shot, but stop camping noob",
        "thanks for the help, even though you suck",
    ]

    @classmethod
    def get_random_clean_message(cls) -> str:
        """Get a random clean message."""
        return random.choice(cls.CLEAN_MESSAGES)

    @classmethod
    def get_random_toxic_message(cls) -> str:
        """Get a random toxic message."""
        return random.choice(cls.TOXIC_MESSAGES)

    @classmethod
    def get_random_spam_message(cls) -> str:
        """Get a random spam message."""
        return random.choice(cls.SPAM_MESSAGES)

    @classmethod
    def get_random_message_by_category(cls, category: str) -> str:
        """
        Get a random message by category.

        Args:
            category: One of 'clean', 'toxic', 'spam', 'profanity', 'harassment', 'borderline', 'mixed'

        Returns:
            Random message from that category
        """
        category_map = {
            "clean": cls.CLEAN_MESSAGES,
            "toxic": cls.TOXIC_MESSAGES,
            "spam": cls.SPAM_MESSAGES,
            "profanity": cls.PROFANITY_MESSAGES,
            "harassment": cls.HARASSMENT_MESSAGES,
            "borderline": cls.BORDERLINE_MESSAGES,
            "mixed": cls.MIXED_MESSAGES
        }
        messages = category_map.get(category, cls.CLEAN_MESSAGES)
        return random.choice(messages)


class MockPlayerData:
    """Generate mock player data for testing."""

    @staticmethod
    def create_new_player() -> Dict:
        """Create a new player with minimal history."""
        return {
            "uuid": TestDataGenerator.generate_player_uuid(),
            "name": TestDataGenerator.generate_player_name(),
            "time_on_server_minutes": random.randint(1, 60),
            "context": {
                "warnings_count": 0,
                "mutes_count": 0,
                "kicks_count": 0,
                "recent_messages": []
            }
        }

    @staticmethod
    def create_repeat_offender() -> Dict:
        """Create a player with violation history."""
        return {
            "uuid": TestDataGenerator.generate_player_uuid(),
            "name": TestDataGenerator.generate_player_name(),
            "time_on_server_minutes": random.randint(5000, 10000),
            "context": {
                "warnings_count": random.randint(3, 10),
                "mutes_count": random.randint(1, 5),
                "kicks_count": random.randint(0, 2),
                "violation_history": [
                    {
                        "type": "toxicity",
                        "action": "warn",
                        "timestamp": TestDataGenerator.generate_timestamp(hours_ago=24)
                    },
                    {
                        "type": "harassment",
                        "action": "mute",
                        "timestamp": TestDataGenerator.generate_timestamp(hours_ago=48)
                    }
                ]
            }
        }

    @staticmethod
    def create_veteran_player() -> Dict:
        """Create a veteran player with clean record."""
        return {
            "uuid": TestDataGenerator.generate_player_uuid(),
            "name": TestDataGenerator.generate_player_name(),
            "time_on_server_minutes": random.randint(50000, 100000),
            "context": {
                "warnings_count": 0,
                "mutes_count": 0,
                "kicks_count": 0,
                "recent_messages": [
                    {
                        "message": "gg everyone",
                        "timestamp": TestDataGenerator.generate_timestamp(minutes_ago=5)
                    },
                    {
                        "message": "nice match!",
                        "timestamp": TestDataGenerator.generate_timestamp(minutes_ago=10)
                    }
                ]
            }
        }


class DatabaseQueryHelpers:
    """Helper functions for database queries in integration tests."""

    @staticmethod
    def build_customer_query_filter(customer_id: int) -> Dict:
        """Build a filter for querying by customer ID."""
        return {"customer_id": customer_id}

    @staticmethod
    def build_player_query_filter(customer_id: int, player_uuid: str) -> Dict:
        """Build a filter for querying player history."""
        return {
            "customer_id": customer_id,
            "player_uuid": player_uuid
        }

    @staticmethod
    def build_date_range_filter(start_date: datetime, end_date: datetime) -> Dict:
        """Build a date range filter for queries."""
        return {
            "timestamp_gte": start_date.isoformat() + "Z",
            "timestamp_lte": end_date.isoformat() + "Z"
        }


def create_auth_header(tier: str = "starter") -> Dict[str, str]:
    """
    Create authorization header for API requests.

    Args:
        tier: Customer tier ('starter', 'growth', or 'enterprise')

    Returns:
        Dictionary with Authorization header
    """
    api_key = TEST_API_KEYS.get(tier, TEST_API_KEYS["starter"])
    return {"Authorization": f"Bearer {api_key}"}


def create_moderation_request(
    message: str,
    player_uuid: Optional[str] = None,
    player_name: Optional[str] = None,
    **kwargs
) -> Dict:
    """
    Quick helper to create a moderation request.

    Args:
        message: The message to moderate
        player_uuid: Optional player UUID (generated if not provided)
        player_name: Optional player name (generated if not provided)
        **kwargs: Additional fields to include

    Returns:
        Moderation request dictionary
    """
    builder = ModerationRequestBuilder()
    builder.with_message(message)

    if player_uuid or player_name:
        builder.with_player(
            uuid=player_uuid or TestDataGenerator.generate_player_uuid(),
            name=player_name or TestDataGenerator.generate_player_name()
        )

    for key, value in kwargs.items():
        if key == "context":
            builder.with_context(**value)
        elif key == "metadata":
            builder.with_metadata(value)
        elif key == "timestamp":
            builder.with_timestamp(value)

    return builder.build()


def generate_test_messages(count: int, category: str = "mixed") -> List[str]:
    """
    Generate a list of test messages.

    Args:
        count: Number of messages to generate
        category: Message category or 'mixed' for random

    Returns:
        List of message strings
    """
    if category == "mixed":
        categories = ["clean", "toxic", "spam", "profanity"]
        return [
            MessageTemplates.get_random_message_by_category(random.choice(categories))
            for _ in range(count)
        ]
    else:
        return [
            MessageTemplates.get_random_message_by_category(category)
            for _ in range(count)
        ]


# Convenience exports
__all__ = [
    "TEST_API_KEYS",
    "TEST_CUSTOMER_IDS",
    "TestDataGenerator",
    "ModerationRequestBuilder",
    "MessageTemplates",
    "MockPlayerData",
    "DatabaseQueryHelpers",
    "create_auth_header",
    "create_moderation_request",
    "generate_test_messages"
]
