/**
 * WebSocket Hook for Real-Time Dashboard Communication
 *
 * Provides:
 * - Auto-reconnecting WebSocket connection
 * - JWT authentication
 * - Server subscription management
 * - Event callbacks for different message types
 * - Connection status tracking
 */

import { useState, useEffect, useRef, useCallback } from 'react';
import { authAPI } from '../api/client';

// WebSocket connection states
export const ConnectionState = {
  CONNECTING: 'connecting',
  CONNECTED: 'connected',
  DISCONNECTED: 'disconnected',
  RECONNECTING: 'reconnecting',
  ERROR: 'error',
};

// Event types from the server
export const EventType = {
  CHAT_MESSAGE: 'chat_message',
  MODERATION_RESULT: 'moderation_result',
  PLAYER_JOIN: 'player_join',
  PLAYER_LEAVE: 'player_leave',
  ACTION_CREATED: 'action_created',
  ACTION_UPDATE: 'action_update',
  ACTION_COMPLETED: 'action_completed',
  AUDIT_EVENT: 'audit_event',
  SERVER_STATUS: 'server_status',
  HEARTBEAT: 'heartbeat',
};

/**
 * Custom hook for WebSocket connection to dashboard endpoint
 *
 * @param {Object} options - Configuration options
 * @param {string} options.endpoint - WebSocket endpoint ('dashboard' or 'chat')
 * @param {number} options.serverId - Server ID for chat endpoint
 * @param {Function} options.onMessage - Callback for all messages
 * @param {Function} options.onChatMessage - Callback for chat messages
 * @param {Function} options.onModerationResult - Callback for moderation results
 * @param {Function} options.onActionUpdate - Callback for action updates
 * @param {Function} options.onAuditEvent - Callback for audit events
 * @param {boolean} options.autoConnect - Auto-connect on mount (default: true)
 * @param {number} options.reconnectInterval - Reconnect interval in ms (default: 5000)
 * @param {number} options.maxReconnectAttempts - Max reconnect attempts (default: 10)
 */
export function useWebSocket(options = {}) {
  const {
    endpoint = 'dashboard',
    serverId = null,
    onMessage,
    onChatMessage,
    onModerationResult,
    onActionUpdate,
    onAuditEvent,
    onPlayerJoin,
    onPlayerLeave,
    autoConnect = true,
    reconnectInterval = 5000,
    maxReconnectAttempts = 10,
  } = options;

  const [connectionState, setConnectionState] = useState(ConnectionState.DISCONNECTED);
  const [lastMessage, setLastMessage] = useState(null);
  const [messages, setMessages] = useState([]);
  const [error, setError] = useState(null);

  const wsRef = useRef(null);
  const reconnectAttempts = useRef(0);
  const reconnectTimeoutRef = useRef(null);
  const heartbeatIntervalRef = useRef(null);
  const mountedRef = useRef(true);

  // Build WebSocket URL
  const getWebSocketUrl = useCallback(() => {
    const token = authAPI.getToken();
    const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    const wsProtocol = baseUrl.startsWith('https') ? 'wss' : 'ws';
    const wsHost = baseUrl.replace(/^https?:\/\//, '');

    if (endpoint === 'chat' && serverId) {
      return `${wsProtocol}://${wsHost}/ws/chat/${serverId}?token=${token}`;
    }
    return `${wsProtocol}://${wsHost}/ws/dashboard?token=${token}`;
  }, [endpoint, serverId]);

  // Handle incoming messages
  const handleMessage = useCallback((event) => {
    try {
      const data = JSON.parse(event.data);

      // Update last message
      setLastMessage(data);

      // Add to messages array (keep last 100)
      setMessages(prev => [...prev.slice(-99), data]);

      // Call generic onMessage callback
      if (onMessage) {
        onMessage(data);
      }

      // Route to specific callbacks based on event type
      switch (data.type) {
        case EventType.CHAT_MESSAGE:
          if (onChatMessage) onChatMessage(data);
          break;
        case EventType.MODERATION_RESULT:
          if (onModerationResult) onModerationResult(data);
          break;
        case EventType.ACTION_CREATED:
        case EventType.ACTION_UPDATE:
        case EventType.ACTION_COMPLETED:
          if (onActionUpdate) onActionUpdate(data);
          break;
        case EventType.AUDIT_EVENT:
          if (onAuditEvent) onAuditEvent(data);
          break;
        case EventType.PLAYER_JOIN:
          if (onPlayerJoin) onPlayerJoin(data);
          break;
        case EventType.PLAYER_LEAVE:
          if (onPlayerLeave) onPlayerLeave(data);
          break;
        case EventType.HEARTBEAT:
          // Heartbeat acknowledgment - no action needed
          break;
        default:
          console.debug('Unknown WebSocket event type:', data.type);
      }
    } catch (err) {
      console.error('Error parsing WebSocket message:', err);
    }
  }, [onMessage, onChatMessage, onModerationResult, onActionUpdate, onAuditEvent, onPlayerJoin, onPlayerLeave]);

  // Send heartbeat to keep connection alive
  const sendHeartbeat = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'heartbeat' }));
    }
  }, []);

  // Connect to WebSocket
  const connect = useCallback(() => {
    const token = authAPI.getToken();
    if (!token) {
      setError('No authentication token available');
      return;
    }

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return; // Already connected
    }

    setConnectionState(ConnectionState.CONNECTING);
    setError(null);

    try {
      const url = getWebSocketUrl();
      wsRef.current = new WebSocket(url);

      wsRef.current.onopen = () => {
        if (!mountedRef.current) return;

        console.log('WebSocket connected');
        setConnectionState(ConnectionState.CONNECTED);
        setError(null);
        reconnectAttempts.current = 0;

        // Start heartbeat interval (every 30 seconds)
        heartbeatIntervalRef.current = setInterval(sendHeartbeat, 30000);
      };

      wsRef.current.onmessage = (event) => {
        if (!mountedRef.current) return;
        handleMessage(event);
      };

      wsRef.current.onerror = (event) => {
        if (!mountedRef.current) return;

        console.error('WebSocket error:', event);
        setError('WebSocket connection error');
        setConnectionState(ConnectionState.ERROR);
      };

      wsRef.current.onclose = (event) => {
        if (!mountedRef.current) return;

        console.log('WebSocket closed:', event.code, event.reason);
        setConnectionState(ConnectionState.DISCONNECTED);

        // Clear heartbeat
        if (heartbeatIntervalRef.current) {
          clearInterval(heartbeatIntervalRef.current);
          heartbeatIntervalRef.current = null;
        }

        // Attempt reconnect if not a normal closure
        if (event.code !== 1000 && event.code !== 4001) {
          attemptReconnect();
        }
      };
    } catch (err) {
      console.error('Error creating WebSocket:', err);
      setError(err.message);
      setConnectionState(ConnectionState.ERROR);
    }
  }, [getWebSocketUrl, handleMessage, sendHeartbeat]);

  // Attempt to reconnect
  const attemptReconnect = useCallback(() => {
    if (!mountedRef.current) return;

    if (reconnectAttempts.current >= maxReconnectAttempts) {
      setError(`Max reconnect attempts (${maxReconnectAttempts}) reached`);
      setConnectionState(ConnectionState.ERROR);
      return;
    }

    setConnectionState(ConnectionState.RECONNECTING);
    reconnectAttempts.current += 1;

    console.log(`Attempting reconnect ${reconnectAttempts.current}/${maxReconnectAttempts}...`);

    reconnectTimeoutRef.current = setTimeout(() => {
      if (mountedRef.current) {
        connect();
      }
    }, reconnectInterval);
  }, [connect, maxReconnectAttempts, reconnectInterval]);

  // Disconnect from WebSocket
  const disconnect = useCallback(() => {
    // Clear timeouts and intervals
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
    if (heartbeatIntervalRef.current) {
      clearInterval(heartbeatIntervalRef.current);
      heartbeatIntervalRef.current = null;
    }

    // Close WebSocket
    if (wsRef.current) {
      wsRef.current.close(1000, 'Client disconnect');
      wsRef.current = null;
    }

    setConnectionState(ConnectionState.DISCONNECTED);
  }, []);

  // Send a message through WebSocket
  const send = useCallback((data) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
      return true;
    }
    console.warn('WebSocket not connected, cannot send message');
    return false;
  }, []);

  // Subscribe to a specific server's events
  const subscribeToServer = useCallback((targetServerId) => {
    return send({
      type: 'subscribe_server',
      server_id: targetServerId,
    });
  }, [send]);

  // Clear messages
  const clearMessages = useCallback(() => {
    setMessages([]);
    setLastMessage(null);
  }, []);

  // Auto-connect on mount
  useEffect(() => {
    mountedRef.current = true;

    if (autoConnect && authAPI.isAuthenticated()) {
      connect();
    }

    return () => {
      mountedRef.current = false;
      disconnect();
    };
  }, [autoConnect, connect, disconnect]);

  // Reconnect when authentication changes
  useEffect(() => {
    if (authAPI.isAuthenticated() && connectionState === ConnectionState.DISCONNECTED && autoConnect) {
      connect();
    }
  }, [connectionState, autoConnect, connect]);

  return {
    // Connection state
    connectionState,
    isConnected: connectionState === ConnectionState.CONNECTED,
    isConnecting: connectionState === ConnectionState.CONNECTING,
    isReconnecting: connectionState === ConnectionState.RECONNECTING,
    error,

    // Messages
    lastMessage,
    messages,

    // Actions
    connect,
    disconnect,
    send,
    subscribeToServer,
    clearMessages,
  };
}

/**
 * Hook specifically for chat stream from a server
 */
export function useChatStream(serverId, options = {}) {
  return useWebSocket({
    endpoint: 'chat',
    serverId,
    ...options,
  });
}

/**
 * Hook specifically for dashboard-wide notifications
 */
export function useDashboardStream(options = {}) {
  return useWebSocket({
    endpoint: 'dashboard',
    ...options,
  });
}

export default useWebSocket;
