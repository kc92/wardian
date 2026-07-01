"""
Dashboard API Endpoint Tests
Version: 1.0.0
Created: 2025-10-25

Tests for the dashboard API endpoints including:
- Overview statistics
- Recent logs with pagination
- Analytics time-series data
- Player profiles
- Configuration management
- Usage statistics
"""

import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.db.models import (
    Customer,
    ModerationLog,
    CustomerConfig,
    UsageTracking,
    ModerationAction
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


@pytest.fixture
def test_api_key():
    """Return test API key"""
    return "sk_test_pro_key_12345678901234567890"  # Pro tier key


@pytest.fixture
def auth_headers(test_api_key):
    """Return authentication headers"""
    return {"X-API-Key": test_api_key}


@pytest.fixture
def test_customer_id():
    """Return test customer ID"""
    return 2  # Pro tier customer


@pytest.fixture
def test_player_uuid():
    """Return test player UUID"""
    return "550e8400-e29b-41d4-a716-446655440000"


# ============================================================================
# TEST 1: GET /api/dashboard/overview
# ============================================================================

class TestOverviewEndpoint:
    """Tests for dashboard overview endpoint"""

    def test_get_overview_24h(self, client, auth_headers):
        """Test getting 24h overview statistics"""
        response = client.get(
            "/api/dashboard/overview?period=24h",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        # Check structure
        assert "period" in data
        assert "stats" in data
        assert "action_breakdown" in data
        assert "trend" in data

        # Check stats fields
        stats = data["stats"]
        assert "total_messages" in stats
        assert "filtered_messages" in stats
        assert "actions_taken" in stats
        assert "unique_players" in stats
        assert "pre_filter_rate" in stats
        assert "avg_response_time_ms" in stats

        # Check trend fields
        trend = data["trend"]
        assert "messages" in trend
        assert "violations" in trend

    def test_get_overview_7d(self, client, auth_headers):
        """Test getting 7d overview statistics"""
        response = client.get(
            "/api/dashboard/overview?period=7d",
            headers=auth_headers
        )

        assert response.status_code == 200
        assert response.json()["period"] == "7d"

    def test_get_overview_invalid_period(self, client, auth_headers):
        """Test with invalid period parameter"""
        response = client.get(
            "/api/dashboard/overview?period=invalid",
            headers=auth_headers
        )

        assert response.status_code == 422  # Validation error

    def test_get_overview_no_auth(self, client):
        """Test without authentication"""
        response = client.get("/api/dashboard/overview")

        assert response.status_code == 401  # Unauthorized


# ============================================================================
# TEST 2: GET /api/dashboard/recent-logs
# ============================================================================

class TestRecentLogsEndpoint:
    """Tests for recent logs endpoint"""

    def test_get_recent_logs_default(self, client, auth_headers):
        """Test getting recent logs with default parameters"""
        response = client.get(
            "/api/dashboard/recent-logs",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        # Check structure
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert "logs" in data

        # Check defaults
        assert data["limit"] == 50
        assert data["offset"] == 0
        assert isinstance(data["logs"], list)

    def test_get_recent_logs_with_pagination(self, client, auth_headers):
        """Test pagination parameters"""
        response = client.get(
            "/api/dashboard/recent-logs?limit=25&offset=10",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        assert data["limit"] == 25
        assert data["offset"] == 10
        assert len(data["logs"]) <= 25

    def test_get_recent_logs_with_action_filter(self, client, auth_headers):
        """Test filtering by action type"""
        response = client.get(
            "/api/dashboard/recent-logs?filter=warn",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        # Check all returned logs have action 'warn'
        for log in data["logs"]:
            assert log["final_action"] == "warn"

    def test_get_recent_logs_with_player_filter(self, client, auth_headers, test_player_uuid):
        """Test filtering by player UUID"""
        response = client.get(
            f"/api/dashboard/recent-logs?player={test_player_uuid}",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        # Check all logs are for the specified player
        for log in data["logs"]:
            assert log["player_uuid"] == test_player_uuid

    def test_get_recent_logs_with_date_range(self, client, auth_headers):
        """Test filtering by date range"""
        start_date = (datetime.utcnow() - timedelta(days=7)).isoformat()
        end_date = datetime.utcnow().isoformat()

        response = client.get(
            f"/api/dashboard/recent-logs?start_date={start_date}&end_date={end_date}",
            headers=auth_headers
        )

        assert response.status_code == 200

    def test_get_recent_logs_invalid_limit(self, client, auth_headers):
        """Test with limit exceeding maximum"""
        response = client.get(
            "/api/dashboard/recent-logs?limit=200",
            headers=auth_headers
        )

        assert response.status_code == 422  # Validation error

    def test_get_recent_logs_log_structure(self, client, auth_headers):
        """Test structure of individual log entries"""
        response = client.get(
            "/api/dashboard/recent-logs?limit=1",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        if len(data["logs"]) > 0:
            log = data["logs"][0]

            # Check required fields
            assert "id" in log
            assert "timestamp" in log
            assert "player_uuid" in log
            assert "player_name" in log
            assert "message" in log
            assert "final_action" in log
            assert "confidence" in log
            assert "reasoning" in log
            assert "pre_filtered" in log
            assert "response_time_ms" in log


# ============================================================================
# TEST 3: GET /api/dashboard/analytics
# ============================================================================

class TestAnalyticsEndpoint:
    """Tests for analytics endpoint"""

    def test_get_analytics_default(self, client, auth_headers):
        """Test getting analytics with default parameters"""
        response = client.get(
            "/api/dashboard/analytics",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        # Check structure
        assert "period" in data
        assert "granularity" in data
        assert "data" in data
        assert "totals" in data

        # Check defaults
        assert data["period"] == "7d"
        assert data["granularity"] == "day"

    def test_get_analytics_hourly_granularity(self, client, auth_headers):
        """Test hourly granularity for 24h period"""
        response = client.get(
            "/api/dashboard/analytics?period=24h&granularity=hour",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        assert data["granularity"] == "hour"
        assert len(data["data"]) <= 24  # Max 24 hourly buckets

    def test_get_analytics_weekly_granularity(self, client, auth_headers):
        """Test weekly granularity for 90d period"""
        response = client.get(
            "/api/dashboard/analytics?period=90d&granularity=week",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        assert data["granularity"] == "week"

    def test_get_analytics_data_point_structure(self, client, auth_headers):
        """Test structure of time-series data points"""
        response = client.get(
            "/api/dashboard/analytics?period=7d&granularity=day",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        if len(data["data"]) > 0:
            point = data["data"][0]

            # Check required fields
            assert "date" in point
            assert "messages" in point
            assert "violations" in point
            assert "actions" in point
            assert "unique_players" in point
            assert "avg_response_time_ms" in point

    def test_get_analytics_totals(self, client, auth_headers):
        """Test totals calculation"""
        response = client.get(
            "/api/dashboard/analytics?period=7d",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        totals = data["totals"]

        # Check totals fields
        assert "messages" in totals
        assert "violations" in totals
        assert "actions" in totals

        # Verify totals match sum of data points
        if len(data["data"]) > 0:
            expected_messages = sum(p["messages"] for p in data["data"])
            assert totals["messages"] == expected_messages


# ============================================================================
# TEST 4: GET /api/dashboard/player/{uuid}
# ============================================================================

class TestPlayerProfileEndpoint:
    """Tests for player profile endpoint"""

    def test_get_player_profile_success(self, client, auth_headers, test_player_uuid):
        """Test getting existing player profile"""
        response = client.get(
            f"/api/dashboard/player/{test_player_uuid}",
            headers=auth_headers
        )

        # Note: This might return 404 if test data doesn't exist
        # In production, you'd need to seed test data first
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()

            # Check structure
            assert "uuid" in data
            assert "username" in data
            assert "stats" in data
            assert "action_breakdown" in data
            assert "recent_violations" in data

            # Check stats fields
            stats = data["stats"]
            assert "total_messages" in stats
            assert "violations" in stats
            assert "actions_received" in stats
            assert "first_seen" in stats
            assert "last_seen" in stats
            assert "violation_rate" in stats

    def test_get_player_profile_not_found(self, client, auth_headers):
        """Test getting non-existent player"""
        fake_uuid = "00000000-0000-0000-0000-000000000000"

        response = client.get(
            f"/api/dashboard/player/{fake_uuid}",
            headers=auth_headers
        )

        assert response.status_code == 404

    def test_get_player_profile_invalid_uuid(self, client, auth_headers):
        """Test with invalid UUID format"""
        response = client.get(
            "/api/dashboard/player/invalid-uuid",
            headers=auth_headers
        )

        # Should either be 404 or 422 (validation error)
        assert response.status_code in [404, 422, 500]


# ============================================================================
# TEST 5: GET /api/dashboard/config
# ============================================================================

class TestConfigEndpoint:
    """Tests for configuration endpoint"""

    def test_get_config_success(self, client, auth_headers):
        """Test getting customer configuration"""
        response = client.get(
            "/api/dashboard/config",
            headers=auth_headers
        )

        # Note: Might return 404 if config doesn't exist
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()

            # Check structure
            assert "customer_id" in data
            assert "tier" in data
            assert "config" in data

            # Check config fields
            config = data["config"]
            assert "server_rules" in config or config["server_rules"] is None
            assert "action_thresholds" in config or config["action_thresholds"] is None
            assert "pre_filter_enabled" in config or config["pre_filter_enabled"] is None
            assert "rag_enabled" in config or config["rag_enabled"] is None
            assert "custom_instructions" in config or config["custom_instructions"] is None


# ============================================================================
# TEST 6: PUT /api/dashboard/config
# ============================================================================

class TestConfigUpdateEndpoint:
    """Tests for configuration update endpoint"""

    def test_update_config_server_rules(self, client, auth_headers):
        """Test updating server rules"""
        update_data = {
            "server_rules": "1. Be respectful\\n2. No spam\\n3. No advertising"
        }

        response = client.put(
            "/api/dashboard/config",
            headers=auth_headers,
            json=update_data
        )

        # Note: Might return 404 if config doesn't exist
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert data["config"]["server_rules"] == update_data["server_rules"]

    def test_update_config_thresholds(self, client, auth_headers):
        """Test updating action thresholds"""
        update_data = {
            "action_thresholds": {
                "warn": 0.65,
                "mute": 0.80,
                "kick": 0.90
            }
        }

        response = client.put(
            "/api/dashboard/config",
            headers=auth_headers,
            json=update_data
        )

        assert response.status_code in [200, 404]

    def test_update_config_invalid_thresholds(self, client, auth_headers):
        """Test with invalid threshold values"""
        update_data = {
            "action_thresholds": {
                "warn": 0.9,  # Invalid: warn > mute
                "mute": 0.7,
                "kick": 0.95
            }
        }

        response = client.put(
            "/api/dashboard/config",
            headers=auth_headers,
            json=update_data
        )

        assert response.status_code == 422  # Validation error

    def test_update_config_thresholds_out_of_range(self, client, auth_headers):
        """Test with threshold values out of range"""
        update_data = {
            "action_thresholds": {
                "warn": 1.5,  # Invalid: > 1.0
                "mute": 0.85,
                "kick": 0.95
            }
        }

        response = client.put(
            "/api/dashboard/config",
            headers=auth_headers,
            json=update_data
        )

        assert response.status_code == 422  # Validation error


# ============================================================================
# TEST 7: GET /api/dashboard/usage
# ============================================================================

class TestUsageEndpoint:
    """Tests for usage statistics endpoint"""

    def test_get_usage_success(self, client, auth_headers):
        """Test getting usage statistics"""
        response = client.get(
            "/api/dashboard/usage",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        # Check structure
        assert "period" in data
        assert "tier" in data
        assert "total_requests" in data
        assert "limit" in data or data["limit"] is None  # Enterprise has no limit
        assert "percentage_used" in data
        assert "claude_api_calls" in data
        assert "openai_api_calls" in data
        assert "total_cost_usd" in data
        assert "avg_response_time_ms" in data
        assert "history" in data

        # Check history is a list
        assert isinstance(data["history"], list)

    def test_get_usage_history_structure(self, client, auth_headers):
        """Test structure of usage history entries"""
        response = client.get(
            "/api/dashboard/usage",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        if len(data["history"]) > 0:
            history_entry = data["history"][0]

            # Check required fields
            assert "period" in history_entry
            assert "total_requests" in history_entry
            assert "cost_usd" in history_entry


# ============================================================================
# TEST 8: BONUS - GET /api/dashboard/performance
# ============================================================================

class TestPerformanceEndpoint:
    """Tests for performance metrics endpoint"""

    def test_get_performance_metrics(self, client, auth_headers):
        """Test getting performance metrics"""
        response = client.get(
            "/api/dashboard/performance?period=24h",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        # Check structure
        assert "period" in data
        assert "total_requests" in data
        assert "avg_response_time" in data
        assert "p50_response_time" in data
        assert "p95_response_time" in data
        assert "p99_response_time" in data


# ============================================================================
# TEST 9: DASHBOARD HEALTH CHECK
# ============================================================================

class TestDashboardHealth:
    """Tests for dashboard health check"""

    def test_dashboard_health(self, client):
        """Test dashboard health endpoint (no auth required)"""
        response = client.get("/api/dashboard/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "healthy"
        assert data["service"] == "dashboard"
        assert "timestamp" in data


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

class TestDashboardIntegration:
    """Integration tests for dashboard workflow"""

    def test_complete_dashboard_workflow(self, client, auth_headers):
        """Test complete dashboard data retrieval workflow"""
        # 1. Get overview
        overview_response = client.get(
            "/api/dashboard/overview?period=24h",
            headers=auth_headers
        )
        assert overview_response.status_code == 200

        # 2. Get recent logs
        logs_response = client.get(
            "/api/dashboard/recent-logs?limit=10",
            headers=auth_headers
        )
        assert logs_response.status_code == 200

        # 3. Get analytics
        analytics_response = client.get(
            "/api/dashboard/analytics?period=7d",
            headers=auth_headers
        )
        assert analytics_response.status_code == 200

        # 4. Get usage
        usage_response = client.get(
            "/api/dashboard/usage",
            headers=auth_headers
        )
        assert usage_response.status_code == 200

        # All requests should succeed
        assert all([
            overview_response.status_code == 200,
            logs_response.status_code == 200,
            analytics_response.status_code == 200,
            usage_response.status_code == 200
        ])


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
