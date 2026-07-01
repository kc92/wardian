/**
 * QuickActionModal Component
 *
 * Modal for executing quick moderation actions on players
 * from anywhere in the dashboard.
 */

import { useState, useEffect, useCallback } from 'react';
import { useExecuteAction, usePluginStatus } from '../../hooks/useActions';

// Action type configurations
const ACTION_CONFIGS = {
  warn: {
    title: 'Warn Player',
    description: 'Send a warning message to the player',
    icon: '⚠️',
    color: 'yellow',
    buttonClass: 'bg-yellow-600 hover:bg-yellow-500',
    requiresDuration: false,
  },
  mute: {
    title: 'Mute Player',
    description: 'Prevent the player from chatting',
    icon: '🔇',
    color: 'orange',
    buttonClass: 'bg-orange-600 hover:bg-orange-500',
    requiresDuration: true,
    defaultDuration: '1h',
  },
  kick: {
    title: 'Kick Player',
    description: 'Remove the player from the server',
    icon: '👢',
    color: 'red',
    buttonClass: 'bg-red-600 hover:bg-red-500',
    requiresDuration: false,
  },
  ban: {
    title: 'Ban Player',
    description: 'Permanently or temporarily ban the player',
    icon: '🚫',
    color: 'red',
    buttonClass: 'bg-red-700 hover:bg-red-600',
    requiresDuration: true,
    defaultDuration: 'permanent',
  },
};

// Duration options
const DURATION_OPTIONS = [
  { value: '1h', label: '1 Hour' },
  { value: '6h', label: '6 Hours' },
  { value: '1d', label: '1 Day' },
  { value: '7d', label: '7 Days' },
  { value: '30d', label: '30 Days' },
  { value: 'permanent', label: 'Permanent' },
];

/**
 * QuickActionModal - Main component
 */
export default function QuickActionModal({
  isOpen,
  onClose,
  actionType = 'warn',
  player,
  servers = [],
  defaultServerId = null,
  onSuccess,
  initialReason = '',
}) {
  const config = ACTION_CONFIGS[actionType];
  const { executeAction, loading, error, lastResult } = useExecuteAction();
  const { servers: pluginServers } = usePluginStatus();

  // Form state
  const [reason, setReason] = useState(initialReason);
  const [duration, setDuration] = useState(config?.defaultDuration || '1h');
  const [selectedServerId, setSelectedServerId] = useState(defaultServerId);
  const [submitted, setSubmitted] = useState(false);

  // Reset form when modal opens
  useEffect(() => {
    if (isOpen) {
      setReason(initialReason);
      setDuration(config?.defaultDuration || '1h');
      setSelectedServerId(defaultServerId);
      setSubmitted(false);
    }
  }, [isOpen, initialReason, config?.defaultDuration, defaultServerId]);

  // Merge server info with plugin status
  const serversWithStatus = servers.map(server => {
    const pluginServer = pluginServers.find(
      s => s.id === server.id || s.server_identifier === server.server_identifier
    );
    return {
      ...server,
      online: pluginServer?.online || false,
    };
  });

  // Handle submit
  const handleSubmit = useCallback(async (e) => {
    e.preventDefault();

    if (!reason.trim()) {
      return;
    }

    const result = await executeAction({
      actionType,
      playerUuid: player.uuid,
      playerName: player.name,
      reason: reason.trim(),
      duration: config.requiresDuration ? duration : null,
      serverId: selectedServerId,
    });

    setSubmitted(true);

    if (result.success) {
      onSuccess?.(result);
      // Close modal after short delay to show success
      setTimeout(() => {
        onClose();
      }, 1500);
    }
  }, [actionType, player, reason, duration, selectedServerId, config?.requiresDuration, executeAction, onSuccess, onClose]);

  if (!isOpen || !config) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-gray-800 rounded-lg shadow-xl w-full max-w-md mx-4 border border-gray-700">
        {/* Header */}
        <div className={`flex items-center gap-3 p-4 border-b border-gray-700 bg-${config.color}-600/10`}>
          <span className="text-2xl">{config.icon}</span>
          <div>
            <h2 className="text-lg font-semibold text-white">{config.title}</h2>
            <p className="text-sm text-gray-400">{config.description}</p>
          </div>
        </div>

        {/* Player info */}
        <div className="p-4 border-b border-gray-700 bg-gray-800/50">
          <div className="flex items-center gap-3">
            <img
              src={`https://mc-heads.net/avatar/${player.uuid}/48`}
              alt={player.name}
              className="w-12 h-12 rounded"
            />
            <div>
              <div className="text-white font-medium">{player.name}</div>
              <div className="text-xs text-gray-500 font-mono">{player.uuid}</div>
            </div>
          </div>
        </div>

        {/* Success message */}
        {submitted && lastResult?.success && (
          <div className="p-4 bg-green-500/10 border-b border-green-500/20">
            <div className="flex items-center gap-2 text-green-400">
              <span>✓</span>
              <span>{lastResult.message}</span>
            </div>
            {lastResult.pushedViaWebSocket && (
              <div className="text-xs text-green-400/70 mt-1">
                Action sent to plugin via WebSocket
              </div>
            )}
          </div>
        )}

        {/* Error message */}
        {error && (
          <div className="p-4 bg-red-500/10 border-b border-red-500/20">
            <div className="text-red-400">{error}</div>
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-4 space-y-4">
          {/* Server selector (if multiple servers) */}
          {servers.length > 1 && (
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1">
                Server
              </label>
              <select
                value={selectedServerId || ''}
                onChange={(e) => setSelectedServerId(e.target.value ? parseInt(e.target.value) : null)}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white"
              >
                <option value="">All Servers</option>
                {serversWithStatus.map((server) => (
                  <option key={server.id} value={server.id}>
                    {server.name} {server.online ? '(Online)' : '(Offline)'}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Reason */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">
              Reason <span className="text-red-400">*</span>
            </label>
            <textarea
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder={`Enter reason for ${actionType}...`}
              rows={3}
              required
              className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white resize-none"
            />
          </div>

          {/* Duration (for mute/ban) */}
          {config.requiresDuration && (
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1">
                Duration
              </label>
              <select
                value={duration}
                onChange={(e) => setDuration(e.target.value)}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white"
              >
                {DURATION_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 px-4 py-2 rounded bg-gray-700 text-white hover:bg-gray-600"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading || !reason.trim() || (submitted && lastResult?.success)}
              className={`flex-1 px-4 py-2 rounded text-white ${config.buttonClass} disabled:opacity-50`}
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="animate-spin h-4 w-4 border-2 border-white/30 border-t-white rounded-full"></span>
                  Executing...
                </span>
              ) : submitted && lastResult?.success ? (
                'Done!'
              ) : (
                `${config.title}`
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
