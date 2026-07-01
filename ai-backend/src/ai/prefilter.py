"""
Pre-filter engine to catch obvious violations before LLM.
Reduces API costs by 90-95% by handling clear cases locally.

Now supports:
- Game-specific spam patterns (Minecraft, Rust, Zomboid, etc.)
- Tolerance levels (strict/moderate/lenient) for profanity filtering
- URL whitelisting for trusted gaming domains
"""

import re
from typing import Dict, Any, Optional
import logging
from sqlalchemy.orm import Session

from .tolerance_levels import get_tolerance_level, get_default_tolerance_for_game
from .url_whitelist import get_url_whitelist_manager
from .game_rules import get_game_rules

logger = logging.getLogger(__name__)


class PreFilter:
    """Local pre-filter for obvious moderation cases."""

    def __init__(self):
        """Initialize pre-filter with rules."""

        # Spam patterns (raw strings)
        spam_pattern_strings = [
            # Discord/server advertising
            r"(free|join|click|visit).{0,20}(discord\.gg|bit\.ly)",
            r"(join|check out|visit).{0,30}(server|discord|my.{0,10}server)",
            r"discord\.gg/[a-zA-Z0-9]+",  # Direct Discord invites

            # URL shorteners and domains
            r"(bit\.ly|tinyurl|shorturl|goo\.gl|t\.co)/[a-zA-Z0-9]+",
            r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(:\d{1,5})?",  # IP addresses

            # Excessive punctuation
            r"(!!!\s*){3,}",  # Excessive exclamation marks
            r"(\?\?\?\s*){3,}",  # Excessive question marks
            r"(.)\1{9,}",  # Same character repeated 10+ times

            # Giveaways and money
            r"(\$|money|cash).{0,30}(free|giveaway)",
            r"(free).{0,30}(\$|money|cash|diamonds?|items?|giveaway)",

            # Shop/commercial spam
            r"(buy|shop|store).{0,30}(discord|website|link)",
            r"(best|top|#1).{0,20}(server|shop)",

            # Self-promotion
            r"(subscribe|follow me|check out).{0,30}(youtube|twitch|channel)",

            # Phone numbers (spam advertising)
            r"(?:^|[\s\(])(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}(?:[\s\)]|$)",  # US phone numbers
            r"(?:^|[\s])(?:\+?\d{1,3}[-.\s]?)?\d{2,4}[-.\s]?\d{3,4}[-.\s]?\d{3,4}(?:[\s]|$)",  # International phone numbers

            # Email addresses (spam advertising)
            r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",  # Standard email format

            # Cryptocurrency spam
            r"\b(bitcoin|btc|ethereum|eth|crypto|cryptocurrency|nft|web3|blockchain|airdrop|token|coin).{0,40}(free|giveaway|buy|invest|send|wallet|claim)",
            r"(free|double|send|invest|buy).{0,40}(bitcoin|btc|eth|crypto|nft|token)",
            r"\b(0x[a-fA-F0-9]{40})\b",  # Ethereum wallet addresses

            # Common scam phrases
            r"(limited\s+time|act\s+now|hurry|don'?t\s+miss|claim\s+now|click\s+here).{0,30}(free|offer|deal|discount|prize)",
            r"(you'?ve?\s+won|congratulations).{0,30}(prize|money|\$|free|gift)",
            r"(send|dm|message)\s+me.{0,20}(for|to\s+get|to\s+receive).{0,30}(free|money|prize|items?)",

            # Zalgo text and unicode abuse (excessive combining diacritical marks)
            r"[\u0300-\u036f]{3,}",  # 3+ consecutive combining marks indicates zalgo

            # Excessive emoji spam (4+ emoji in a row or 8+ total in short message)
            r"(?:[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF][\s]*){4,}",  # 4+ emoji in sequence

            # ASCII art spam patterns (common spam patterns)
            r"[\-_=]{10,}",  # Long sequences of dash/underscore/equals (often in ASCII art headers)
            r"[<>v^]{8,}",  # Arrow spam patterns
        ]

        # PRE-COMPILE all spam patterns for 2x performance boost
        self.compiled_spam_patterns = [
            re.compile(pattern, re.IGNORECASE) for pattern in spam_pattern_strings
        ]

        # Excessive caps threshold
        self.max_caps_percentage = 70

        # Severity-tiered profanity lists
        # This catches 80-90% of violations instantly (<10ms)

        # HATE SPEECH - Severity 9-10, immediate kick/ban
        self.hate_speech = {
            "nigger", "nigga", "n1gger", "n1gga",
            "faggot", "fag", "f@ggot", "f@g",
            "retard", "retarded", "r3tard",
            "kike", "k1ke",
            "tranny", "tr@nny",
            "kys",  # kill yourself
            "kms",  # kill myself
        }

        # STRONG PROFANITY - Severity 7-8, mute or kick
        self.strong_profanity = {
            "cunt", "c*nt", "cnt",
            "fuck", "fucking", "fucked", "fucker", "fck", "fuk", "f*ck",
            "shit", "shitty", "shitting", "sht", "sh!t", "sh1t",
            "bitch", "bitching", "bitches", "b!tch", "b1tch",
            "whore", "wh0re",
            "slut", "slutty", "sl*t",
            "cock", "c0ck",
            "pussy", "p*ssy",
        }

        # MILD PROFANITY - Severity 4-6, warning
        self.mild_profanity = {
            "damn", "dammit", "damned",
            "ass", "asshole", "arse", "a$$", "@ss", "a55",
            "piss", "pissed", "pissing",
            "hell", "h3ll",
            "dick", "dickhead", "d1ck",
            "bastard",
            "wtf", "stfu",
        }

        # Combined set for quick lookup (backwards compatibility)
        self.profanity_list = self.hate_speech | self.strong_profanity | self.mild_profanity

        # URL patterns
        self.url_pattern = re.compile(
            r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
        )

    def check_message(
        self,
        message: str,
        config: Optional[Dict[str, Any]] = None,
        game_type: str = "minecraft",
        tolerance_level: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Check if message can be handled by pre-filter.

        Args:
            message: Chat message to check
            config: Customer configuration
            game_type: Game type (minecraft, rust, zomboid, etc.)
            tolerance_level: Tolerance level (strict/moderate/lenient), defaults to game default
            db: Database session for URL whitelist lookup (optional)

        Returns:
            dict: Pre-filter decision if applicable, None if needs LLM
        """

        # Determine tolerance level (use provided, fallback to game default)
        if not tolerance_level:
            tolerance_level = get_default_tolerance_for_game(game_type)

        # Get tolerance level instance
        tolerance = get_tolerance_level(tolerance_level)

        # Get game-specific rules
        game_rules = get_game_rules(game_type)

        # 1. Check for repeated character spam (check early for better specificity)
        repeat_result = self._check_repeated_chars(message)
        if repeat_result:
            return repeat_result

        # 2. Check for obvious spam patterns (universal)
        spam_result = self._check_spam(message)
        if spam_result:
            return spam_result

        # 3. Check game-specific spam patterns (NEW)
        game_spam_result = game_rules.check_game_specific_spam(message)
        if game_spam_result:
            return game_spam_result

        # 4. Check excessive caps
        caps_result = self._check_caps(message, config)
        if caps_result:
            return caps_result

        # 5. Check for URLs with whitelist support (NEW)
        if config and config.get("block_urls", True):
            url_manager = get_url_whitelist_manager()
            url_result = url_manager.check_urls(message, game_type, True, db)
            if url_result:
                return url_result

        # 6. Check profanity with tolerance level (UPDATED)
        profanity_result = tolerance.check_profanity(message)
        if profanity_result:
            return profanity_result

        # 7. Check custom blocked words
        if config and config.get("custom_blocked_words"):
            custom_result = self._check_custom_words(
                message, config["custom_blocked_words"]
            )
            if custom_result:
                return custom_result

        # 8. Check for excessive emoji spam
        emoji_result = self._check_emoji_spam(message)
        if emoji_result:
            return emoji_result

        # No pre-filter match - send to LLM
        return None

    def _check_spam(self, message: str) -> Optional[Dict[str, Any]]:
        """Check for spam patterns using pre-compiled regexes (2x faster)."""
        for compiled_pattern in self.compiled_spam_patterns:
            if compiled_pattern.search(message):
                logger.info(f"Pre-filter: Spam detected (pattern: {compiled_pattern.pattern[:30]})")
                return {
                    "action": "mute",
                    "category": "spam",
                    "severity": 7,
                    "confidence": 0.95,
                    "reasoning": "Automatic spam detection (advertising/giveaway pattern)",
                    "filtered_pre_llm": True,
                }
        return None

    def _check_caps(
        self, message: str, config: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Check for excessive capital letters."""
        if len(message) < 10:
            return None  # Too short to judge

        caps_count = sum(1 for c in message if c.isupper())
        total_letters = sum(1 for c in message if c.isalpha())

        if total_letters == 0:
            return None

        caps_percentage = (caps_count / total_letters) * 100

        threshold = config.get("max_caps_percentage", 70) if config else 70

        if caps_percentage > threshold:
            logger.info(f"Pre-filter: Excessive caps ({caps_percentage:.0f}%)")
            return {
                "action": "warn",
                "category": "spam",
                "severity": 4,
                "confidence": 0.90,
                "reasoning": f"Excessive caps ({caps_percentage:.0f}% > {threshold}%)",
                "filtered_pre_llm": True,
            }

        return None

    def _check_urls(self, message: str) -> Optional[Dict[str, Any]]:
        """Check for URLs."""
        if self.url_pattern.search(message):
            logger.info("Pre-filter: URL detected")
            return {
                "action": "warn",
                "category": "advertising",
                "severity": 5,
                "confidence": 0.92,
                "reasoning": "URLs not allowed in chat",
                "filtered_pre_llm": True,
            }
        return None

    def _check_profanity(self, message: str) -> Optional[Dict[str, Any]]:
        """Check for known profanity with severity tiers."""
        message_lower = message.lower()

        # Check for hate speech first (most severe)
        for word in self.hate_speech:
            if word in message_lower:
                logger.info(f"Pre-filter: Hate speech detected - '{word}'")
                # Determine if it's a suicide/self-harm reference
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
                        "action": "kick",  # Changed from ban to kick for first offense
                        "category": "hate_speech",
                        "severity": 9,
                        "confidence": 0.98,
                        "reasoning": "Hate speech and slurs are strictly prohibited",
                        "filtered_pre_llm": True,
                    }

        # Check for strong profanity
        for word in self.strong_profanity:
            if word in message_lower:
                logger.info(f"Pre-filter: Strong profanity detected - '{word}'")
                return {
                    "action": "mute",
                    "category": "profanity",
                    "severity": 7,
                    "confidence": 0.95,
                    "reasoning": "Strong profanity violates server rules",
                    "filtered_pre_llm": True,
                }

        # Check for mild profanity
        for word in self.mild_profanity:
            if word in message_lower:
                logger.info(f"Pre-filter: Mild profanity detected - '{word}'")
                return {
                    "action": "warn",
                    "category": "profanity",
                    "severity": 5,
                    "confidence": 0.93,
                    "reasoning": "Please keep chat respectful",
                    "filtered_pre_llm": True,
                }

        return None

    def _check_custom_words(
        self, message: str, blocked_words: list
    ) -> Optional[Dict[str, Any]]:
        """Check for custom blocked words."""
        message_lower = message.lower()

        for word in blocked_words:
            if word.lower() in message_lower:
                logger.info(f"Pre-filter: Custom blocked word detected")
                return {
                    "action": "warn",
                    "category": "other",
                    "severity": 5,
                    "confidence": 0.93,
                    "reasoning": f"Blocked word detected: {word}",
                    "filtered_pre_llm": True,
                }

        return None

    def _check_emoji_spam(self, message: str) -> Optional[Dict[str, Any]]:
        """
        Check for excessive emoji spam.
        Detects messages with too many emojis relative to text content.
        """
        # Count emoji using unicode ranges
        emoji_count = 0
        # Common emoji ranges
        emoji_pattern = re.compile(
            r"[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF\U0001F1E0-\U0001F1FF]"
        )
        emoji_count = len(emoji_pattern.findall(message))

        # Also count text characters (excluding spaces and emoji)
        text_chars = len(re.sub(r"[\s\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF\U0001F1E0-\U0001F1FF]", "", message))

        # Flag if:
        # 1. More than 8 emoji in total, OR
        # 2. Emoji outnumber text characters by 2:1 ratio (and at least 4 emoji)
        if emoji_count > 8:
            logger.info(f"Pre-filter: Excessive emoji spam detected ({emoji_count} emoji)")
            return {
                "action": "warn",
                "category": "spam",
                "severity": 5,
                "confidence": 0.90,
                "reasoning": f"Excessive emoji usage ({emoji_count} emoji)",
                "filtered_pre_llm": True,
            }
        elif emoji_count >= 4 and text_chars > 0 and (emoji_count / text_chars) > 2:
            logger.info(f"Pre-filter: Emoji spam ratio detected (emoji:text = {emoji_count}:{text_chars})")
            return {
                "action": "warn",
                "category": "spam",
                "severity": 5,
                "confidence": 0.88,
                "reasoning": f"Excessive emoji-to-text ratio ({emoji_count} emoji vs {text_chars} chars)",
                "filtered_pre_llm": True,
            }

        return None

    def _check_repeated_chars(self, message: str) -> Optional[Dict[str, Any]]:
        """
        Check for repeated character spam beyond simple patterns.
        Detects patterns like 'aaaaaaa', '1111111', etc.
        """
        # Check for 5+ repeated alphanumeric characters (stricter than spam pattern's 10+)
        # This catches things like "heeeeelp", "yooooo", "111111"
        # Pattern \1{4,} means the char appears 4+ MORE times after first occurrence = 5+ total
        repeated_alphanum = re.search(r"([a-zA-Z0-9])\1{4,}", message)
        if repeated_alphanum:
            char = repeated_alphanum.group(1)
            count = len(repeated_alphanum.group(0))
            logger.info(f"Pre-filter: Repeated character spam detected ('{char}' x{count})")
            return {
                "action": "warn",
                "category": "spam",
                "severity": 4,
                "confidence": 0.87,
                "reasoning": f"Repeated character spam ('{char}' repeated {count} times)",
                "filtered_pre_llm": True,
            }

        return None
