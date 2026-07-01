"""
WebSocket Connection Manager with Redis Pub/Sub
Version: 1.0.0
Created: 2025-11-24

Manages WebSocket connections for multiple client types:
- Dashboard clients (JWT authenticated)
- Plugin clients (API key authenticated)

Features:
- Redis pub/sub for multi-instance scaling
- Connection registry by server_id and user_id
- Heartbeat mechanism for connection health
- Automatic cleanup of stale connections
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Set, Optional, Any, List
from fastapi import WebSocket, WebSocketDisconnect
import redis.asyncio as redis

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections with Redis pub/sub for scaling.

    Supports three connection types:
    - Dashboard users (by user_id)
    - Server chat streams (by server_id)
    - Plugin connections (by server_identifier)
    """

    def __init__(self, redis_url: Optional[str] = None):
        """
        Initialize connection manager.

        Args:
            redis_url: Redis connection URL (defaults to environment variable)
        """
        import os
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0")

        # Connection registries
        self._dashboard_connections: Dict[int, Set[WebSocket]] = {}  # user_id -> connections
        self._server_connections: Dict[int, Set[WebSocket]] = {}  # server_id -> connections
        self._plugin_connections: Dict[str, WebSocket] = {}  # server_identifier -> connection

        # Connection metadata
        self._connection_info: Dict[WebSocket, Dict[str, Any]] = {}

        # Redis clients
        self._redis: Optional[redis.Redis] = None
        self._pubsub: Optional[redis.client.PubSub] = None
        self._listener_task: Optional[asyncio.Task] = None

        # Health tracking
        self._last_heartbeat: Dict[WebSocket, datetime] = {}

        logger.info("ConnectionManager initialized")

    async def initialize(self):
        """Initialize Redis connection and start pub/sub listener."""
        try:
            self._redis = redis.from_url(self.redis_url, decode_responses=True)
            await self._redis.ping()

            self._pubsub = self._redis.pubsub()

            # Subscribe to broadcast channels
            await self._pubsub.subscribe(
                "wardian:broadcast:all",
                "wardian:broadcast:dashboard",
                "wardian:broadcast:plugins"
            )

            # Start listener task
            self._listener_task = asyncio.create_task(self._redis_listener())

            logger.info("WebSocket Redis pub/sub initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Redis for WebSocket: {e}")
            # Continue without Redis - single instance mode
            self._redis = None

    async def shutdown(self):
        """Gracefully shutdown connection manager."""
        if self._listener_task:
            self._listener_task.cancel()
            try:
                await self._listener_task
            except asyncio.CancelledError:
                pass

        if self._pubsub:
            await self._pubsub.unsubscribe()
            await self._pubsub.close()

        if self._redis:
            await self._redis.close()

        # Close all active connections
        for ws in list(self._connection_info.keys()):
            try:
                await ws.close()
            except Exception:
                pass

        logger.info("ConnectionManager shutdown complete")

    async def _redis_listener(self):
        """Listen for Redis pub/sub messages and broadcast to local connections."""
        try:
            async for message in self._pubsub.listen():
                if message["type"] == "message":
                    await self._handle_redis_message(message)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Redis listener error: {e}")

    async def _handle_redis_message(self, message: Dict[str, Any]):
        """Handle incoming Redis pub/sub message."""
        try:
            channel = message["channel"]
            data = json.loads(message["data"])

            if channel == "wardian:broadcast:all":
                await self._broadcast_to_all_local(data)
            elif channel == "wardian:broadcast:dashboard":
                await self._broadcast_to_dashboard_local(data)
            elif channel == "wardian:broadcast:plugins":
                await self._broadcast_to_plugins_local(data)
            elif channel.startswith("wardian:server:"):
                server_id = int(channel.split(":")[-1])
                await self._broadcast_to_server_local(server_id, data)
            elif channel.startswith("wardian:user:"):
                user_id = int(channel.split(":")[-1])
                await self._broadcast_to_user_local(user_id, data)
            elif channel.startswith("wardian:plugin:"):
                server_identifier = channel.split(":")[-1]
                await self._send_to_plugin_local(server_identifier, data)
        except Exception as e:
            logger.error(f"Error handling Redis message: {e}")

    # =========================================================================
    # CONNECTION MANAGEMENT
    # =========================================================================

    async def connect_dashboard(
        self,
        websocket: WebSocket,
        user_id: int,
        user_email: str
    ):
        """
        Register a dashboard user connection.

        Args:
            websocket: WebSocket connection
            user_id: User ID
            user_email: User email for logging
        """
        await websocket.accept()

        if user_id not in self._dashboard_connections:
            self._dashboard_connections[user_id] = set()
        self._dashboard_connections[user_id].add(websocket)

        self._connection_info[websocket] = {
            "type": "dashboard",
            "user_id": user_id,
            "user_email": user_email,
            "connected_at": datetime.utcnow().isoformat()
        }
        self._last_heartbeat[websocket] = datetime.utcnow()

        # Subscribe to user-specific channel in Redis
        if self._pubsub:
            await self._pubsub.subscribe(f"wardian:user:{user_id}")

        logger.info(f"Dashboard connected: user_id={user_id}, email={user_email}")

        # Send connection acknowledgment
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to Wardian real-time stream",
            "user_id": user_id
        })

    async def connect_server_chat(
        self,
        websocket: WebSocket,
        server_id: int,
        user_id: int
    ):
        """
        Register a server chat stream connection.

        Args:
            websocket: WebSocket connection
            server_id: Server ID to stream chat from
            user_id: User ID (for authorization)
        """
        await websocket.accept()

        if server_id not in self._server_connections:
            self._server_connections[server_id] = set()
        self._server_connections[server_id].add(websocket)

        self._connection_info[websocket] = {
            "type": "server_chat",
            "server_id": server_id,
            "user_id": user_id,
            "connected_at": datetime.utcnow().isoformat()
        }
        self._last_heartbeat[websocket] = datetime.utcnow()

        # Subscribe to server-specific channel in Redis
        if self._pubsub:
            await self._pubsub.subscribe(f"wardian:server:{server_id}")

        logger.info(f"Server chat connected: server_id={server_id}, user_id={user_id}")

        await websocket.send_json({
            "type": "connected",
            "message": "Connected to server chat stream",
            "server_id": server_id
        })

    async def connect_plugin(
        self,
        websocket: WebSocket,
        server_identifier: str,
        customer_id: int,
        api_key_prefix: str
    ):
        """
        Register a plugin connection.

        Args:
            websocket: WebSocket connection
            server_identifier: Unique server identifier from plugin
            customer_id: Customer ID
            api_key_prefix: API key prefix for logging
        """
        await websocket.accept()

        # Only one connection per server identifier
        if server_identifier in self._plugin_connections:
            old_ws = self._plugin_connections[server_identifier]
            await self._disconnect_websocket(old_ws)

        self._plugin_connections[server_identifier] = websocket

        self._connection_info[websocket] = {
            "type": "plugin",
            "server_identifier": server_identifier,
            "customer_id": customer_id,
            "api_key_prefix": api_key_prefix,
            "connected_at": datetime.utcnow().isoformat()
        }
        self._last_heartbeat[websocket] = datetime.utcnow()

        # Subscribe to plugin-specific channel in Redis
        if self._pubsub:
            await self._pubsub.subscribe(f"wardian:plugin:{server_identifier}")

        # Track plugin online status in Redis
        if self._redis:
            await self._redis.setex(
                f"wardian:plugin_status:{server_identifier}",
                60,  # 60 second TTL, renewed by heartbeat
                json.dumps({
                    "online": True,
                    "customer_id": customer_id,
                    "connected_at": datetime.utcnow().isoformat()
                })
            )

        logger.info(f"Plugin connected: {server_identifier} (customer={customer_id})")

        await websocket.send_json({
            "type": "connected",
            "message": "Connected to Wardian action stream",
            "server_identifier": server_identifier
        })

    async def disconnect(self, websocket: WebSocket):
        """
        Remove a connection from all registries.

        Args:
            websocket: WebSocket connection to remove
        """
        await self._disconnect_websocket(websocket)

    async def _disconnect_websocket(self, websocket: WebSocket):
        """Internal method to disconnect a websocket."""
        info = self._connection_info.get(websocket)
        if not info:
            return

        connection_type = info.get("type")

        if connection_type == "dashboard":
            user_id = info.get("user_id")
            if user_id in self._dashboard_connections:
                self._dashboard_connections[user_id].discard(websocket)
                if not self._dashboard_connections[user_id]:
                    del self._dashboard_connections[user_id]
                    if self._pubsub:
                        await self._pubsub.unsubscribe(f"wardian:user:{user_id}")

        elif connection_type == "server_chat":
            server_id = info.get("server_id")
            if server_id in self._server_connections:
                self._server_connections[server_id].discard(websocket)
                if not self._server_connections[server_id]:
                    del self._server_connections[server_id]
                    if self._pubsub:
                        await self._pubsub.unsubscribe(f"wardian:server:{server_id}")

        elif connection_type == "plugin":
            server_identifier = info.get("server_identifier")
            if server_identifier in self._plugin_connections:
                if self._plugin_connections[server_identifier] == websocket:
                    del self._plugin_connections[server_identifier]
                    if self._pubsub:
                        await self._pubsub.unsubscribe(f"wardian:plugin:{server_identifier}")
                    # Mark plugin as offline
                    if self._redis:
                        await self._redis.delete(f"wardian:plugin_status:{server_identifier}")

        del self._connection_info[websocket]
        self._last_heartbeat.pop(websocket, None)

        logger.info(f"Connection disconnected: type={connection_type}")

    # =========================================================================
    # BROADCASTING
    # =========================================================================

    async def broadcast_to_server(self, server_id: int, message: Dict[str, Any]):
        """
        Broadcast message to all connections watching a server.

        Args:
            server_id: Server ID
            message: Message to send
        """
        if self._redis:
            await self._redis.publish(
                f"wardian:server:{server_id}",
                json.dumps(message)
            )
        else:
            await self._broadcast_to_server_local(server_id, message)

    async def _broadcast_to_server_local(self, server_id: int, message: Dict[str, Any]):
        """Broadcast to local server connections."""
        if server_id not in self._server_connections:
            return

        dead_connections = []
        for ws in self._server_connections[server_id]:
            try:
                await ws.send_json(message)
            except Exception:
                dead_connections.append(ws)

        for ws in dead_connections:
            await self._disconnect_websocket(ws)

    async def broadcast_to_user(self, user_id: int, message: Dict[str, Any]):
        """
        Broadcast message to all connections for a user.

        Args:
            user_id: User ID
            message: Message to send
        """
        if self._redis:
            await self._redis.publish(
                f"wardian:user:{user_id}",
                json.dumps(message)
            )
        else:
            await self._broadcast_to_user_local(user_id, message)

    async def _broadcast_to_user_local(self, user_id: int, message: Dict[str, Any]):
        """Broadcast to local user connections."""
        if user_id not in self._dashboard_connections:
            return

        dead_connections = []
        for ws in self._dashboard_connections[user_id]:
            try:
                await ws.send_json(message)
            except Exception:
                dead_connections.append(ws)

        for ws in dead_connections:
            await self._disconnect_websocket(ws)

    async def send_to_plugin(self, server_identifier: str, message: Dict[str, Any]) -> bool:
        """
        Send message to a specific plugin.

        Args:
            server_identifier: Plugin server identifier
            message: Message to send

        Returns:
            bool: True if sent successfully
        """
        if self._redis:
            await self._redis.publish(
                f"wardian:plugin:{server_identifier}",
                json.dumps(message)
            )
            return True
        else:
            return await self._send_to_plugin_local(server_identifier, message)

    async def _send_to_plugin_local(self, server_identifier: str, message: Dict[str, Any]) -> bool:
        """Send to local plugin connection."""
        if server_identifier not in self._plugin_connections:
            return False

        ws = self._plugin_connections[server_identifier]
        try:
            await ws.send_json(message)
            return True
        except Exception:
            await self._disconnect_websocket(ws)
            return False

    async def _broadcast_to_all_local(self, message: Dict[str, Any]):
        """Broadcast to all local connections."""
        all_connections = list(self._connection_info.keys())
        dead_connections = []

        for ws in all_connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead_connections.append(ws)

        for ws in dead_connections:
            await self._disconnect_websocket(ws)

    async def _broadcast_to_dashboard_local(self, message: Dict[str, Any]):
        """Broadcast to all local dashboard connections."""
        for user_id in list(self._dashboard_connections.keys()):
            await self._broadcast_to_user_local(user_id, message)

    async def _broadcast_to_plugins_local(self, message: Dict[str, Any]):
        """Broadcast to all local plugin connections."""
        for server_identifier in list(self._plugin_connections.keys()):
            await self._send_to_plugin_local(server_identifier, message)

    # =========================================================================
    # HEARTBEAT & STATUS
    # =========================================================================

    async def heartbeat(self, websocket: WebSocket):
        """Update heartbeat timestamp for connection."""
        self._last_heartbeat[websocket] = datetime.utcnow()

        # Renew plugin status in Redis
        info = self._connection_info.get(websocket)
        if info and info.get("type") == "plugin" and self._redis:
            server_identifier = info.get("server_identifier")
            await self._redis.setex(
                f"wardian:plugin_status:{server_identifier}",
                60,
                json.dumps({
                    "online": True,
                    "customer_id": info.get("customer_id"),
                    "last_heartbeat": datetime.utcnow().isoformat()
                })
            )

    async def is_plugin_online(self, server_identifier: str) -> bool:
        """
        Check if a plugin is online.

        Args:
            server_identifier: Plugin server identifier

        Returns:
            bool: True if plugin is online
        """
        # Check local connections first
        if server_identifier in self._plugin_connections:
            return True

        # Check Redis for distributed deployments
        if self._redis:
            status = await self._redis.get(f"wardian:plugin_status:{server_identifier}")
            if status:
                data = json.loads(status)
                return data.get("online", False)

        return False

    def get_connection_stats(self) -> Dict[str, Any]:
        """Get current connection statistics."""
        return {
            "dashboard_users": len(self._dashboard_connections),
            "dashboard_connections": sum(len(conns) for conns in self._dashboard_connections.values()),
            "server_streams": len(self._server_connections),
            "server_connections": sum(len(conns) for conns in self._server_connections.values()),
            "plugin_connections": len(self._plugin_connections),
            "total_connections": len(self._connection_info),
            "redis_connected": self._redis is not None
        }

    def get_online_plugins(self) -> List[str]:
        """Get list of online plugin server identifiers."""
        return list(self._plugin_connections.keys())


# ============================================================================
# GLOBAL INSTANCE
# ============================================================================

_connection_manager: Optional[ConnectionManager] = None


async def get_connection_manager() -> ConnectionManager:
    """
    Get or create global connection manager instance.

    Returns:
        ConnectionManager: Global connection manager
    """
    global _connection_manager

    if _connection_manager is None:
        _connection_manager = ConnectionManager()
        await _connection_manager.initialize()

    return _connection_manager


async def shutdown_connection_manager():
    """Shutdown global connection manager."""
    global _connection_manager

    if _connection_manager:
        await _connection_manager.shutdown()
        _connection_manager = None
