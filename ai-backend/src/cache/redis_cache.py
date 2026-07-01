"""
Redis Cache Manager
Version: 1.0.0
Created: 2025-11-07

Distributed caching layer using Redis for improved performance and reduced costs.
Enhanced with secure credentials from AWS Secrets Manager.

Features:
- Claude API response caching (distributed, replaces in-memory)
- Player history/context caching
- Pre-filter configuration caching
- Server configuration caching
- Automatic TTL management
- Connection pooling
- Health monitoring
"""

import os
import json
import logging
import hashlib
from typing import Any, Optional, Dict
from datetime import timedelta
import redis
from redis.connection import ConnectionPool
from redis.exceptions import RedisError, ConnectionError

# Import secrets manager (but make it optional for non-AWS deployments)
try:
    from ..config import get_secret
    SECRETS_AVAILABLE = True
except ImportError:
    SECRETS_AVAILABLE = False

logger = logging.getLogger(__name__)


class RedisCache:
    """Distributed Redis cache manager."""

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        password: Optional[str] = None,
        db: int = 0,
        max_connections: int = 50,
        socket_timeout: float = 5.0,
        socket_connect_timeout: float = 5.0,
    ):
        """
        Initialize Redis cache manager.

        Args:
            host: Redis host (defaults to REDIS_HOST env var or localhost)
            port: Redis port (defaults to REDIS_PORT env var or 6379)
            password: Redis password (defaults to AWS Secrets Manager or REDIS_PASSWORD env var)
            db: Redis database number
            max_connections: Maximum connections in pool
            socket_timeout: Socket timeout in seconds
            socket_connect_timeout: Connection timeout in seconds
        """
        self.host = host or os.getenv("REDIS_HOST", "localhost")
        self.port = port or int(os.getenv("REDIS_PORT", "6379"))

        # Get password from AWS Secrets Manager if available, else environment
        if password:
            self.password = password
        elif SECRETS_AVAILABLE:
            self.password = get_secret("REDIS_PASSWORD")
        else:
            self.password = os.getenv("REDIS_PASSWORD")

        self.db = db

        # Create connection pool
        self.pool = ConnectionPool(
            host=self.host,
            port=self.port,
            password=self.password,
            db=self.db,
            max_connections=max_connections,
            socket_timeout=socket_timeout,
            socket_connect_timeout=socket_connect_timeout,
            decode_responses=True,  # Automatically decode bytes to strings
        )

        # Create Redis client
        self.client = redis.Redis(connection_pool=self.pool)

        # Metrics
        self.cache_hits = 0
        self.cache_misses = 0
        self.cache_errors = 0

        # Verify connection
        try:
            self.client.ping()
            logger.info(f"✓ Redis cache connected: {self.host}:{self.port} (db={self.db})")
        except RedisError as e:
            logger.error(f"✗ Redis connection failed: {e}")
            logger.warning("Cache will operate in degraded mode (no caching)")

    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """
        Generate cache key from prefix and arguments.

        Args:
            prefix: Cache key prefix (e.g., "claude", "player", "config")
            *args: Positional arguments for key
            **kwargs: Keyword arguments for key

        Returns:
            str: Generated cache key
        """
        # Combine all arguments into a string
        key_parts = [str(arg) for arg in args]
        key_parts.extend([f"{k}={v}" for k, v in sorted(kwargs.items())])
        key_string = ":".join(key_parts)

        # Hash if too long
        if len(key_string) > 100:
            key_hash = hashlib.sha256(key_string.encode()).hexdigest()[:16]
            return f"wardian:{prefix}:{key_hash}"

        return f"wardian:{prefix}:{key_string}"

    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found/error
        """
        try:
            value = self.client.get(key)
            if value is not None:
                self.cache_hits += 1
                # Deserialize JSON
                return json.loads(value)
            else:
                self.cache_misses += 1
                return None
        except RedisError as e:
            self.cache_errors += 1
            logger.warning(f"Redis GET error for key {key}: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error for key {key}: {e}")
            return None

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        ttl_timedelta: Optional[timedelta] = None
    ) -> bool:
        """
        Set value in cache.

        Args:
            key: Cache key
            value: Value to cache (will be JSON serialized)
            ttl: Time to live in seconds
            ttl_timedelta: Time to live as timedelta

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Serialize to JSON
            serialized = json.dumps(value)

            # Determine TTL
            if ttl_timedelta:
                ttl = int(ttl_timedelta.total_seconds())

            # Set with TTL
            if ttl:
                self.client.setex(key, ttl, serialized)
            else:
                self.client.set(key, serialized)

            return True
        except RedisError as e:
            self.cache_errors += 1
            logger.warning(f"Redis SET error for key {key}: {e}")
            return False
        except (TypeError, ValueError) as e:
            logger.error(f"Serialization error for key {key}: {e}")
            return False

    def delete(self, key: str) -> bool:
        """
        Delete value from cache.

        Args:
            key: Cache key

        Returns:
            bool: True if deleted, False otherwise
        """
        try:
            deleted = self.client.delete(key)
            return deleted > 0
        except RedisError as e:
            self.cache_errors += 1
            logger.warning(f"Redis DELETE error for key {key}: {e}")
            return False

    def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching pattern.

        Args:
            pattern: Key pattern (e.g., "wardian:player:*")

        Returns:
            int: Number of keys deleted
        """
        try:
            keys = self.client.keys(pattern)
            if keys:
                deleted = self.client.delete(*keys)
                logger.info(f"Deleted {deleted} keys matching pattern: {pattern}")
                return deleted
            return 0
        except RedisError as e:
            self.cache_errors += 1
            logger.warning(f"Redis DELETE PATTERN error for {pattern}: {e}")
            return 0

    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        try:
            return self.client.exists(key) > 0
        except RedisError as e:
            logger.warning(f"Redis EXISTS error for key {key}: {e}")
            return False

    def ttl(self, key: str) -> Optional[int]:
        """Get remaining TTL for key in seconds."""
        try:
            ttl_seconds = self.client.ttl(key)
            return ttl_seconds if ttl_seconds >= 0 else None
        except RedisError as e:
            logger.warning(f"Redis TTL error for key {key}: {e}")
            return None

    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """
        Increment integer value.

        Args:
            key: Cache key
            amount: Amount to increment

        Returns:
            New value or None on error
        """
        try:
            return self.client.incr(key, amount)
        except RedisError as e:
            logger.warning(f"Redis INCR error for key {key}: {e}")
            return None

    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            dict: Cache statistics
        """
        total_requests = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total_requests * 100) if total_requests > 0 else 0

        try:
            # Get Redis server info
            info = self.client.info()
            memory_used = info.get("used_memory_human", "unknown")
            connected_clients = info.get("connected_clients", 0)
            total_keys = self.client.dbsize()

            return {
                "cache_hits": self.cache_hits,
                "cache_misses": self.cache_misses,
                "cache_errors": self.cache_errors,
                "hit_rate_percent": round(hit_rate, 2),
                "total_keys": total_keys,
                "memory_used": memory_used,
                "connected_clients": connected_clients,
                "status": "healthy",
            }
        except RedisError as e:
            logger.error(f"Failed to get Redis stats: {e}")
            return {
                "cache_hits": self.cache_hits,
                "cache_misses": self.cache_misses,
                "cache_errors": self.cache_errors,
                "hit_rate_percent": round(hit_rate, 2),
                "status": "unhealthy",
                "error": str(e),
            }

    def health_check(self) -> bool:
        """
        Check Redis health.

        Returns:
            bool: True if healthy, False otherwise
        """
        try:
            self.client.ping()
            return True
        except RedisError:
            return False

    def flush_all(self) -> bool:
        """
        Flush all keys in current database.

        WARNING: Use with caution! This deletes ALL cached data.

        Returns:
            bool: True if successful
        """
        try:
            self.client.flushdb()
            logger.warning("Redis cache flushed (all keys deleted)")
            return True
        except RedisError as e:
            logger.error(f"Failed to flush cache: {e}")
            return False


# ============================================================================
# SPECIALIZED CACHE HELPERS
# ============================================================================

class ClaudeResponseCache:
    """Cache manager for Claude API responses."""

    def __init__(self, redis_cache: RedisCache, default_ttl: int = 3600):
        """
        Initialize Claude response cache.

        Args:
            redis_cache: RedisCache instance
            default_ttl: Default TTL in seconds (1 hour)
        """
        self.cache = redis_cache
        self.default_ttl = default_ttl
        self.prefix = "claude"

    def get(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get Claude response from cache."""
        key = self.cache._generate_key(self.prefix, cache_key)
        return self.cache.get(key)

    def set(self, cache_key: str, response: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Set Claude response in cache."""
        key = self.cache._generate_key(self.prefix, cache_key)
        return self.cache.set(key, response, ttl=ttl or self.default_ttl)


class PlayerContextCache:
    """Cache manager for player context/history."""

    def __init__(self, redis_cache: RedisCache, default_ttl: int = 600):
        """
        Initialize player context cache.

        Args:
            redis_cache: RedisCache instance
            default_ttl: Default TTL in seconds (10 minutes)
        """
        self.cache = redis_cache
        self.default_ttl = default_ttl
        self.prefix = "player"

    def get(self, player_uuid: str) -> Optional[Dict[str, Any]]:
        """Get player context from cache."""
        key = self.cache._generate_key(self.prefix, player_uuid)
        return self.cache.get(key)

    def set(self, player_uuid: str, context: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Set player context in cache."""
        key = self.cache._generate_key(self.prefix, player_uuid)
        return self.cache.set(key, context, ttl=ttl or self.default_ttl)

    def invalidate(self, player_uuid: str) -> bool:
        """Invalidate player context cache."""
        key = self.cache._generate_key(self.prefix, player_uuid)
        return self.cache.delete(key)


class ConfigCache:
    """Cache manager for configurations (pre-filter, server configs)."""

    def __init__(self, redis_cache: RedisCache, default_ttl: int = 1800):
        """
        Initialize config cache.

        Args:
            redis_cache: RedisCache instance
            default_ttl: Default TTL in seconds (30 minutes)
        """
        self.cache = redis_cache
        self.default_ttl = default_ttl
        self.prefix = "config"

    def get(self, config_type: str, config_id: str) -> Optional[Dict[str, Any]]:
        """Get configuration from cache."""
        key = self.cache._generate_key(self.prefix, config_type, config_id)
        return self.cache.get(key)

    def set(
        self,
        config_type: str,
        config_id: str,
        config: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Set configuration in cache."""
        key = self.cache._generate_key(self.prefix, config_type, config_id)
        return self.cache.set(key, config, ttl=ttl or self.default_ttl)

    def invalidate(self, config_type: str, config_id: str) -> bool:
        """Invalidate configuration cache."""
        key = self.cache._generate_key(self.prefix, config_type, config_id)
        return self.cache.delete(key)

    def invalidate_all(self, config_type: str) -> int:
        """Invalidate all configs of a specific type."""
        pattern = self.cache._generate_key(self.prefix, config_type, "*")
        return self.cache.delete_pattern(pattern)


# ============================================================================
# GLOBAL CACHE INSTANCE
# ============================================================================

# Global cache instance (initialized on first import)
_redis_cache: Optional[RedisCache] = None


def get_redis_cache() -> Optional[RedisCache]:
    """
    Get global Redis cache instance.

    Returns:
        RedisCache instance or None if not initialized/unavailable
    """
    global _redis_cache

    if _redis_cache is None:
        try:
            _redis_cache = RedisCache()
        except Exception as e:
            logger.error(f"Failed to initialize Redis cache: {e}")
            _redis_cache = None

    return _redis_cache


def init_cache_helpers() -> tuple:
    """
    Initialize specialized cache helpers.

    Returns:
        tuple: (ClaudeResponseCache, PlayerContextCache, ConfigCache) or (None, None, None)
    """
    cache = get_redis_cache()

    if cache is None:
        logger.warning("Redis cache unavailable - cache helpers disabled")
        return None, None, None

    claude_cache = ClaudeResponseCache(cache, default_ttl=3600)
    player_cache = PlayerContextCache(cache, default_ttl=600)
    config_cache = ConfigCache(cache, default_ttl=1800)

    logger.info("Cache helpers initialized successfully")
    return claude_cache, player_cache, config_cache


logger.info("Redis cache module loaded")
