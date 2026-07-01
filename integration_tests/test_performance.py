"""
Performance Tests for AI Game Moderator
Validates response time requirements and system performance under load.
"""

import pytest
import requests
import time
import statistics
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed

from utils.test_data import (
    create_auth_header,
    create_moderation_request,
    MessageTemplates,
    generate_test_messages
)


# Backend configuration
BACKEND_URL = "http://localhost:8000"
MODERATE_ENDPOINT = f"{BACKEND_URL}/v1/moderate"

# Performance requirements
RESPONSE_TIME_REQUIREMENT_MS = 2000  # <2 seconds (p95)
SINGLE_REQUEST_TARGET_MS = 1000  # Target for single requests


class PerformanceMetrics:
    """Helper class to track and calculate performance metrics."""

    def __init__(self):
        self.response_times: List[float] = []
        self.successful_requests = 0
        self.failed_requests = 0
        self.start_time = None
        self.end_time = None

    def add_response_time(self, response_time_ms: float, success: bool = True):
        """Add a response time measurement."""
        self.response_times.append(response_time_ms)
        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1

    def get_statistics(self) -> Dict:
        """Calculate and return performance statistics."""
        if not self.response_times:
            return {
                "count": 0,
                "mean": 0,
                "median": 0,
                "p95": 0,
                "p99": 0,
                "min": 0,
                "max": 0,
                "successful": 0,
                "failed": 0
            }

        sorted_times = sorted(self.response_times)
        count = len(sorted_times)

        return {
            "count": count,
            "mean": statistics.mean(sorted_times),
            "median": statistics.median(sorted_times),
            "p95": sorted_times[int(count * 0.95)] if count > 0 else 0,
            "p99": sorted_times[int(count * 0.99)] if count > 0 else 0,
            "min": min(sorted_times),
            "max": max(sorted_times),
            "successful": self.successful_requests,
            "failed": self.failed_requests,
            "total_time": (self.end_time - self.start_time) if self.start_time and self.end_time else 0
        }

    def print_report(self):
        """Print a formatted performance report."""
        stats = self.get_statistics()
        print("\n" + "="*60)
        print("PERFORMANCE TEST REPORT")
        print("="*60)
        print(f"Total Requests:    {stats['count']}")
        print(f"Successful:        {stats['successful']}")
        print(f"Failed:            {stats['failed']}")
        print(f"Total Time:        {stats['total_time']:.2f}s")
        print("-"*60)
        print(f"Mean Response:     {stats['mean']:.2f}ms")
        print(f"Median Response:   {stats['median']:.2f}ms")
        print(f"P95 Response:      {stats['p95']:.2f}ms")
        print(f"P99 Response:      {stats['p99']:.2f}ms")
        print(f"Min Response:      {stats['min']:.2f}ms")
        print(f"Max Response:      {stats['max']:.2f}ms")
        print("="*60 + "\n")


class TestSingleRequestPerformance:
    """Test 1: Single request response time (<2s requirement)."""

    def test_single_request_response_time(self):
        """
        Test that a single request completes within 2 seconds (p95 requirement).
        """
        try:
            request_data = create_moderation_request(
                message=MessageTemplates.get_random_clean_message(),
                player_name="PerfTestPlayer"
            )

            start_time = time.time()
            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("starter"),
                timeout=10
            )
            elapsed_ms = (time.time() - start_time) * 1000

            assert response.status_code == 200, "Request failed"
            assert elapsed_ms < RESPONSE_TIME_REQUIREMENT_MS, \
                f"Response time {elapsed_ms:.2f}ms exceeds {RESPONSE_TIME_REQUIREMENT_MS}ms requirement"

            print(f"\nSingle request completed in {elapsed_ms:.2f}ms")

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_single_request_multiple_samples(self):
        """
        Test multiple single requests to get average performance.
        """
        try:
            metrics = PerformanceMetrics()
            num_samples = 10

            for i in range(num_samples):
                request_data = create_moderation_request(
                    message=MessageTemplates.get_random_clean_message(),
                    player_name=f"PerfTest{i}"
                )

                start_time = time.time()
                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("growth"),
                    timeout=10
                )
                elapsed_ms = (time.time() - start_time) * 1000

                success = response.status_code == 200
                metrics.add_response_time(elapsed_ms, success)

            stats = metrics.get_statistics()
            print(f"\nSingle Request Performance ({num_samples} samples):")
            print(f"  Mean: {stats['mean']:.2f}ms")
            print(f"  Median: {stats['median']:.2f}ms")
            print(f"  P95: {stats['p95']:.2f}ms")

            assert stats['p95'] < RESPONSE_TIME_REQUIREMENT_MS, \
                f"P95 response time {stats['p95']:.2f}ms exceeds {RESPONSE_TIME_REQUIREMENT_MS}ms"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_response_time_with_context(self):
        """
        Test response time when request includes full player context.
        Context should not significantly impact performance.
        """
        try:
            # Request with full context
            request_data = {
                "message": "test with full context",
                "player": {
                    "uuid": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "ContextPlayer",
                    "time_on_server_minutes": 5000
                },
                "context": {
                    "recent_messages": [
                        {"message": f"msg {i}", "timestamp": "2025-10-25T10:00:00Z"}
                        for i in range(10)
                    ],
                    "violation_history": [
                        {
                            "type": "toxicity",
                            "action": "warn",
                            "timestamp": "2025-10-20T10:00:00Z"
                        }
                    ],
                    "warnings_count": 2,
                    "mutes_count": 1,
                    "kicks_count": 0
                },
                "timestamp": "2025-10-25T10:00:00Z"
            }

            start_time = time.time()
            response = requests.post(
                MODERATE_ENDPOINT,
                json=request_data,
                headers=create_auth_header("enterprise"),
                timeout=10
            )
            elapsed_ms = (time.time() - start_time) * 1000

            assert response.status_code == 200
            assert elapsed_ms < RESPONSE_TIME_REQUIREMENT_MS, \
                f"Response with context took {elapsed_ms:.2f}ms, exceeds {RESPONSE_TIME_REQUIREMENT_MS}ms"

            print(f"\nRequest with full context completed in {elapsed_ms:.2f}ms")

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestConcurrentRequests:
    """Test 2: Concurrent requests (10 simultaneous)."""

    def test_10_concurrent_requests(self):
        """
        Test system performance with 10 concurrent requests.
        All should complete within acceptable time.
        """
        try:
            num_concurrent = 10
            metrics = PerformanceMetrics()

            def send_request(request_id: int) -> Dict:
                """Send a single request and measure time."""
                request_data = create_moderation_request(
                    message=MessageTemplates.get_random_clean_message(),
                    player_name=f"Concurrent{request_id}"
                )

                start_time = time.time()
                try:
                    response = requests.post(
                        MODERATE_ENDPOINT,
                        json=request_data,
                        headers=create_auth_header("growth"),
                        timeout=10
                    )
                    elapsed_ms = (time.time() - start_time) * 1000
                    return {
                        "success": response.status_code == 200,
                        "time_ms": elapsed_ms,
                        "status_code": response.status_code
                    }
                except Exception as e:
                    elapsed_ms = (time.time() - start_time) * 1000
                    return {
                        "success": False,
                        "time_ms": elapsed_ms,
                        "error": str(e)
                    }

            # Execute concurrent requests
            metrics.start_time = time.time()
            with ThreadPoolExecutor(max_workers=num_concurrent) as executor:
                futures = [executor.submit(send_request, i) for i in range(num_concurrent)]

                for future in as_completed(futures):
                    result = future.result()
                    metrics.add_response_time(result["time_ms"], result["success"])

            metrics.end_time = time.time()

            stats = metrics.get_statistics()
            print(f"\nConcurrent Request Performance ({num_concurrent} concurrent):")
            print(f"  Total Time: {stats['total_time']:.2f}s")
            print(f"  Mean: {stats['mean']:.2f}ms")
            print(f"  P95: {stats['p95']:.2f}ms")
            print(f"  Successful: {stats['successful']}/{stats['count']}")

            # All requests should succeed
            assert stats['successful'] == num_concurrent, \
                f"Only {stats['successful']}/{num_concurrent} requests succeeded"

            # P95 should still be under requirement
            assert stats['p95'] < RESPONSE_TIME_REQUIREMENT_MS, \
                f"P95 {stats['p95']:.2f}ms exceeds {RESPONSE_TIME_REQUIREMENT_MS}ms under concurrent load"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_concurrent_different_message_types(self):
        """
        Test concurrent requests with different message types (clean, toxic, spam).
        """
        try:
            num_concurrent = 10
            messages = generate_test_messages(num_concurrent, category="mixed")
            metrics = PerformanceMetrics()

            def send_request(request_id: int, message: str) -> Dict:
                """Send a single request and measure time."""
                request_data = create_moderation_request(
                    message=message,
                    player_name=f"Player{request_id}"
                )

                start_time = time.time()
                try:
                    response = requests.post(
                        MODERATE_ENDPOINT,
                        json=request_data,
                        headers=create_auth_header("starter"),
                        timeout=10
                    )
                    elapsed_ms = (time.time() - start_time) * 1000
                    return {
                        "success": response.status_code == 200,
                        "time_ms": elapsed_ms
                    }
                except Exception as e:
                    elapsed_ms = (time.time() - start_time) * 1000
                    return {
                        "success": False,
                        "time_ms": elapsed_ms
                    }

            metrics.start_time = time.time()
            with ThreadPoolExecutor(max_workers=num_concurrent) as executor:
                futures = [
                    executor.submit(send_request, i, messages[i])
                    for i in range(num_concurrent)
                ]

                for future in as_completed(futures):
                    result = future.result()
                    metrics.add_response_time(result["time_ms"], result["success"])

            metrics.end_time = time.time()

            stats = metrics.get_statistics()
            assert stats['successful'] == num_concurrent
            assert stats['p95'] < RESPONSE_TIME_REQUIREMENT_MS

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestLoadTesting:
    """Test 3: Load test (100 sequential requests)."""

    def test_100_sequential_requests(self):
        """
        Test sustained load with 100 sequential requests.
        Validates system stability under continuous load.
        """
        try:
            num_requests = 100
            metrics = PerformanceMetrics()
            messages = generate_test_messages(num_requests, category="mixed")

            print(f"\nStarting load test: {num_requests} sequential requests...")

            metrics.start_time = time.time()

            for i, message in enumerate(messages):
                request_data = create_moderation_request(
                    message=message,
                    player_name=f"LoadTest{i}"
                )

                start_time = time.time()
                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("enterprise"),
                    timeout=10
                )
                elapsed_ms = (time.time() - start_time) * 1000

                success = response.status_code == 200
                metrics.add_response_time(elapsed_ms, success)

                # Progress indicator every 20 requests
                if (i + 1) % 20 == 0:
                    print(f"  Completed {i + 1}/{num_requests} requests...")

            metrics.end_time = time.time()

            stats = metrics.get_statistics()
            metrics.print_report()

            # Assertions
            assert stats['successful'] >= num_requests * 0.95, \
                f"Success rate {stats['successful']/num_requests:.1%} below 95%"

            assert stats['p95'] < RESPONSE_TIME_REQUIREMENT_MS, \
                f"P95 {stats['p95']:.2f}ms exceeds {RESPONSE_TIME_REQUIREMENT_MS}ms under load"

            # Mean should be significantly better than p95
            assert stats['mean'] < SINGLE_REQUEST_TARGET_MS, \
                f"Mean {stats['mean']:.2f}ms exceeds target {SINGLE_REQUEST_TARGET_MS}ms"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_sustained_load_performance_stability(self):
        """
        Test that performance remains stable throughout sustained load.
        Compare first 10 requests vs last 10 requests.
        """
        try:
            num_requests = 50
            first_10_times = []
            last_10_times = []

            for i in range(num_requests):
                request_data = create_moderation_request(
                    message=MessageTemplates.get_random_clean_message(),
                    player_name=f"StabilityTest{i}"
                )

                start_time = time.time()
                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("growth"),
                    timeout=10
                )
                elapsed_ms = (time.time() - start_time) * 1000

                if i < 10:
                    first_10_times.append(elapsed_ms)
                elif i >= num_requests - 10:
                    last_10_times.append(elapsed_ms)

            first_mean = statistics.mean(first_10_times)
            last_mean = statistics.mean(last_10_times)
            degradation = ((last_mean - first_mean) / first_mean) * 100

            print(f"\nPerformance Stability Test:")
            print(f"  First 10 avg: {first_mean:.2f}ms")
            print(f"  Last 10 avg:  {last_mean:.2f}ms")
            print(f"  Degradation:  {degradation:+.1f}%")

            # Performance should not degrade more than 20%
            assert degradation < 20, \
                f"Performance degraded by {degradation:.1f}% under sustained load"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestP95ResponseTime:
    """Test 4: P95 response time calculation and validation."""

    def test_p95_calculation_methodology(self):
        """
        Test that p95 response time is calculated correctly.
        Run 100 requests and validate p95 is below requirement.
        """
        try:
            num_samples = 100
            metrics = PerformanceMetrics()

            print(f"\nP95 Calculation Test: {num_samples} requests...")

            for i in range(num_samples):
                request_data = create_moderation_request(
                    message=MessageTemplates.get_random_clean_message(),
                    player_name=f"P95Test{i}"
                )

                start_time = time.time()
                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("starter"),
                    timeout=10
                )
                elapsed_ms = (time.time() - start_time) * 1000

                metrics.add_response_time(elapsed_ms, response.status_code == 200)

            stats = metrics.get_statistics()

            print(f"\nP95 Analysis ({num_samples} samples):")
            print(f"  Mean:   {stats['mean']:.2f}ms")
            print(f"  Median: {stats['median']:.2f}ms")
            print(f"  P95:    {stats['p95']:.2f}ms")
            print(f"  P99:    {stats['p99']:.2f}ms")
            print(f"  Max:    {stats['max']:.2f}ms")

            # P95 requirement
            assert stats['p95'] < RESPONSE_TIME_REQUIREMENT_MS, \
                f"P95 response time {stats['p95']:.2f}ms exceeds {RESPONSE_TIME_REQUIREMENT_MS}ms requirement"

            # At least 95% should be under the requirement
            under_requirement = sum(1 for t in metrics.response_times if t < RESPONSE_TIME_REQUIREMENT_MS)
            percentage_under = (under_requirement / num_samples) * 100

            assert percentage_under >= 95, \
                f"Only {percentage_under:.1f}% of requests under {RESPONSE_TIME_REQUIREMENT_MS}ms (need 95%)"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")


class TestDatabaseQueryPerformance:
    """Test 5: Database query performance impact."""

    def test_performance_with_database_logging(self):
        """
        Test that database logging doesn't significantly impact response time.

        Note: This requires database to be running and connected.
        """
        try:
            metrics = PerformanceMetrics()
            num_requests = 20

            for i in range(num_requests):
                request_data = create_moderation_request(
                    message=MessageTemplates.get_random_clean_message(),
                    player_name=f"DBPerfTest{i}"
                )

                start_time = time.time()
                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("growth"),
                    timeout=10
                )
                elapsed_ms = (time.time() - start_time) * 1000

                metrics.add_response_time(elapsed_ms, response.status_code == 200)

            stats = metrics.get_statistics()

            print(f"\nDatabase Logging Performance:")
            print(f"  Mean: {stats['mean']:.2f}ms")
            print(f"  P95:  {stats['p95']:.2f}ms")

            # Database operations should not push us over the limit
            assert stats['p95'] < RESPONSE_TIME_REQUIREMENT_MS, \
                f"With DB logging, P95 {stats['p95']:.2f}ms exceeds {RESPONSE_TIME_REQUIREMENT_MS}ms"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")

    def test_performance_comparison_with_without_context(self):
        """
        Compare performance of requests with and without player context.
        """
        try:
            num_samples = 10

            # Without context
            times_without_context = []
            for i in range(num_samples):
                request_data = {
                    "message": "test without context",
                    "player": {
                        "uuid": "550e8400-e29b-41d4-a716-446655440000",
                        "name": f"NoContext{i}"
                    },
                    "timestamp": "2025-10-25T10:00:00Z"
                }

                start_time = time.time()
                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("starter"),
                    timeout=10
                )
                elapsed_ms = (time.time() - start_time) * 1000
                times_without_context.append(elapsed_ms)

            # With context
            times_with_context = []
            for i in range(num_samples):
                request_data = {
                    "message": "test with context",
                    "player": {
                        "uuid": "550e8400-e29b-41d4-a716-446655440000",
                        "name": f"WithContext{i}",
                        "time_on_server_minutes": 5000
                    },
                    "context": {
                        "warnings_count": 2,
                        "mutes_count": 1,
                        "kicks_count": 0
                    },
                    "timestamp": "2025-10-25T10:00:00Z"
                }

                start_time = time.time()
                response = requests.post(
                    MODERATE_ENDPOINT,
                    json=request_data,
                    headers=create_auth_header("starter"),
                    timeout=10
                )
                elapsed_ms = (time.time() - start_time) * 1000
                times_with_context.append(elapsed_ms)

            mean_without = statistics.mean(times_without_context)
            mean_with = statistics.mean(times_with_context)
            difference = mean_with - mean_without

            print(f"\nContext Impact on Performance:")
            print(f"  Without context: {mean_without:.2f}ms")
            print(f"  With context:    {mean_with:.2f}ms")
            print(f"  Difference:      {difference:+.2f}ms")

            # Context should add minimal overhead (<50ms)
            assert abs(difference) < 50, \
                f"Context adds {difference:.2f}ms overhead (should be <50ms)"

        except requests.exceptions.ConnectionError:
            pytest.skip("Backend not running")
