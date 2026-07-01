"""Monitoring and metrics module."""

from .metrics import (
    # Tracking functions
    track_request,
    track_db_query,
    track_claude_call,
    track_moderation,
    update_pool_metrics,
    update_uptime,

    # Direct metric access
    http_requests_total,
    http_request_duration_seconds,
    claude_api_calls_total,
    circuit_breaker_trips_total,
    fallback_activations_total,
    pending_actions_total,
    active_mutes_total,
    active_bans_total,
    errors_total,
    timeouts_total,
)

__all__ = [
    'track_request',
    'track_db_query',
    'track_claude_call',
    'track_moderation',
    'update_pool_metrics',
    'update_uptime',
    'http_requests_total',
    'http_request_duration_seconds',
    'claude_api_calls_total',
    'circuit_breaker_trips_total',
    'fallback_activations_total',
    'pending_actions_total',
    'active_mutes_total',
    'active_bans_total',
    'errors_total',
    'timeouts_total',
]
