#!/usr/bin/env python3
"""
Performance monitoring script for AI Moderator API.

This script makes test requests to the moderation endpoint,
collects timing data, and generates a performance report with
percentile analysis.

Usage:
    python scripts/monitor_performance.py [--url URL] [--count N] [--api-key KEY]

Example:
    python scripts/monitor_performance.py --url http://localhost:8000 --count 100
"""

import argparse
import json
import time
import statistics
from typing import List, Dict, Optional
import requests
from datetime import datetime


class PerformanceMonitor:
    """Monitor and analyze API performance."""

    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.results = []

    def make_test_request(self, message: str, test_id: int) -> Optional[Dict]:
        """Make a single test request and collect timing data."""
        url = f"{self.base_url}/v1/moderate"
        headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
        }

        payload = {
            "message": message,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "player": {
                "uuid": f"test-player-{test_id}",
                "name": f"TestPlayer{test_id}",
            },
        }

        try:
            start_time = time.time()
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            total_time_ms = (time.time() - start_time) * 1000

            if response.status_code == 200:
                data = response.json()

                # Extract timing from response headers
                timing_data = {
                    "total_ms": total_time_ms,
                    "server_total_ms": self._parse_timing(
                        response.headers.get("X-Response-Time")
                    ),
                    "pre_filter_ms": self._parse_timing(
                        response.headers.get("X-Timing-Pre-Filter")
                    ),
                    "rag_ms": self._parse_timing(response.headers.get("X-Timing-RAG")),
                    "claude_ms": self._parse_timing(
                        response.headers.get("X-Timing-Claude")
                    ),
                    "db_ms": self._parse_timing(response.headers.get("X-Timing-DB")),
                    "request_id": response.headers.get("X-Request-ID"),
                    "action": data.get("action"),
                    "filtered_pre_llm": data.get("metadata", {}).get(
                        "filtered_pre_llm"
                    ),
                }

                return timing_data
            else:
                print(
                    f"Request {test_id} failed with status {response.status_code}: {response.text}"
                )
                return None

        except Exception as e:
            print(f"Request {test_id} failed with error: {e}")
            return None

    def _parse_timing(self, timing_str: Optional[str]) -> float:
        """Parse timing string like '123.4ms' to float."""
        if not timing_str:
            return 0.0
        try:
            return float(timing_str.replace("ms", ""))
        except (ValueError, AttributeError):
            return 0.0

    def run_test(self, num_requests: int = 100, test_messages: Optional[List[str]] = None):
        """Run performance test with multiple requests."""
        if test_messages is None:
            # Default test messages covering different scenarios
            test_messages = [
                "Hello everyone, how are you?",  # Clean message
                "THIS IS ALL CAPS!!!",  # Caps spam
                "Check out my website: www.example.com",  # URL spam
                "You're terrible at this game",  # Mild toxicity
                "I love this server!",  # Positive message
                "wtf is going on here",  # Mild profanity
                "gg everyone, well played",  # Clean gaming message
                "Can someone help me with mining?",  # Question
                "Thanks for the help!",  # Gratitude
                "This is so much fun!",  # Enthusiasm
            ]

        print(f"Starting performance test: {num_requests} requests")
        print(f"Target URL: {self.base_url}/v1/moderate")
        print(f"Test messages: {len(test_messages)} different messages")
        print("-" * 60)

        start_time = time.time()

        for i in range(num_requests):
            message = test_messages[i % len(test_messages)]
            result = self.make_test_request(message, i + 1)

            if result:
                self.results.append(result)

            # Progress indicator
            if (i + 1) % 10 == 0:
                print(f"Completed {i + 1}/{num_requests} requests...")

        total_duration = time.time() - start_time
        print(f"\nTest completed in {total_duration:.2f} seconds")
        print(f"Successful requests: {len(self.results)}/{num_requests}")
        print(f"Average throughput: {len(self.results)/total_duration:.2f} req/sec")

    def calculate_percentile(self, values: List[float], percentile: int) -> float:
        """Calculate the Nth percentile of a list of values."""
        if not values:
            return 0.0
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile / 100)
        return sorted_values[min(index, len(sorted_values) - 1)]

    def analyze_results(self) -> Dict:
        """Analyze collected timing data and generate statistics."""
        if not self.results:
            return {"error": "No successful requests to analyze"}

        # Extract different timing metrics
        total_times = [r["total_ms"] for r in self.results]
        server_times = [r["server_total_ms"] for r in self.results if r["server_total_ms"] > 0]
        pre_filter_times = [r["pre_filter_ms"] for r in self.results if r["pre_filter_ms"] > 0]
        rag_times = [r["rag_ms"] for r in self.results if r["rag_ms"] > 0]
        claude_times = [r["claude_ms"] for r in self.results if r["claude_ms"] > 0]
        db_times = [r["db_ms"] for r in self.results if r["db_ms"] > 0]

        # Calculate pre-filter rate
        pre_filtered = sum(1 for r in self.results if r.get("filtered_pre_llm"))
        pre_filter_rate = (pre_filtered / len(self.results)) * 100

        # Identify slowest components
        avg_timings = {
            "pre_filter": statistics.mean(pre_filter_times) if pre_filter_times else 0,
            "rag": statistics.mean(rag_times) if rag_times else 0,
            "claude": statistics.mean(claude_times) if claude_times else 0,
            "db": statistics.mean(db_times) if db_times else 0,
        }
        slowest_component = max(avg_timings.items(), key=lambda x: x[1])

        return {
            "summary": {
                "total_requests": len(self.results),
                "pre_filter_rate_pct": round(pre_filter_rate, 2),
                "slowest_component": {
                    "name": slowest_component[0],
                    "avg_time_ms": round(slowest_component[1], 2),
                },
            },
            "response_time_ms": {
                "p50": round(self.calculate_percentile(total_times, 50), 2),
                "p95": round(self.calculate_percentile(total_times, 95), 2),
                "p99": round(self.calculate_percentile(total_times, 99), 2),
                "mean": round(statistics.mean(total_times), 2),
                "min": round(min(total_times), 2),
                "max": round(max(total_times), 2),
            },
            "server_time_ms": {
                "p50": round(self.calculate_percentile(server_times, 50), 2) if server_times else 0,
                "p95": round(self.calculate_percentile(server_times, 95), 2) if server_times else 0,
                "p99": round(self.calculate_percentile(server_times, 99), 2) if server_times else 0,
                "mean": round(statistics.mean(server_times), 2) if server_times else 0,
            },
            "component_timings": {
                "pre_filter_ms": {
                    "mean": round(statistics.mean(pre_filter_times), 2) if pre_filter_times else 0,
                    "max": round(max(pre_filter_times), 2) if pre_filter_times else 0,
                },
                "rag_retrieval_ms": {
                    "mean": round(statistics.mean(rag_times), 2) if rag_times else 0,
                    "max": round(max(rag_times), 2) if rag_times else 0,
                },
                "claude_api_ms": {
                    "mean": round(statistics.mean(claude_times), 2) if claude_times else 0,
                    "max": round(max(claude_times), 2) if claude_times else 0,
                },
                "db_logging_ms": {
                    "mean": round(statistics.mean(db_times), 2) if db_times else 0,
                    "max": round(max(db_times), 2) if db_times else 0,
                },
            },
        }

    def generate_report(self) -> str:
        """Generate a formatted performance report."""
        analysis = self.analyze_results()

        if "error" in analysis:
            return f"Error: {analysis['error']}"

        report = []
        report.append("=" * 70)
        report.append("PERFORMANCE MONITORING REPORT")
        report.append("=" * 70)
        report.append(f"Generated: {datetime.utcnow().isoformat()}Z")
        report.append("")

        # Summary
        report.append("SUMMARY")
        report.append("-" * 70)
        report.append(f"Total Requests:        {analysis['summary']['total_requests']}")
        report.append(f"Pre-Filter Rate:       {analysis['summary']['pre_filter_rate_pct']}%")
        report.append(
            f"Slowest Component:     {analysis['summary']['slowest_component']['name']} "
            f"({analysis['summary']['slowest_component']['avg_time_ms']:.2f}ms avg)"
        )
        report.append("")

        # Response time percentiles
        report.append("RESPONSE TIME (Total Round-Trip)")
        report.append("-" * 70)
        rt = analysis["response_time_ms"]
        report.append(f"p50 (median):          {rt['p50']:.2f}ms")
        report.append(f"p95:                   {rt['p95']:.2f}ms")
        report.append(f"p99:                   {rt['p99']:.2f}ms")
        report.append(f"Mean:                  {rt['mean']:.2f}ms")
        report.append(f"Min:                   {rt['min']:.2f}ms")
        report.append(f"Max:                   {rt['max']:.2f}ms")
        report.append("")

        # Server-side timing
        report.append("SERVER-SIDE PROCESSING TIME")
        report.append("-" * 70)
        st = analysis["server_time_ms"]
        report.append(f"p50 (median):          {st['p50']:.2f}ms")
        report.append(f"p95:                   {st['p95']:.2f}ms")
        report.append(f"p99:                   {st['p99']:.2f}ms")
        report.append(f"Mean:                  {st['mean']:.2f}ms")
        report.append("")

        # Component breakdown
        report.append("COMPONENT TIMING BREAKDOWN")
        report.append("-" * 70)
        ct = analysis["component_timings"]

        report.append(f"Pre-Filter:            {ct['pre_filter_ms']['mean']:.2f}ms avg, "
                      f"{ct['pre_filter_ms']['max']:.2f}ms max")
        report.append(f"RAG Retrieval:         {ct['rag_retrieval_ms']['mean']:.2f}ms avg, "
                      f"{ct['rag_retrieval_ms']['max']:.2f}ms max")
        report.append(f"Claude API:            {ct['claude_api_ms']['mean']:.2f}ms avg, "
                      f"{ct['claude_api_ms']['max']:.2f}ms max")
        report.append(f"Database Logging:      {ct['db_logging_ms']['mean']:.2f}ms avg, "
                      f"{ct['db_logging_ms']['max']:.2f}ms max")
        report.append("")

        # Recommendations
        report.append("RECOMMENDATIONS")
        report.append("-" * 70)
        recommendations = []

        # Check for slow components
        if ct['claude_api_ms']['mean'] > 1000:
            recommendations.append(
                "- Claude API is slow (>1s avg). Consider caching or optimizing prompts."
            )
        if ct['rag_retrieval_ms']['mean'] > 100:
            recommendations.append(
                "- RAG retrieval is slow (>100ms avg). Check database indexes and query optimization."
            )
        if ct['db_logging_ms']['mean'] > 50:
            recommendations.append(
                "- Database logging is slow (>50ms avg). Consider connection pooling or async writes."
            )
        if rt['p99'] > 3000:
            recommendations.append(
                "- p99 latency is high (>3s). Investigate outliers and consider timeouts."
            )
        if analysis['summary']['pre_filter_rate_pct'] < 30:
            recommendations.append(
                f"- Low pre-filter rate ({analysis['summary']['pre_filter_rate_pct']:.1f}%). "
                "Consider tuning pre-filter rules to reduce LLM calls."
            )

        if recommendations:
            for rec in recommendations:
                report.append(rec)
        else:
            report.append("- All metrics are within acceptable ranges.")

        report.append("=" * 70)

        return "\n".join(report)

    def save_results(self, filename: str):
        """Save raw results to JSON file."""
        output = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "analysis": self.analyze_results(),
            "raw_results": self.results,
        }

        with open(filename, "w") as f:
            json.dump(output, f, indent=2)

        print(f"\nResults saved to: {filename}")


def main():
    parser = argparse.ArgumentParser(
        description="Monitor AI Moderator API performance"
    )
    parser.add_argument(
        "--url",
        default="http://localhost:8000",
        help="Base URL of the API (default: http://localhost:8000)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=100,
        help="Number of test requests to make (default: 100)",
    )
    parser.add_argument(
        "--api-key",
        default="test_key_12345",
        help="API key for authentication (default: test_key_12345)",
    )
    parser.add_argument(
        "--output",
        help="Save results to JSON file",
    )

    args = parser.parse_args()

    # Create monitor and run test
    monitor = PerformanceMonitor(args.url, args.api_key)
    monitor.run_test(num_requests=args.count)

    # Generate and print report
    print("\n")
    report = monitor.generate_report()
    print(report)

    # Save results if requested
    if args.output:
        monitor.save_results(args.output)


if __name__ == "__main__":
    main()
