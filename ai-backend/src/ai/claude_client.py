"""
Claude API Client for AI Moderation
Handles all interactions with Anthropic's Claude API.

Features:
- Circuit breaker for API failure resilience
- Response caching for performance
- Fallback to pre-filter when Claude is unavailable
- Cost tracking and metrics
- Secure API key retrieval from AWS Secrets Manager
"""

import os
from anthropic import Anthropic
from typing import Dict, Any, Optional
import logging
import json
import hashlib
import time
from circuitbreaker import circuit, CircuitBreakerError

logger = logging.getLogger(__name__)

# Import secrets manager
from ..config import get_secret

# Import monitoring metrics
try:
    from ..monitoring import track_claude_call, circuit_breaker_trips_total, fallback_activations_total
    METRICS_AVAILABLE = True
except ImportError:
    METRICS_AVAILABLE = False
    logger.warning("Prometheus metrics not available")

# Import Redis cache
try:
    from ..cache import ClaudeResponseCache, get_redis_cache
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis cache not available - using in-memory fallback")


class ClaudeClient:
    """Client for Claude API moderation requests."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Claude client.

        Args:
            api_key: Anthropic API key (defaults to AWS Secrets Manager or ANTHROPIC_API_KEY env var)
        """
        self.api_key = api_key or get_secret("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment")

        # Initialize Claude client with timeout to prevent hanging requests
        self.client = Anthropic(api_key=self.api_key, timeout=30.0)  # 30 second timeout
        self.model = "claude-3-5-haiku-20241022"  # Claude Haiku 3.5 (10x faster, lower cost)
        self.max_tokens = 300
        self.temperature = 0.3  # Lower for consistent moderation

        # Initialize caching (Redis or in-memory fallback)
        if REDIS_AVAILABLE:
            redis_cache = get_redis_cache()
            if redis_cache and redis_cache.health_check():
                self.redis_cache = ClaudeResponseCache(redis_cache, default_ttl=3600)
                self.use_redis = True
                logger.info("✓ Using Redis distributed cache for Claude responses")
            else:
                self.redis_cache = None
                self.use_redis = False
                logger.warning("Redis unhealthy - falling back to in-memory cache")
        else:
            self.redis_cache = None
            self.use_redis = False

        # In-memory cache fallback (for when Redis unavailable)
        self.prompt_cache = {}
        self.cache_hits = 0
        self.cache_misses = 0
        self.cache_ttl = 300  # 5 minutes (for in-memory only)
        self.max_cache_size = 1000  # Limit in-memory cache size

        # Circuit breaker metrics
        self.circuit_breaker_trips = 0
        self.fallback_activations = 0
        self.total_api_calls = 0
        self.failed_api_calls = 0

    @circuit(failure_threshold=5, recovery_timeout=60, expected_exception=Exception)
    def _call_claude_api_with_circuit_breaker(self, prompt: str) -> Any:
        """
        Call Claude API with circuit breaker protection.

        Circuit breaker configuration:
        - Opens after 5 consecutive failures
        - Stays open for 60 seconds (recovery timeout)
        - Half-open state tries one request after timeout
        - Automatically closes on successful request

        Args:
            prompt: The moderation prompt

        Returns:
            Claude API response

        Raises:
            CircuitBreakerError: When circuit is open
            Exception: Any API errors when circuit is closed
        """
        self.total_api_calls += 1

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system="You are a Minecraft server chat moderator. Analyze messages and return JSON.",
                messages=[{"role": "user", "content": prompt}],
            )
            return response
        except Exception as e:
            self.failed_api_calls += 1
            logger.error(f"Claude API call failed: {e}")
            raise

    def _fallback_to_prefilter(self, message: str) -> Dict[str, Any]:
        """
        Fallback to pre-filter-only moderation when Claude API is unavailable.

        This provides graceful degradation - the system continues to function
        using local filtering even when the AI is down.

        Args:
            message: The chat message to moderate

        Returns:
            dict: Moderation decision based on pre-filter rules
        """
        self.fallback_activations += 1

        logger.warning(
            f"FALLBACK MODE: Using pre-filter only for message (Claude unavailable). "
            f"Fallback count: {self.fallback_activations}"
        )

        # Import prefilter here to avoid circular dependency
        from ..ai import prefilter

        # Run pre-filter checks
        result = prefilter.check_message(message, tolerance_level="strict")

        if result["is_violation"]:
            return {
                "action": result["action"],
                "category": result["category"],
                "severity": result.get("severity", 5),
                "confidence": 0.85,  # High confidence in pre-filter for clear violations
                "reasoning": f"Pre-filter detected: {result['reason']} (AI fallback mode)",
                "fallback_mode": True,
                "cost_usd": 0.0,
                "tokens_used": {"input": 0, "output": 0}
            }

        # If pre-filter passed, allow message but with lower confidence
        return {
            "action": "none",
            "category": "clean",
            "severity": 1,
            "confidence": 0.6,  # Lower confidence when AI unavailable
            "reasoning": "Pre-filter passed (AI fallback mode - limited analysis)",
            "fallback_mode": True,
            "cost_usd": 0.0,
            "tokens_used": {"input": 0, "output": 0}
        }

    def get_circuit_breaker_status(self) -> Dict[str, Any]:
        """
        Get current circuit breaker status and metrics.

        Returns:
            dict: Circuit breaker statistics
        """
        failure_rate = (self.failed_api_calls / self.total_api_calls * 100) if self.total_api_calls > 0 else 0

        return {
            "total_api_calls": self.total_api_calls,
            "failed_api_calls": self.failed_api_calls,
            "failure_rate_percent": round(failure_rate, 2),
            "circuit_breaker_trips": self.circuit_breaker_trips,
            "fallback_activations": self.fallback_activations,
            "cache_hit_rate_percent": round(self.get_cache_hit_rate(), 2)
        }

    def moderate_message(
        self,
        message: str,
        server_rules: str,
        player_context: Optional[Dict[str, Any]] = None,
        rag_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Moderate a chat message using Claude.

        Args:
            message: The chat message to moderate
            server_rules: Server-specific rules
            player_context: Player history/context
            rag_context: RAG context from knowledge base

        Returns:
            dict: Moderation decision with action, severity, confidence, reasoning
        """
        # Generate cache key
        cache_key = self._generate_cache_key(
            message, server_rules, player_context, rag_context
        )

        # Check cache
        cached_response = self._get_cached_response(cache_key)
        if cached_response:
            self.cache_hits += 1
            hit_rate = self.get_cache_hit_rate()
            logger.info(f"Cache hit! Rate: {hit_rate:.1f}%")
            return cached_response

        self.cache_misses += 1

        try:
            # Build prompt with context
            prompt = self._build_moderation_prompt(
                message, server_rules, player_context, rag_context
            )

            # Track API call duration
            start_time = time.time()

            # Call Claude API with circuit breaker protection
            response = self._call_claude_api_with_circuit_breaker(prompt)

            duration = time.time() - start_time

            # Parse response
            decision = self._parse_claude_response(response)

            # Log cost
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            cost = self._calculate_cost(input_tokens, output_tokens)

            decision["cost_usd"] = cost
            decision["tokens_used"] = {
                "input": input_tokens,
                "output": output_tokens,
            }

            # Track Prometheus metrics
            if METRICS_AVAILABLE:
                track_claude_call(
                    duration=duration,
                    success=True,
                    tokens={"input": input_tokens, "output": output_tokens}
                )

            # Cache the response
            self._cache_response(cache_key, decision)

            hit_rate = self.get_cache_hit_rate()
            logger.info(
                f"Claude moderation: action={decision['action']}, "
                f"cost=${cost:.6f}, cache_hit_rate={hit_rate:.1f}%"
            )

            return decision

        except CircuitBreakerError:
            # Circuit breaker is open - Claude API is down/unhealthy
            # Fall back to pre-filter only
            self.circuit_breaker_trips += 1

            # Track metrics
            if METRICS_AVAILABLE:
                circuit_breaker_trips_total.labels(service='claude_api').inc()
                fallback_activations_total.labels(service='claude_api').inc()

            logger.error(
                f"Circuit breaker OPEN - Claude API unavailable "
                f"(trips: {self.circuit_breaker_trips}). Falling back to pre-filter."
            )
            return self._fallback_to_prefilter(message)

        except Exception as e:
            # Other API errors (but circuit is still closed)
            logger.error(f"Claude API error: {e}")

            # Track failed API call
            if METRICS_AVAILABLE:
                track_claude_call(duration=0, success=False)
                fallback_activations_total.labels(service='claude_api').inc()

            # Also fall back to pre-filter for any API errors
            return self._fallback_to_prefilter(message)

    def _build_moderation_prompt(
        self,
        message: str,
        server_rules: str,
        player_context: Optional[Dict[str, Any]],
        rag_context: Optional[str] = None,
    ) -> str:
        """Build the moderation prompt for Claude."""

        context_info = ""
        if player_context:
            context_info = f"""

Player History:
- Total messages: {player_context.get('total_messages', 0)}
- Previous warnings: {player_context.get('warnings_count', 0)}
- Previous mutes: {player_context.get('mutes_count', 0)}
- Previous kicks: {player_context.get('kicks_count', 0)}
"""

        rag_info = ""
        if rag_context:
            rag_info = f"""

{rag_context}
"""

        prompt = f"""Moderate this Minecraft server chat message according to the server rules.

Server Rules:
{server_rules}
{context_info}
{rag_info}

Message to moderate: "{message}"

Analyze the message and respond with ONLY a JSON object (no other text) with this exact structure:
{{
  "action": "none" | "warn" | "mute" | "kick" | "ban",
  "category": "clean" | "spam" | "profanity" | "harassment" | "hate_speech" | "advertising" | "other",
  "severity": 1-10 (1=harmless, 10=severe),
  "confidence": 0.0-1.0 (how certain you are),
  "reasoning": "Brief explanation of your decision"
}}

Consider:
- "none" for acceptable messages
- "warn" for minor violations
- "mute" for spam or moderate violations
- "kick" for serious violations
- "ban" for severe hate speech or extreme violations

Be strict but fair. Consider the player's history when making decisions."""

        return prompt

    def _parse_claude_response(self, response) -> Dict[str, Any]:
        """Parse Claude's response into moderation decision."""

        content = response.content[0].text

        try:
            # Extract JSON from response
            # Claude might include markdown code blocks
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0].strip()
            else:
                json_str = content.strip()

            decision = json.loads(json_str)

            # Validate required fields
            required = ["action", "category", "severity", "confidence", "reasoning"]
            for field in required:
                if field not in decision:
                    raise ValueError(f"Missing required field: {field}")

            # Validate values
            valid_actions = ["none", "warn", "mute", "kick", "ban"]
            if decision["action"] not in valid_actions:
                raise ValueError(f"Invalid action: {decision['action']}")

            if not (1 <= decision["severity"] <= 10):
                raise ValueError(f"Invalid severity: {decision['severity']}")

            if not (0.0 <= decision["confidence"] <= 1.0):
                raise ValueError(f"Invalid confidence: {decision['confidence']}")

            return decision

        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"Failed to parse Claude response: {e}")
            logger.error(f"Response content: {content}")

            # Return safe default
            return {
                "action": "none",
                "category": "other",
                "severity": 1,
                "confidence": 0.0,
                "reasoning": f"Failed to parse AI response: {str(e)}",
            }

    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """
        Calculate cost of Claude API call.

        Pricing for claude-3-5-haiku-20241022 (as of Oct 2024):
        - Input: $1.00 / 1M tokens
        - Output: $5.00 / 1M tokens

        Note: With 90% pre-filtering, average cost per message is ~$0.00005
        Much faster than Sonnet (300-500ms vs 3-4s) with 3x lower cost.
        """
        input_cost = (input_tokens / 1_000_000) * 1.00
        output_cost = (output_tokens / 1_000_000) * 5.00
        return input_cost + output_cost

    def _generate_cache_key(
        self,
        message: str,
        server_rules: str,
        player_context: Optional[Dict[str, Any]],
        rag_context: Optional[str],
    ) -> str:
        """
        Generate MD5 cache key from inputs.

        Args:
            message: The chat message
            server_rules: Server rules
            player_context: Player context dict
            rag_context: RAG context string

        Returns:
            MD5 hash string for cache key
        """
        # Normalize message (lowercase, trim)
        normalized_message = message.lower().strip()

        # Create hash of all inputs
        cache_data = f"{normalized_message}|{server_rules}"

        if player_context:
            # Don't include exact history, just counts
            cache_data += f"|{player_context.get('warnings_count', 0)}"
            cache_data += f"|{player_context.get('mutes_count', 0)}"

        if rag_context:
            # Include RAG context (it's already deterministic)
            cache_data += f"|{rag_context}"

        return hashlib.md5(cache_data.encode()).hexdigest()

    def _get_cached_response(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached response if available and not expired.

        Tries Redis first (if available), falls back to in-memory cache.

        Args:
            cache_key: Cache key to lookup

        Returns:
            Cached response dict or None if not found/expired
        """
        # Try Redis first (distributed cache)
        if self.use_redis and self.redis_cache:
            try:
                cached_response = self.redis_cache.get(cache_key)
                if cached_response:
                    return cached_response
            except Exception as e:
                logger.warning(f"Redis cache GET error, falling back to in-memory: {e}")
                # Fall through to in-memory cache

        # Fallback to in-memory cache
        if cache_key in self.prompt_cache:
            cached_entry = self.prompt_cache[cache_key]
            age = time.time() - cached_entry["timestamp"]

            if age < self.cache_ttl:
                return cached_entry["response"]
            else:
                # Expired, remove from cache
                del self.prompt_cache[cache_key]

        return None

    def _cache_response(self, cache_key: str, response: Dict[str, Any]):
        """
        Cache a response with timestamp.

        Caches to Redis (if available) AND in-memory for redundancy.

        Args:
            cache_key: Cache key
            response: Response dict to cache
        """
        # Cache to Redis (distributed)
        if self.use_redis and self.redis_cache:
            try:
                self.redis_cache.set(cache_key, response)
            except Exception as e:
                logger.warning(f"Redis cache SET error: {e}")

        # Also cache in-memory for redundancy and local performance
        self.prompt_cache[cache_key] = {
            "response": response,
            "timestamp": time.time(),
        }

        # Limit in-memory cache size (LRU-like behavior)
        if len(self.prompt_cache) > self.max_cache_size:
            # Remove oldest entries (100 at a time)
            oldest_keys = sorted(
                self.prompt_cache.keys(),
                key=lambda k: self.prompt_cache[k]["timestamp"]
            )[:100]
            for key in oldest_keys:
                del self.prompt_cache[key]

    def get_cache_hit_rate(self) -> float:
        """
        Calculate cache hit rate percentage.

        Returns:
            Cache hit rate as percentage (0-100)
        """
        total = self.cache_hits + self.cache_misses
        if total == 0:
            return 0.0
        return (self.cache_hits / total) * 100

    def clear_cache(self):
        """Clear the prompt cache and reset statistics."""
        self.prompt_cache.clear()
        self.cache_hits = 0
        self.cache_misses = 0
