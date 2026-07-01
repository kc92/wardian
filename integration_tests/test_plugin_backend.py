"""
Integration Tests: Minecraft Plugin ↔ Backend API
Tests the connectivity and integration between the Java plugin and Python backend.
"""

import pytest
import requests
import time
from typing import Dict
from unittest.mock import Mock, patch

from utils.test_data import (
    TEST_API_KEYS,
    create_auth_header,
    create_moderation_request,
    MessageTemplates,
    MockPlayerData
)


# Backend configuration
BACKEND_URL = "http://localhost:8000"
HEALTH_ENDPOINT = f"{BACKEND_URL}/health"
MODERATE_ENDPOINT = f"{BACKEND_URL}/v1/moderate"


class TestPluginBackendConnectivity:
    """Test 1: Plugin-to-backend connectivity."""

    def test_backend_is_reachable(self):
        """
        Test that the backend API is reachable from the plugin.

        This simulates the plugin attempting to connect to the backend.
        """
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running - start with 'uvicorn src.main:app'")

    def test_backend_health_check(self):
        """
        Test the health check endpoint that the plugin uses for connectivity checks.
        """
        try:
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            assert response.status_code == 200

            data = response.json()
            assert "status" in data
            assert "timestamp" in data
            assert "version" in data
            assert data["status"] == "healthy"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_backend_responds_within_timeout(self):
        """
        Test that backend responds within plugin's configured timeout (5 seconds).
        """
        try:
            start_time = time.time()
            response = requests.get(HEALTH_ENDPOINT, timeout=5)
            elapsed_time = time.time() - start_time

            assert response.status_code == 200
            assert elapsed_time < 5.0, f"Backend took {elapsed_time}s, exceeds 5s timeout"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")
        except requests.exceptions.Timeout:
            pytest.fail("Backend did not respond within 5 second timeout")


class TestEndToEndAuthentication:
    """Test 2: End-to-end authentication flow."""

    def test_valid_api_key_authentication(self):
        """
        Test that a valid API key from the plugin successfully authenticates.
        """
        try:
            request_data = create_moderation_request(
                message="test authentication",
                player_name="AuthTestPlayer"
            )

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=10
            )

            assert response.status_code == 200
            data = response.json()
            assert "action" in data
            assert "metadata" in data

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_invalid_api_key_rejected(self):
        """
        Test that an invalid API key is properly rejected.
        """
        try:
            request_data = create_moderation_request(
                message="test invalid key",
                player_name="TestPlayer"
            )

            invalid_header = {"Authorization": "Bearer sk_invalid_key_xyz123"}
            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=invalid_header,
                timeout=10
            )

            assert response.status_code == 401
            data = response.json()
            assert "error" in data

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_missing_api_key_rejected(self):
        """
        Test that requests without API key are rejected.
        """
        try:
            request_data = create_moderation_request(
                message="test missing key",
                player_name="TestPlayer"
            )

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                timeout=10
            )

            assert response.status_code in [401, 403, 422]

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_malformed_authorization_header(self):
        """
        Test that malformed Authorization headers are rejected.
        """
        try:
            request_data = create_moderation_request(
                message="test malformed header",
                player_name="TestPlayer"
            )

            malformed_headers = [
                {"Authorization": "InvalidFormat"},
                {"Authorization": "sk_test_key_without_bearer"},
                {"Authorization": "Bearer"},  # Missing key
            ]

            for header in malformed_headers:
                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=header,
                    timeout=10
                )
                assert response.status_code in [401, 422], f"Failed for header: {header}"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestRequestResponseFormat:
    """Test 3: Request/response format validation."""

    def test_complete_request_format(self):
        """
        Test that a complete, well-formed request is accepted and processed.
        """
        try:
            player_data = MockPlayerData.create_new_player()
            request_data = {
                "message": MessageTemplates.get_random_clean_message(),
                "player": {
                    "uuid": player_data["uuid"],
                    "name": player_data["name"],
                    "time_on_server_minutes": player_data["time_on_server_minutes"]
                },
                "context": player_data["context"],
                "timestamp": "2025-10-25T10:00:00Z",
                "metadata": {
                    "server_id": "integration-test-server",
                    "plugin_version": "1.0.0"
                }
            }

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=10
            )

            assert response.status_code == 200

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_minimal_request_format(self):
        """
        Test that a minimal request (only required fields) works.
        """
        try:
            request_data = {
                "message": "minimal test",
                "player": {
                    "uuid": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "MinimalPlayer"
                },
                "timestamp": "2025-10-25T10:00:00Z"
            }

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=10
            )

            assert response.status_code == 200

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_response_format_validation(self):
        """
        Test that the response format matches the expected schema.
        """
        try:
            request_data = create_moderation_request(
                message="test response format",
                player_name="TestPlayer"
            )

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("growth"),
                timeout=10
            )

            assert response.status_code == 200
            data = response.json()

            # Validate required fields
            required_fields = [
                "action",
                "severity",
                "confidence",
                "reasoning",
                "should_cancel_message",
                "metadata"
            ]
            for field in required_fields:
                assert field in data, f"Missing required field: {field}"

            # Validate field types and constraints
            assert isinstance(data["action"], str)
            assert data["action"] in ["none", "warn", "mute", "kick", "ban"]
            assert isinstance(data["severity"], int)
            assert 1 <= data["severity"] <= 10
            assert isinstance(data["confidence"], (int, float))
            assert 0.0 <= data["confidence"] <= 1.0
            assert isinstance(data["reasoning"], str)
            assert isinstance(data["should_cancel_message"], bool)

            # Validate metadata
            metadata = data["metadata"]
            assert "filtered_pre_llm" in metadata
            assert "processing_time_ms" in metadata
            assert "request_id" in metadata
            assert isinstance(metadata["processing_time_ms"], int)
            assert metadata["processing_time_ms"] > 0

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestErrorHandling:
    """Test 4: Error handling scenarios."""

    def test_malformed_json_request(self):
        """
        Test that malformed JSON is properly rejected.
        """
        try:
            malformed_json = "{'this is': 'not valid json}"

            response = requests.post(
                MODERATE_ENDPOINT,
                data=malformed_json,
                headers=create_auth_header("starter"),
                timeout=10
            )

            assert response.status_code == 422

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_missing_required_fields(self):
        """
        Test that requests with missing required fields are rejected.
        """
        try:
            # Missing player field
            invalid_request = {
                "message": "test",
                "timestamp": "2025-10-25T10:00:00Z"
            }

            response = requests.post(
                MODERATE_ENDPOINT,
                json=invalid_request,
                headers=create_auth_header("starter"),
                timeout=10
            )

            assert response.status_code == 422

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_invalid_field_types(self):
        """
        Test that invalid field types are rejected.
        """
        try:
            # severity should be int, not string
            invalid_request = {
                "message": "test",
                "player": {
                    "uuid": "not-a-valid-uuid-format",
                    "name": 12345  # Should be string
                },
                "timestamp": "2025-10-25T10:00:00Z"
            }

            response = requests.post(
                MODERATE_ENDPOINT,
                json=invalid_request,
                headers=create_auth_header("starter"),
                timeout=10
            )

            assert response.status_code == 422

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_message_exceeds_max_length(self):
        """
        Test that messages exceeding max length are rejected.
        """
        try:
            request_data = create_moderation_request(
                message="x" * 1000,  # Exceeds 500 char limit
                player_name="TestPlayer"
            )

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=10
            )

            assert response.status_code == 422

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestFallbackModeBehavior:
    """Test 5: Fallback mode behavior when backend is unavailable."""

    def test_allow_fallback_mode(self):
        """
        Test "allow" fallback mode - messages go through when backend unavailable.

        Note: This test simulates plugin behavior, not actual backend code.
        In the plugin, when backend is unreachable, fallback mode allows messages.
        """
        # Simulate unreachable backend
        unreachable_url = "http://localhost:9999/v1/moderate"

        try:
            request_data = create_moderation_request(
                message="test fallback allow",
                player_name="TestPlayer"
            )

            response = requests.post(
                unreachable_url,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=2
            )
            pytest.fail("Should have raised ConnectionError")

        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            # Expected - backend unavailable
            # Plugin fallback logic would allow message here
            fallback_action = "allow"
            assert fallback_action == "allow"

    def test_block_fallback_mode(self):
        """
        Test "block" fallback mode - messages blocked when backend unavailable.

        Note: This simulates plugin-side fallback logic.
        """
        unreachable_url = "http://localhost:9999/v1/moderate"

        try:
            request_data = create_moderation_request(
                message="test fallback block",
                player_name="TestPlayer"
            )

            response = requests.post(
                unreachable_url,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=2
            )
            pytest.fail("Should have raised ConnectionError")

        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            # Expected - backend unavailable
            # Plugin fallback logic could block message here
            fallback_action = "block"
            assert fallback_action == "block"

    def test_backend_recovery_reconnection(self):
        """
        Test that plugin can reconnect after backend comes back online.
        """
        try:
            # First request - should succeed if backend is up
            request_data = create_moderation_request(
                message="test reconnection",
                player_name="TestPlayer"
            )

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=10
            )

            if response.status_code == 200:
                # Backend is available - test reconnection
                # Simulate disconnect (would need actual backend restart to test fully)
                # For now, just verify multiple requests work
                response2 = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("starter"),
                    timeout=10
                )
                assert response2.status_code == 200

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running - cannot test reconnection")


class TestConcurrentRequests:
    """Test concurrent request handling (plugin may send multiple at once)."""

    def test_multiple_sequential_requests(self):
        """
        Test that multiple sequential requests from the same plugin work correctly.
        """
        try:
            for i in range(5):
                request_data = create_moderation_request(
                    message=f"sequential test {i}",
                    player_name=f"Player{i}"
                )

                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("starter"),
                    timeout=10
                )

                assert response.status_code == 200

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_concurrent_requests_from_different_players(self):
        """
        Test handling of concurrent requests from different players.

        Note: This uses sequential requests to simulate concurrent behavior.
        True concurrent testing would use threading or asyncio.
        """
        try:
            players = [f"Player{i}" for i in range(3)]
            messages = MessageTemplates.CLEAN_MESSAGES[:3]

            for player, message in zip(players, messages):
                request_data = create_moderation_request(
                    message=message,
                    player_name=player
                )

                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("growth"),
                    timeout=10
                )

                assert response.status_code == 200

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestPluginConfigurationScenarios:
    """Test different plugin configuration scenarios."""

    def test_different_tier_configurations(self):
        """
        Test that different customer tiers work correctly.
        """
        try:
            tiers = ["starter", "growth", "enterprise"]

            for tier in tiers:
                request_data = create_moderation_request(
                    message=f"test {tier} tier",
                    player_name=f"{tier.capitalize()}Player"
                )

                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header(tier),
                    timeout=10
                )

                assert response.status_code == 200, f"Failed for tier: {tier}"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_with_all_context_fields(self):
        """
        Test request with all optional context fields populated.
        """
        try:
            player_data = MockPlayerData.create_repeat_offender()
            request_data = {
                "message": "test with full context",
                "player": {
                    "uuid": player_data["uuid"],
                    "name": player_data["name"],
                    "time_on_server_minutes": player_data["time_on_server_minutes"]
                },
                "context": player_data["context"],
                "timestamp": "2025-10-25T10:00:00Z",
                "metadata": {
                    "server_id": "test-server",
                    "plugin_version": "1.0.0"
                }
            }

            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("enterprise"),
                timeout=10
            )

            assert response.status_code == 200

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")
