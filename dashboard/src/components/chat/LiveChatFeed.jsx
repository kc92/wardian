/**
 * LiveChatFeed Component
 *
 * Real-time chat feed showing messages from connected servers
 * with moderation status and quick action buttons.
 */

import { useState, useEffect, useRef, useCallback } from 'react';
import { useChatStream, ConnectionState } from '../../hooks/useWebSocket';
import { useExecuteAction } from '../../hooks/useActions';

// Action colors and icons
const ACTION_STYLES = {
  allow: { color: 'text-green-400', bg: 'bg-green-500/10', label: 'Allowed' },
  flag: { color: 'text-yellow-400', bg: 'bg-yellow-500/10', label: 'Flagged' },
  block: { color: 'text-red-400', bg: 'bg-red-500/10', label: 'Blocked' },
  mute: { color: 'text-orange-400', bg: 'bg-orange-500/10', label: 'Muted' },
  kick: { color: 'text-red-400', bg: 'bg-red-500/10', label: 'Kicked' },
  ban: { color: 'text-red-500', bg: 'bg-red-500/10', label: 'Banned' },
};

// Severity colors
const SEVERITY_COLORS = {
  none: 'text-gray-400',
  low: 'text-green-400',
  medium: 'text-yellow-400',
  high: 'text-orange-400',
  critical: 'text-red-400',
};

/**
 * Single chat message item
 */
function ChatMessage({ message, onQuickAction }) {
  const actionStyle = ACTION_STYLES[message.action] || ACTION_STYLES.allow;
  const severityColor = SEVERITY_COLORS[message.severity] || SEVERITY_COLORS.none;

  return (
    <div className={`p-3 rounded-lg border border-gray-700 ${actionStyle.bg} mb-2`}>
      <div className="flex items-center justify-between">
        {/* Player info */}
        <div className="flex items-center gap-2">
          <img
            src={`https://mc-heads.net/avatar/${message.player_uuid}/24`}
            alt={message.player_name}
            className="w-6 h-6 rounded"
          />
          <span className="font-medium text-white">{message.player_name}</span>
          <span className="text-xs text-gray-500">
            {new Date(message.timestamp).toLocaleTimeString()}
          </span>
        </div>

        {/* Action badge */}
        <div className="flex items-center gap-2">
          <span className={`text-xs px-2 py-0.5 rounded ${actionStyle.color} ${actionStyle.bg}`}>
            {actionStyle.label}
          </span>
          {message.severity && message.severity !== 'none' && (
            <span className={`text-xs ${severityColor}`}>
              {message.severity.toUpperCase()}
            </span>
          )}
        </div>
      </div>

      {/* Message content */}
      <div className="mt-2">
        <p className="text-gray-300">{message.message}</p>
      </div>

      {/* Moderation info (if flagged) */}
      {message.action !== 'allow' && message.reasoning && (
        <div className="mt-2 text-xs text-gray-500 border-t border-gray-700 pt-2">
          <span className="text-gray-400">Reason:</span> {message.reasoning}
          {message.category && (
            <span className="ml-2">
              <span className="text-gray-400">Category:</span> {message.category}
            </span>
          )}
        </div>
      )}

      {/* Quick actions */}
      {onQuickAction && (
        <div className="mt-2 flex gap-2 pt-2 border-t border-gray-700">
          <button
            onClick={() => onQuickAction('warn', message)}
            className="text-xs px-2 py-1 rounded bg-yellow-600/20 text-yellow-400 hover:bg-yellow-600/30"
          >
            Warn
          </button>
          <button
            onClick={() => onQuickAction('mute', message)}
            className="text-xs px-2 py-1 rounded bg-orange-600/20 text-orange-400 hover:bg-orange-600/30"
          >
            Mute
          </button>
          <button
            onClick={() => onQuickAction('kick', message)}
            className="text-xs px-2 py-1 rounded bg-red-600/20 text-red-400 hover:bg-red-600/30"
          >
            Kick
          </button>
          <button
            onClick={() => onQuickAction('ban', message)}
            className="text-xs px-2 py-1 rounded bg-red-700/20 text-red-500 hover:bg-red-700/30"
          >
            Ban
          </button>
        </div>
      )}
    </div>
  );
}

/**
 * Connection status indicator
 */
function ConnectionStatus({ state, error }) {
  const statusConfig = {
    [ConnectionState.CONNECTED]: { color: 'bg-green-500', label: 'Connected', pulse: false },
    [ConnectionState.CONNECTING]: { color: 'bg-yellow-500', label: 'Connecting...', pulse: true },
    [ConnectionState.RECONNECTING]: { color: 'bg-yellow-500', label: 'Reconnecting...', pulse: true },
    [ConnectionState.DISCONNECTED]: { color: 'bg-gray-500', label: 'Disconnected', pulse: false },
    [ConnectionState.ERROR]: { color: 'bg-red-500', label: 'Error', pulse: false },
  };

  const config = statusConfig[state] || statusConfig[ConnectionState.DISCONNECTED];

  return (
    <div className="flex items-center gap-2 text-sm">
      <span className={`relative flex h-2 w-2`}>
        {config.pulse && (
          <span className={`animate-ping absolute inline-flex h-full w-full rounded-full ${config.color} opacity-75`}></span>
        )}
        <span className={`relative inline-flex rounded-full h-2 w-2 ${config.color}`}></span>
      </span>
      <span className="text-gray-400">{config.label}</span>
      {error && <span className="text-red-400 text-xs">({error})</span>}
    </div>
  );
}

/**
 * LiveChatFeed - Main component
 */
export default function LiveChatFeed({
  serverId,
  maxMessages = 50,
  showQuickActions = true,
  onQuickAction,
  className = '',
}) {
  const [messages, setMessages] = useState([]);
  const chatContainerRef = useRef(null);
  const { warnPlayer, mutePlayer, kickPlayer, banPlayer } = useExecuteAction();

  // Handle incoming chat messages
  const handleChatMessage = useCallback((data) => {
    const newMessage = {
      id: `${data.player_uuid}-${data.timestamp}`,
      player_uuid: data.player_uuid,
      player_name: data.player_name,
      message: data.message,
      timestamp: data.timestamp,
      server_id: data.server_id,
    };

    setMessages(prev => [...prev.slice(-(maxMessages - 1)), newMessage]);
  }, [maxMessages]);

  // Handle moderation results (update existing messages)
  const handleModerationResult = useCallback((data) => {
    setMessages(prev => prev.map(msg => {
      if (msg.player_uuid === data.player_uuid &&
          msg.message === data.message) {
        return {
          ...msg,
          action: data.action,
          severity: data.severity,
          category: data.category,
          confidence: data.confidence,
          reasoning: data.reasoning,
          needs_review: data.needs_review,
        };
      }
      return msg;
    }));
  }, []);

  // WebSocket connection
  const {
    connectionState,
    error: wsError,
    connect,
    disconnect,
  } = useChatStream(serverId, {
    onChatMessage: handleChatMessage,
    onModerationResult: handleModerationResult,
    autoConnect: !!serverId,
  });

  // Auto-scroll to bottom
  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [messages]);

  // Handle quick action
  const handleQuickAction = useCallback(async (action, message) => {
    if (onQuickAction) {
      // Custom handler provided
      onQuickAction(action, message);
      return;
    }

    // Default quick action behavior
    const reason = `Quick action from chat feed: ${message.message.substring(0, 50)}`;

    switch (action) {
      case 'warn':
        await warnPlayer(message.player_uuid, message.player_name, reason, serverId);
        break;
      case 'mute':
        await mutePlayer(message.player_uuid, message.player_name, reason, '1h', serverId);
        break;
      case 'kick':
        await kickPlayer(message.player_uuid, message.player_name, reason, serverId);
        break;
      case 'ban':
        await banPlayer(message.player_uuid, message.player_name, reason, '1d', serverId);
        break;
    }
  }, [onQuickAction, serverId, warnPlayer, mutePlayer, kickPlayer, banPlayer]);

  return (
    <div className={`flex flex-col bg-gray-800 rounded-lg ${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between p-3 border-b border-gray-700">
        <div className="flex items-center gap-2">
          <h3 className="text-white font-medium">Live Chat</h3>
          <span className="text-xs text-gray-500">({messages.length} messages)</span>
        </div>
        <ConnectionStatus state={connectionState} error={wsError} />
      </div>

      {/* Chat messages */}
      <div
        ref={chatContainerRef}
        className="flex-1 overflow-y-auto p-3 space-y-2"
        style={{ maxHeight: '400px' }}
      >
        {messages.length === 0 ? (
          <div className="text-center text-gray-500 py-8">
            <p>No messages yet</p>
            <p className="text-xs mt-1">
              {connectionState === ConnectionState.CONNECTED
                ? 'Waiting for chat activity...'
                : 'Connect to see live chat'}
            </p>
          </div>
        ) : (
          messages.map((msg) => (
            <ChatMessage
              key={msg.id}
              message={msg}
              onQuickAction={showQuickActions ? handleQuickAction : null}
            />
          ))
        )}
      </div>

      {/* Footer with controls */}
      <div className="flex items-center justify-between p-2 border-t border-gray-700">
        <button
          onClick={() => setMessages([])}
          className="text-xs text-gray-500 hover:text-gray-300"
        >
          Clear
        </button>
        {connectionState === ConnectionState.DISCONNECTED && (
          <button
            onClick={connect}
            className="text-xs px-3 py-1 rounded bg-emerald-600 text-white hover:bg-emerald-500"
          >
            Connect
          </button>
        )}
        {connectionState === ConnectionState.CONNECTED && (
          <button
            onClick={disconnect}
            className="text-xs px-3 py-1 rounded bg-gray-600 text-white hover:bg-gray-500"
          >
            Disconnect
          </button>
        )}
      </div>
    </div>
  );
}
