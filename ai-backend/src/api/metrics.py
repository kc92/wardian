"""
Metrics collection and statistics for monitoring.
Tracks performance, costs, and system health.
"""

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional
import time
from collections import deque


@dataclass
class MetricData:
    """Single metric data point."""
    timestamp: float
    value: float
    labels: Dict[str, str]


class MetricsCollector:
    """
    Collects and aggregates metrics for monitoring.

    Tracks:
    - Response time (ms)
    - Pre-filter rate (%)
    - Claude API cost (USD)
    - RAG retrieval time (ms)
    """

    def __init__(self, max_samples: int = 1000):
        """
        Initialize metrics collector.

        Args:
            max_samples: Maximum number of samples to keep per metric
        """
        self.metrics: Dict[str, deque] = {}
        self.max_samples = max_samples

    def record(self, metric_name: str, value: float, labels: Optional[Dict[str, str]] = None):
        """
        Record a metric value.

        Args:
            metric_name: Name of the metric
            value: Metric value
            labels: Optional labels for the metric
        """
        if metric_name not in self.metrics:
            self.metrics[metric_name] = deque(maxlen=self.max_samples)

        self.metrics[metric_name].append(MetricData(
            timestamp=time.time(),
            value=value,
            labels=labels or {}
        ))

    def get_stats(self, metric_name: str, window_seconds: int = 300) -> Dict:
        """
        Get statistics for a metric within a time window.

        Args:
            metric_name: Name of the metric
            window_seconds: Time window in seconds (default: 300 = 5 minutes)

        Returns:
            Dict with statistics (count, min, max, avg, p50, p95, p99)
        """
        if metric_name not in self.metrics:
            return {}

        cutoff = time.time() - window_seconds
        recent = [m for m in self.metrics[metric_name] if m.timestamp > cutoff]

        if not recent:
            return {}

        values = [m.value for m in recent]
        sorted_values = sorted(values)

        return {
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / len(values),
            "p50": sorted_values[len(sorted_values) // 2],
            "p95": sorted_values[int(len(sorted_values) * 0.95)] if len(sorted_values) > 1 else sorted_values[0],
            "p99": sorted_values[int(len(sorted_values) * 0.99)] if len(sorted_values) > 1 else sorted_values[0],
        }

    def get_all_stats(self, window_seconds: int = 300) -> Dict:
        """
        Get statistics for all metrics.

        Args:
            window_seconds: Time window in seconds

        Returns:
            Dict with all metric statistics
        """
        return {
            metric_name: self.get_stats(metric_name, window_seconds)
            for metric_name in self.metrics.keys()
        }

    def clear(self):
        """Clear all metrics."""
        self.metrics.clear()


# Global metrics collector instance
metrics = MetricsCollector()
