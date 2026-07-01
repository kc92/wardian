"""
URL whitelist management for game-specific domain filtering.

Provides URL detection with whitelist support - allows trusted domains
while blocking spam/advertising URLs.
"""

import re
from typing import Dict, List, Optional, Any, Set
import logging
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class UrlWhitelistManager:
    """Manages URL whitelisting for different game types."""

    def __init__(self):
        """Initialize URL whitelist manager."""
        self.url_pattern = re.compile(
            r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
        )

        # In-memory cache of whitelisted domains
        # Format: {game_type: set(domains)}
        self._whitelist_cache: Dict[str, Set[str]] = {}
        self._cache_loaded = False

    def load_whitelist_from_db(self, db: Session, game_type: str) -> Set[str]:
        """
        Load whitelist domains from database for a specific game type.

        Args:
            db: Database session
            game_type: Game type to load whitelist for

        Returns:
            Set of whitelisted domains
        """
        try:
            from ..db.models import UrlWhitelist

            # Get global whitelists (apply to all games)
            global_whitelists = db.query(UrlWhitelist).filter(
                UrlWhitelist.is_global == True,
                UrlWhitelist.is_active == True
            ).all()

            # Get game-specific whitelists
            game_whitelists = db.query(UrlWhitelist).filter(
                UrlWhitelist.game_type == game_type.lower(),
                UrlWhitelist.is_active == True
            ).all()

            # Combine into set of domains
            domains = set()
            for entry in global_whitelists + game_whitelists:
                domains.add(entry.domain.lower())

            logger.info(f"Loaded {len(domains)} whitelisted domains for {game_type}")
            return domains

        except Exception as e:
            logger.error(f"Failed to load URL whitelist from database: {e}")
            return set()

    def get_whitelist(self, db: Session, game_type: str) -> Set[str]:
        """
        Get whitelist for a game type (cached).

        Args:
            db: Database session
            game_type: Game type

        Returns:
            Set of whitelisted domains
        """
        game_lower = game_type.lower()

        # Check cache
        if game_lower in self._whitelist_cache:
            return self._whitelist_cache[game_lower]

        # Load from database
        whitelist = self.load_whitelist_from_db(db, game_lower)
        self._whitelist_cache[game_lower] = whitelist

        return whitelist

    def clear_cache(self):
        """Clear the whitelist cache (call when whitelist is updated)."""
        self._whitelist_cache.clear()
        self._cache_loaded = False
        logger.info("URL whitelist cache cleared")

    def extract_domain(self, url: str) -> Optional[str]:
        """
        Extract domain from URL.

        Args:
            url: Full URL

        Returns:
            Domain name (lowercase) or None
        """
        try:
            # Remove protocol
            domain = re.sub(r'^https?://', '', url)

            # Remove path, query, fragment
            domain = domain.split('/')[0]
            domain = domain.split('?')[0]
            domain = domain.split('#')[0]

            # Remove port
            domain = domain.split(':')[0]

            # Remove www. prefix for consistency
            domain = re.sub(r'^www\.', '', domain)

            return domain.lower()

        except Exception as e:
            logger.warning(f"Failed to extract domain from URL '{url}': {e}")
            return None

    def is_whitelisted(
        self,
        url: str,
        game_type: str,
        db: Optional[Session] = None
    ) -> bool:
        """
        Check if a URL is whitelisted for a specific game type.

        Args:
            url: URL to check
            game_type: Game type
            db: Database session (optional, uses fallback if not provided)

        Returns:
            True if whitelisted, False otherwise
        """
        domain = self.extract_domain(url)
        if not domain:
            return False

        # If no database session, use fallback whitelist
        if not db:
            return self._check_fallback_whitelist(domain, game_type)

        # Get whitelist from database
        whitelist = self.get_whitelist(db, game_type)

        # Check exact match
        if domain in whitelist:
            return True

        # Check subdomain match (e.g., i.imgur.com matches imgur.com)
        parts = domain.split('.')
        if len(parts) > 2:
            parent_domain = '.'.join(parts[-2:])
            if parent_domain in whitelist:
                return True

        return False

    def _check_fallback_whitelist(self, domain: str, game_type: str) -> bool:
        """
        Fallback whitelist check when database is unavailable.

        Uses hardcoded common safe domains.
        """
        # Global safe domains
        global_safe = {
            'youtube.com', 'youtu.be', 'imgur.com', 'gyazo.com',
            'steamcommunity.com', 'reddit.com', 'twitch.tv'
        }

        # Game-specific safe domains
        game_safe = {
            'minecraft': {'curseforge.com', 'modrinth.com', 'minecraft.net', 'spigotmc.org', 'papermc.io'},
            'rust': {'rustmaps.com', 'playrust.com', 'umod.org', 'codefling.com'},
            'zomboid': {'projectzomboid.com', 'pzwiki.net', 'theindiestone.com'},
            'gmod': {'facepunch.com', 'gmodstore.com'},
            'fivem': {'fivem.net', 'cfx.re'},
        }

        # Check global
        if domain in global_safe:
            return True

        # Check game-specific
        game_domains = game_safe.get(game_type.lower(), set())
        return domain in game_domains

    def check_urls(
        self,
        message: str,
        game_type: str,
        block_urls: bool = True,
        db: Optional[Session] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Check message for URLs with whitelist support.

        Args:
            message: Message to check
            game_type: Game type for whitelist
            block_urls: Whether URL blocking is enabled
            db: Database session (optional)

        Returns:
            Pre-filter decision dict if URL violation found, None otherwise
        """
        if not block_urls:
            return None

        # Find all URLs in message
        urls = self.url_pattern.findall(message)

        if not urls:
            return None

        # Check each URL against whitelist
        for url in urls:
            if not self.is_whitelisted(url, game_type, db):
                logger.info(f"Pre-filter: Non-whitelisted URL detected - {url}")
                return {
                    "action": "warn",
                    "category": "advertising",
                    "severity": 5,
                    "confidence": 0.92,
                    "reasoning": "Non-whitelisted URLs not allowed in chat",
                    "filtered_pre_llm": True,
                }

        # All URLs are whitelisted
        logger.debug(f"Pre-filter: All URLs whitelisted in message")
        return None


# Global singleton instance
_url_whitelist_manager: Optional[UrlWhitelistManager] = None


def get_url_whitelist_manager() -> UrlWhitelistManager:
    """Get global URL whitelist manager instance (singleton)."""
    global _url_whitelist_manager
    if _url_whitelist_manager is None:
        _url_whitelist_manager = UrlWhitelistManager()
    return _url_whitelist_manager


def check_urls_with_whitelist(
    message: str,
    game_type: str,
    block_urls: bool = True,
    db: Optional[Session] = None
) -> Optional[Dict[str, Any]]:
    """
    Convenience function to check URLs with whitelist.

    Args:
        message: Message to check
        game_type: Game type for whitelist
        block_urls: Whether URL blocking is enabled
        db: Database session (optional)

    Returns:
        Pre-filter decision dict if URL violation found, None otherwise
    """
    manager = get_url_whitelist_manager()
    return manager.check_urls(message, game_type, block_urls, db)
