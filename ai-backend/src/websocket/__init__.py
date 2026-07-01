"""
WebSocket Module for Real-time Communication
Version: 1.0.0
Created: 2025-11-24

Provides real-time communication infrastructure for:
- Dashboard live chat monitoring
- Plugin action push notifications
- Server status updates
- Audit event streaming

Architecture:
- Redis pub/sub for multi-instance scaling
- JWT/API key authentication per connection type
- Automatic reconnection support
- Heartbeat mechanism for connection health
"""

from .connection_manager import ConnectionManager, get_connection_manager
from .events import EventType, publish_event, subscribe_to_events
from .action_pusher import push_action_to_plugin, get_plugin_status

__all__ = [
    'ConnectionManager',
    'get_connection_manager',
    'EventType',
    'publish_event',
    'subscribe_to_events',
    'push_action_to_plugin',
    'get_plugin_status',
]
