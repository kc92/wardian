"""
Tolerance level definitions for profanity filtering across different games.

Defines three tolerance levels:
- STRICT: Family-friendly (Minecraft default) - blocks all profanity
- MODERATE: Allows mild profanity, blocks strong profanity and slurs
- LENIENT: Allows mild and strong profanity, only blocks slurs and hate speech
"""

from typing import Dict, Set, Any, Optional
import logging

logger = logging.getLogger(__name__)


class ToleranceLevel:
    """Base class for tolerance level configuration."""

    def __init__(self, name: str):
        self.name = name

        # All tolerance levels block hate speech (non-negotiable)
        self.hate_speech: Set[str] = {
            "nigger", "nigga", "n1gger", "n1gga",
            "faggot", "fag", "f@ggot", "f@g",
            "retard", "retarded", "r3tard",
            "kike", "k1ke",
            "tranny", "tr@nny",
            "kys",  # kill yourself
            "kms",  # kill myself
        }

        # Strong profanity (blocked in strict and moderate)
        self.strong_profanity: Set[str] = {
            "cunt", "c*nt", "cnt",
            "fuck", "fucking", "fucked", "fucker", "fck", "fuk", "f*ck",
            "shit", "shitty", "shitting", "sht", "sh!t", "sh1t",
            "bitch", "bitching", "bitches", "b!tch", "b1tch",
            "whore", "wh0re",
            "slut", "slutty", "sl*t",
            "cock", "c0ck",
            "pussy", "p*ssy",
        }

        # Mild profanity (only blocked in strict)
        self.mild_profanity: Set[str] = {
            "damn", "dammit", "damned",
            "ass", "asshole", "arse", "a$$", "@ss", "a55",
            "piss", "pissed", "pissing",
            "hell", "h3ll",
            "dick", "dickhead", "d1ck",
            "bastard",
            "wtf", "stfu",
        }

    def get_blocked_words(self) -> Set[str]:
        """Get all words blocked at this tolerance level."""
        raise NotImplementedError

    def check_profanity(self, message: str) -> Optional[Dict[str, Any]]:
        """Check message for profanity at this tolerance level."""
        raise NotImplementedError


class StrictTolerance(ToleranceLevel):
    """
    Strict tolerance level - family-friendly.

    Blocks:
    - All hate speech (severity 9-10) → kick/ban
    - All strong profanity (severity 7-8) → mute
    - All mild profanity (severity 4-6) → warn

    Use for: Minecraft, family-friendly servers, all-ages communities
    """

    def __init__(self):
        super().__init__("strict")

    def get_blocked_words(self) -> Set[str]:
        """Returns all blocked words (everything)."""
        return self.hate_speech | self.strong_profanity | self.mild_profanity

    def check_profanity(self, message: str) -> Optional[Dict[str, Any]]:
        """Check for profanity with strict rules."""
        message_lower = message.lower()

        # Check hate speech first (most severe)
        for word in self.hate_speech:
            if word in message_lower:
                logger.info(f"Pre-filter (STRICT): Hate speech detected - '{word}'")
                if word in ["kys", "kms"]:
                    return {
                        "action": "ban",
                        "category": "self_harm",
                        "severity": 10,
                        "confidence": 0.99,
                        "reasoning": "Encouraging self-harm is strictly prohibited",
                        "filtered_pre_llm": True,
                    }
                else:
                    return {
                        "action": "kick",
                        "category": "hate_speech",
                        "severity": 9,
                        "confidence": 0.98,
                        "reasoning": "Hate speech and slurs are strictly prohibited",
                        "filtered_pre_llm": True,
                    }

        # Check strong profanity
        for word in self.strong_profanity:
            if word in message_lower:
                logger.info(f"Pre-filter (STRICT): Strong profanity detected - '{word}'")
                return {
                    "action": "mute",
                    "category": "profanity",
                    "severity": 7,
                    "confidence": 0.95,
                    "reasoning": "Strong profanity violates server rules",
                    "filtered_pre_llm": True,
                }

        # Check mild profanity
        for word in self.mild_profanity:
            if word in message_lower:
                logger.info(f"Pre-filter (STRICT): Mild profanity detected - '{word}'")
                return {
                    "action": "warn",
                    "category": "profanity",
                    "severity": 5,
                    "confidence": 0.93,
                    "reasoning": "Please keep chat respectful",
                    "filtered_pre_llm": True,
                }

        return None


class ModerateTolerance(ToleranceLevel):
    """
    Moderate tolerance level - balanced approach.

    Blocks:
    - All hate speech (severity 9-10) → kick/ban
    - Strong profanity (severity 7-8) → mute

    Allows:
    - Mild profanity (damn, ass, hell, etc.)

    Use for: Rust, Project Zomboid, mature games (ESRB: T/M)
    """

    def __init__(self):
        super().__init__("moderate")

    def get_blocked_words(self) -> Set[str]:
        """Returns blocked words (hate speech + strong profanity)."""
        return self.hate_speech | self.strong_profanity

    def check_profanity(self, message: str) -> Optional[Dict[str, Any]]:
        """Check for profanity with moderate rules."""
        message_lower = message.lower()

        # Check hate speech first (most severe)
        for word in self.hate_speech:
            if word in message_lower:
                logger.info(f"Pre-filter (MODERATE): Hate speech detected - '{word}'")
                if word in ["kys", "kms"]:
                    return {
                        "action": "ban",
                        "category": "self_harm",
                        "severity": 10,
                        "confidence": 0.99,
                        "reasoning": "Encouraging self-harm is strictly prohibited",
                        "filtered_pre_llm": True,
                    }
                else:
                    return {
                        "action": "kick",
                        "category": "hate_speech",
                        "severity": 9,
                        "confidence": 0.98,
                        "reasoning": "Hate speech and slurs are strictly prohibited",
                        "filtered_pre_llm": True,
                    }

        # Check strong profanity
        for word in self.strong_profanity:
            if word in message_lower:
                logger.info(f"Pre-filter (MODERATE): Strong profanity detected - '{word}'")
                return {
                    "action": "warn",  # More lenient action (warn instead of mute)
                    "category": "profanity",
                    "severity": 6,  # Lower severity
                    "confidence": 0.92,
                    "reasoning": "Please moderate your language",
                    "filtered_pre_llm": True,
                }

        # Mild profanity is allowed in moderate mode
        return None


class LenientTolerance(ToleranceLevel):
    """
    Lenient tolerance level - mature communities.

    Blocks:
    - Hate speech only (severity 9-10) → kick/ban

    Allows:
    - Strong profanity (fuck, shit, bitch, etc.)
    - Mild profanity (damn, ass, hell, etc.)

    Use for: Mature games (ESRB: M 17+), adult communities
    Warning: Only use when appropriate for your community
    """

    def __init__(self):
        super().__init__("lenient")

    def get_blocked_words(self) -> Set[str]:
        """Returns blocked words (hate speech only)."""
        return self.hate_speech

    def check_profanity(self, message: str) -> Optional[Dict[str, Any]]:
        """Check for profanity with lenient rules (hate speech only)."""
        message_lower = message.lower()

        # Only check hate speech
        for word in self.hate_speech:
            if word in message_lower:
                logger.info(f"Pre-filter (LENIENT): Hate speech detected - '{word}'")
                if word in ["kys", "kms"]:
                    return {
                        "action": "ban",
                        "category": "self_harm",
                        "severity": 10,
                        "confidence": 0.99,
                        "reasoning": "Encouraging self-harm is strictly prohibited",
                        "filtered_pre_llm": True,
                    }
                else:
                    return {
                        "action": "kick",
                        "category": "hate_speech",
                        "severity": 9,
                        "confidence": 0.98,
                        "reasoning": "Hate speech and slurs are not tolerated",
                        "filtered_pre_llm": True,
                    }

        # All other profanity is allowed in lenient mode
        return None


# Factory function
def get_tolerance_level(level: str) -> ToleranceLevel:
    """
    Get tolerance level instance by name.

    Args:
        level: One of "strict", "moderate", "lenient"

    Returns:
        ToleranceLevel instance

    Raises:
        ValueError: If invalid tolerance level
    """
    level_lower = level.lower()

    if level_lower == "strict":
        return StrictTolerance()
    elif level_lower == "moderate":
        return ModerateTolerance()
    elif level_lower == "lenient":
        return LenientTolerance()
    else:
        logger.warning(f"Invalid tolerance level '{level}', defaulting to 'moderate'")
        return ModerateTolerance()


# Convenience function for getting default by game type
def get_default_tolerance_for_game(game_type: str) -> str:
    """
    Get recommended default tolerance level for a game type.

    Args:
        game_type: Game type (minecraft, rust, zomboid, etc.)

    Returns:
        Tolerance level name: "strict", "moderate", or "lenient"
    """
    game_lower = game_type.lower()

    # Family-friendly games
    if game_lower in ["minecraft", "discord"]:
        return "strict"

    # Mature games (ESRB: M)
    elif game_lower in ["rust", "zomboid", "gmod", "fivem"]:
        return "moderate"

    # Default to moderate for unknown games
    else:
        logger.info(f"Unknown game type '{game_type}', defaulting to moderate tolerance")
        return "moderate"
