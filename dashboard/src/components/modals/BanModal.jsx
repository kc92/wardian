/**
 * Ban Modal Component
 * Form to ban a player with reason, duration, and type selection
 */

import { useState, useEffect } from 'react';
import { playerAPI, serverAPI } from '../../api/client';
import useStore from '../../store/useStore';

const BanModal = ({ isOpen, onClose, playerUuid, playerName, onSuccess }) => {
  // Get servers from store
  const servers = useStore((state) => state.servers);
  const setServers = useStore((state) => state.setServers);

  // Form state
  const [formData, setFormData] = useState({
    reason: '',
    duration: '1d',
    ban_type: 'player',
    ip_address: '',
    server_id: null,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Fetch servers when modal opens
  useEffect(() => {
    if (isOpen && (!servers || servers.length === 0)) {
      fetchServers();
    }
  }, [isOpen]);

  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape' && isOpen) onClose();
    };
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  const fetchServers = async () => {
    try {
      const response = await serverAPI.listServers();
      setServers(response.data.servers || response.data);
    } catch (err) {
      console.error('Failed to fetch servers:', err);
    }
  };

  const handleChange = (field, value) => {
    setFormData({ ...formData, [field]: value });
    setError(null); // Clear error on change
  };

  const validate = () => {
    if (!formData.reason || formData.reason.trim().length === 0) {
      setError('Reason is required');
      return false;
    }
    if (formData.reason.length > 500) {
      setError('Reason must be 500 characters or less');
      return false;
    }
    if ((formData.ban_type === 'ip' || formData.ban_type === 'both') && !formData.ip_address) {
      setError('IP address is required for IP bans');
      return false;
    }
    return true;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!validate()) return;

    try {
      setLoading(true);
      setError(null);

      const banData = {
        reason: formData.reason.trim(),
        duration: formData.duration,
        ban_type: formData.ban_type,
      };

      // Add optional fields
      if (formData.ban_type === 'ip' || formData.ban_type === 'both') {
        banData.ip_address = formData.ip_address;
      }
      if (formData.server_id) {
        banData.server_id = formData.server_id;
      }

      await playerAPI.banPlayer(playerUuid, banData);

      // Success
      if (onSuccess) {
        onSuccess('Player banned successfully');
      }
      onClose();
    } catch (error) {
      console.error('Failed to ban player:', error);
      setError(error.response?.data?.detail || 'Failed to ban player. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50"
      onClick={onClose}
    >
      <div
        className="relative top-10 mx-auto p-6 border w-full max-w-2xl shadow-lg rounded-lg bg-white"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-bold text-gray-900">Ban Player</h3>
          <button
            onClick={onClose}
            aria-label="Close modal"
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Player Info */}
        <div className="mb-6 p-3 bg-gray-50 rounded-lg">
          <p className="text-sm text-gray-600">
            Banning player: <span className="font-medium text-gray-900">{playerName}</span>
          </p>
          <p className="text-xs text-gray-500 font-mono mt-1">{playerUuid}</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Reason */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Reason <span className="text-red-500">*</span>
            </label>
            <textarea
              className="input w-full"
              rows="4"
              placeholder="Enter reason for ban (e.g., Repeated harassment, Hate speech, etc.)"
              value={formData.reason}
              onChange={(e) => handleChange('reason', e.target.value)}
              maxLength={500}
              required
            />
            <p className="text-xs text-gray-500 mt-1">
              {formData.reason.length}/500 characters
            </p>
          </div>

          {/* Duration */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Ban Duration <span className="text-red-500">*</span>
            </label>
            <select
              className="input w-full"
              value={formData.duration}
              onChange={(e) => handleChange('duration', e.target.value)}
              required
            >
              <option value="1h">1 Hour</option>
              <option value="6h">6 Hours</option>
              <option value="1d">1 Day</option>
              <option value="7d">7 Days (1 Week)</option>
              <option value="30d">30 Days (1 Month)</option>
              <option value="permanent">Permanent</option>
            </select>
            <p className="text-xs text-gray-500 mt-1">
              Choose how long the ban should last
            </p>
          </div>

          {/* Ban Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Ban Type <span className="text-red-500">*</span>
            </label>
            <div className="space-y-2">
              <label className="flex items-center">
                <input
                  type="radio"
                  name="ban_type"
                  value="player"
                  checked={formData.ban_type === 'player'}
                  onChange={(e) => handleChange('ban_type', e.target.value)}
                  className="mr-2"
                />
                <span className="text-sm text-gray-700">
                  Player Only - Ban this player account
                </span>
              </label>
              <label className="flex items-center">
                <input
                  type="radio"
                  name="ban_type"
                  value="ip"
                  checked={formData.ban_type === 'ip'}
                  onChange={(e) => handleChange('ban_type', e.target.value)}
                  className="mr-2"
                />
                <span className="text-sm text-gray-700">
                  IP Only - Ban this IP address (for ban evasion)
                </span>
              </label>
              <label className="flex items-center">
                <input
                  type="radio"
                  name="ban_type"
                  value="both"
                  checked={formData.ban_type === 'both'}
                  onChange={(e) => handleChange('ban_type', e.target.value)}
                  className="mr-2"
                />
                <span className="text-sm text-gray-700">
                  Both - Ban player account and IP address
                </span>
              </label>
            </div>
          </div>

          {/* IP Address (conditional) */}
          {(formData.ban_type === 'ip' || formData.ban_type === 'both') && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                IP Address <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                className="input w-full"
                placeholder="e.g., 192.168.1.1"
                value={formData.ip_address}
                onChange={(e) => handleChange('ip_address', e.target.value)}
                required
              />
              <p className="text-xs text-gray-500 mt-1">
                Enter the player's IP address to ban
              </p>
            </div>
          )}

          {/* Server ID (optional) */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Server (Optional)
            </label>
            <select
              className="input w-full"
              value={formData.server_id || ''}
              onChange={(e) => handleChange('server_id', e.target.value || null)}
            >
              <option value="">All Servers</option>
              {servers && servers.map((server) => (
                <option key={server.id} value={server.id}>
                  {server.name} ({server.game_type || 'minecraft'})
                </option>
              ))}
            </select>
            <p className="text-xs text-gray-500 mt-1">
              Leave as "All Servers" to ban across all your servers
            </p>
          </div>

          {/* Error Message */}
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-800 px-4 py-3 rounded-lg">
              {error}
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex gap-3 pt-2">
            <button
              type="submit"
              disabled={loading}
              className="flex-1 btn bg-red-600 text-white hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
            >
              {loading ? (
                <>
                  <svg className="animate-spin -ml-1 mr-2 h-4 w-4" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Banning...
                </>
              ) : 'Ban Player'}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="flex-1 btn btn-secondary"
              disabled={loading}
            >
              Cancel
            </button>
          </div>
        </form>

        {/* Warning Note */}
        <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
          <p className="text-xs text-yellow-800">
            <strong>Note:</strong> The player will be immediately kicked from the server and will not be able to rejoin until the ban expires or is manually removed.
          </p>
        </div>
      </div>
    </div>
  );
};

export default BanModal;
