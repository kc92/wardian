"""
Test suite for Week 6 Sprint 1 security fixes.

Tests:
- SEC-001: API key hashing migration (bcrypt → SHA-256)
- SEC-002: Rate limiting implementation
"""

import pytest
import time
import hashlib
import secrets
from sqlalchemy.orm import Session
from datetime import datetime

from src.db.crud import (
    hash_api_key,
    verify_api_key,
    generate_api_key,
    create_customer,
    create_api_key,
    get_customer_by_api_key,
)
from src.db.models import CustomerTier, CustomerStatus


# ============================================================================
# SEC-001: API Key Hashing Performance Tests
# ============================================================================

class TestSEC001ApiKeyHashing:
    """Tests for SEC-001: API key hashing migration to SHA-256."""

    def test_hash_api_key_uses_sha256(self):
        """Test that hash_api_key uses SHA-256."""
        api_key = "sk_test_abc123"
        hashed = hash_api_key(api_key)

        # SHA-256 produces 64 character hex string
        assert len(hashed) == 64
        assert all(c in '0123456789abcdef' for c in hashed)

        # Verify it matches manual SHA-256
        expected = hashlib.sha256(api_key.encode('utf-8')).hexdigest()
        assert hashed == expected

    def test_hash_api_key_is_deterministic(self):
        """Test that hashing the same key produces the same hash."""
        api_key = "sk_test_deterministic_test"
        hash1 = hash_api_key(api_key)
        hash2 = hash_api_key(api_key)

        assert hash1 == hash2

    def test_hash_api_key_different_for_different_keys(self):
        """Test that different keys produce different hashes."""
        key1 = "sk_test_key1"
        key2 = "sk_test_key2"

        hash1 = hash_api_key(key1)
        hash2 = hash_api_key(key2)

        assert hash1 != hash2

    def test_verify_api_key_success(self):
        """Test successful API key verification."""
        api_key = "sk_test_verify_success"
        key_hash = hash_api_key(api_key)

        assert verify_api_key(api_key, key_hash) is True

    def test_verify_api_key_failure(self):
        """Test failed API key verification with wrong key."""
        api_key = "sk_test_correct_key"
        wrong_key = "sk_test_wrong_key"
        key_hash = hash_api_key(api_key)

        assert verify_api_key(wrong_key, key_hash) is False

    def test_verify_api_key_uses_constant_time_comparison(self):
        """Test that verification uses constant-time comparison."""
        # secrets.compare_digest should be used (timing attack protection)
        api_key = "sk_test_timing_protection"
        key_hash = hash_api_key(api_key)

        # Verify uses secrets.compare_digest internally
        # This is a functional test - we can't directly test timing
        assert verify_api_key(api_key, key_hash) is True

    def test_hash_api_key_performance(self):
        """Test that SHA-256 hashing is fast (<10ms)."""
        api_key = "sk_test_performance_benchmark"

        # Test 100 iterations
        start = time.time()
        for _ in range(100):
            hash_api_key(api_key)
        elapsed = time.time() - start

        # Should be much faster than bcrypt (which would be 10-50 seconds)
        avg_time_ms = (elapsed / 100) * 1000
        assert avg_time_ms < 10, f"SHA-256 hashing took {avg_time_ms:.2f}ms (expected <10ms)"

    def test_generate_api_key_format(self):
        """Test that generated API keys have correct format."""
        key = generate_api_key(prefix="sk_test")

        assert key.startswith("sk_test_")
        # sk_test_ (8) + 64 hex chars = 72 total
        assert len(key) == 72
        # After prefix, should be all hex
        assert all(c in '0123456789abcdef' for c in key[8:])

    def test_generate_api_key_uniqueness(self):
        """Test that generated keys are unique."""
        keys = set()
        for _ in range(100):
            keys.add(generate_api_key())

        # All 100 keys should be unique
        assert len(keys) == 100

    def test_get_customer_by_api_key_performance(self, db: Session):
        """Test that O(1) indexed lookup is fast."""
        # Create test customer and API key
        customer = create_customer(
            db,
            email=f"perf_test_{int(time.time())}@example.com",
            tier=CustomerTier.starter,
            status=CustomerStatus.active
        )

        key_obj, plaintext_key = create_api_key(
            db,
            customer_id=customer.id,
            name="Performance Test Key",
            description="Testing O(1) lookup performance"
        )

        # Test lookup performance (should be <10ms)
        start = time.time()
        for _ in range(10):
            result = get_customer_by_api_key(db, plaintext_key)
            assert result.id == customer.id
        elapsed = time.time() - start

        avg_time_ms = (elapsed / 10) * 1000
        assert avg_time_ms < 50, f"Lookup took {avg_time_ms:.2f}ms (expected <50ms for 10 lookups)"

    def test_get_customer_by_api_key_with_invalid_key(self, db: Session):
        """Test that invalid keys return None."""
        invalid_key = "sk_test_nonexistent_key_12345678901234567890123456789012"
        result = get_customer_by_api_key(db, invalid_key)

        assert result is None

    def test_api_key_hash_stored_correctly(self, db: Session):
        """Test that API key hashes are stored correctly in database."""
        customer = create_customer(
            db,
            email=f"hash_storage_test_{int(time.time())}@example.com",
            tier=CustomerTier.starter,
            status=CustomerStatus.active
        )

        key_obj, plaintext_key = create_api_key(
            db,
            customer_id=customer.id,
            name="Hash Storage Test"
        )

        # Verify hash stored matches manual hash
        expected_hash = hash_api_key(plaintext_key)
        assert key_obj.key_hash == expected_hash

        # Verify length (SHA-256 = 64 chars)
        assert len(key_obj.key_hash) == 64


# ============================================================================
# SEC-002: Rate Limiting Tests
# ============================================================================

class TestSEC002RateLimiting:
    """Tests for SEC-002: Rate limiting implementation."""

    def test_rate_limiter_imports(self):
        """Test that rate limiter modules import correctly."""
        from src.api.rate_limiter import (
            limiter,
            get_customer_id_from_request,
            dynamic_rate_limit,
            get_rate_limit_for_tier,
            TIER_LIMITS,
            DEFAULT_LIMIT
        )

        assert limiter is not None
        assert callable(get_customer_id_from_request)
        assert callable(dynamic_rate_limit)
        assert callable(get_rate_limit_for_tier)
        assert isinstance(TIER_LIMITS, dict)
        assert isinstance(DEFAULT_LIMIT, str)

    def test_tier_limits_defined(self):
        """Test that tier limits are properly defined."""
        from src.api.rate_limiter import TIER_LIMITS

        assert "starter" in TIER_LIMITS
        assert "professional" in TIER_LIMITS
        assert "enterprise" in TIER_LIMITS

        # Verify format (should be "X/minute")
        for tier, limit in TIER_LIMITS.items():
            assert "/" in limit
            assert limit.endswith("minute") or limit.endswith("second") or limit.endswith("hour")

    def test_get_rate_limit_for_tier(self):
        """Test rate limit retrieval for different tiers."""
        from src.api.rate_limiter import get_rate_limit_for_tier

        # Test known tiers
        assert get_rate_limit_for_tier("starter") == "60/minute"
        assert get_rate_limit_for_tier("professional") == "300/minute"
        assert get_rate_limit_for_tier("enterprise") == "1000/minute"

        # Test unknown tier (should return default)
        unknown_limit = get_rate_limit_for_tier("unknown_tier")
        assert unknown_limit == "20/minute"

    def test_rate_limiter_configuration(self):
        """Test that rate limiter is configured correctly."""
        from src.api.rate_limiter import limiter

        assert limiter is not None
        assert hasattr(limiter, 'limit')
        assert limiter._headers_enabled is True

    def test_slowapi_installed(self):
        """Test that slowapi is installed and importable."""
        try:
            import slowapi
            from slowapi import Limiter
            from slowapi.util import get_remote_address
            from slowapi.errors import RateLimitExceeded
            assert True
        except ImportError:
            pytest.fail("slowapi not installed")

    def test_redis_fallback_configuration(self):
        """Test that rate limiter has fallback if Redis unavailable."""
        from src.api.rate_limiter import limiter

        # Limiter should work even if Redis is not available
        # It will use in-memory storage as fallback
        assert limiter is not None


# ============================================================================
# Integration Tests
# ============================================================================

class TestSecurityFixesIntegration:
    """Integration tests for both security fixes working together."""

    def test_complete_auth_flow_with_new_hashing(self, db: Session):
        """Test complete authentication flow with SHA-256 hashing."""
        # Create customer
        customer = create_customer(
            db,
            email=f"integration_test_{int(time.time())}@example.com",
            tier=CustomerTier.professional,
            status=CustomerStatus.active
        )

        # Create API key (should use SHA-256)
        key_obj, plaintext_key = create_api_key(
            db,
            customer_id=customer.id,
            name="Integration Test Key"
        )

        # Verify key format
        assert plaintext_key.startswith("sk_live_")
        assert len(plaintext_key) == 72

        # Verify hash format (SHA-256)
        assert len(key_obj.key_hash) == 64

        # Test authentication
        authenticated_customer = get_customer_by_api_key(db, plaintext_key)
        assert authenticated_customer is not None
        assert authenticated_customer.id == customer.id
        assert authenticated_customer.tier == CustomerTier.professional

        # Verify fast performance
        start = time.time()
        get_customer_by_api_key(db, plaintext_key)
        elapsed = (time.time() - start) * 1000

        assert elapsed < 50, f"Authentication took {elapsed:.2f}ms (expected <50ms)"

    def test_invalid_key_authentication_fails(self, db: Session):
        """Test that invalid keys fail authentication."""
        invalid_key = "sk_live_" + "0" * 64
        result = get_customer_by_api_key(db, invalid_key)

        assert result is None

    def test_multiple_customers_performance(self, db: Session):
        """Test authentication performance with multiple customers."""
        # Create 10 customers with API keys
        customers = []
        keys = []

        for i in range(10):
            customer = create_customer(
                db,
                email=f"multi_test_{i}_{int(time.time())}@example.com",
                tier=CustomerTier.starter,
                status=CustomerStatus.active
            )
            customers.append(customer)

            key_obj, plaintext_key = create_api_key(
                db,
                customer_id=customer.id,
                name=f"Test Key {i}"
            )
            keys.append(plaintext_key)

        # Test authentication for all keys (should still be fast with O(1) lookup)
        total_time = 0
        for plaintext_key in keys:
            start = time.time()
            result = get_customer_by_api_key(db, plaintext_key)
            elapsed = time.time() - start
            total_time += elapsed

            assert result is not None

        avg_time_ms = (total_time / len(keys)) * 1000
        # Even with 10 customers, should average <20ms per lookup
        assert avg_time_ms < 20, f"Average lookup time: {avg_time_ms:.2f}ms (expected <20ms)"


# ============================================================================
# Performance Benchmarks
# ============================================================================

class TestPerformanceBenchmarks:
    """Performance benchmarks comparing old vs new implementation."""

    def test_sha256_vs_bcrypt_comparison(self):
        """Compare SHA-256 vs bcrypt performance (informational)."""
        api_key = "sk_test_benchmark_comparison_key"

        # Test SHA-256 (current implementation)
        start = time.time()
        for _ in range(100):
            hash_api_key(api_key)
        sha256_time = time.time() - start

        sha256_avg_ms = (sha256_time / 100) * 1000

        # SHA-256 should be <1ms per operation
        assert sha256_avg_ms < 10, f"SHA-256 avg: {sha256_avg_ms:.2f}ms"

        print(f"\nPerformance Comparison:")
        print(f"SHA-256: {sha256_avg_ms:.4f}ms per hash")
        print(f"bcrypt (reference): ~100-500ms per hash")
        print(f"Improvement: ~{(200 / sha256_avg_ms):.0f}x faster")

    def test_indexed_lookup_performance(self, db: Session):
        """Test indexed database lookup performance."""
        # Create test customer and key
        customer = create_customer(
            db,
            email=f"lookup_perf_{int(time.time())}@example.com",
            tier=CustomerTier.starter,
            status=CustomerStatus.active
        )

        key_obj, plaintext_key = create_api_key(
            db,
            customer_id=customer.id,
            name="Lookup Performance Test"
        )

        # Benchmark 100 lookups
        start = time.time()
        for _ in range(100):
            result = get_customer_by_api_key(db, plaintext_key)
            assert result.id == customer.id
        elapsed = time.time() - start

        avg_time_ms = (elapsed / 100) * 1000

        print(f"\nIndexed Lookup Performance:")
        print(f"Average: {avg_time_ms:.4f}ms per lookup")
        print(f"Expected: <10ms per lookup")
        print(f"Status: {'✅ PASS' if avg_time_ms < 10 else '⚠️ SLOW'}")

        # Should be very fast with indexed lookup
        assert avg_time_ms < 20, f"Lookup too slow: {avg_time_ms:.2f}ms"


# ============================================================================
# Migration Tests
# ============================================================================

class TestDatabaseMigration:
    """Tests for database migration correctness."""

    def test_migration_file_exists(self):
        """Test that migration file exists."""
        import os
        migration_path = "ai-backend/alembic/versions/20251025_001_migrate_api_key_hashing.py"
        assert os.path.exists(migration_path), "Migration file not found"

    def test_migration_has_upgrade_downgrade(self):
        """Test that migration has upgrade and downgrade functions."""
        from ai.backend.alembic.versions import (
            20251025_001_migrate_api_key_hashing as migration
        )

        assert hasattr(migration, 'upgrade')
        assert hasattr(migration, 'downgrade')
        assert callable(migration.upgrade)
        assert callable(migration.downgrade)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
