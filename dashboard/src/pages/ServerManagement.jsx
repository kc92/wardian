/**
 * Server Management Page
 * Full CRUD interface for managing user's game servers
 * Enhanced with real-time plugin status monitoring
 */

import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { serverAPI } from '../api/client';
import useStore from '../store/useStore';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import GameIcon from '../components/servers/GameIcon';
import GameBadge from '../components/servers/GameBadge';
import { formatDistanceToNow } from 'date-fns';

const ServerManagement = () => {
  const navigate = useNavigate();
  const { servers, setServers, addServer, updateServer, removeServer } = useStore();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingServer, setEditingServer] = useState(null);
  const [formData, setFormData] = useState({
    name: '',
    game_type: 'minecraft',
    server_identifier: '',
    ip_address: '',
  });
  const [ipError, setIpError] = useState('');

  const validateIpAddress = (value) => {
    if (!value) return true; // Optional field

    // IP address pattern (IPv4)
    const ipPattern = /^(\d{1,3}\.){3}\d{1,3}$/;
    // Domain pattern
    const domainPattern = /^[a-zA-Z0-9][a-zA-Z0-9-]*(\.[a-zA-Z0-9][a-zA-Z0-9-]*)*\.[a-zA-Z]{2,}$/;
    // Localhost
    const localhostPattern = /^localhost(:\d+)?$/;

    if (ipPattern.test(value)) {
      // Validate IP octets are 0-255
      const octets = value.split('.');
      return octets.every(octet => parseInt(octet) >= 0 && parseInt(octet) <= 255);
    }

    return domainPattern.test(value) || localhostPattern.test(value);
  };

  useEffect(() => {
    fetchServers();

    // Auto-refresh server status every 30 seconds
    const interval = setInterval(() => {
      fetchServers();
    }, 30000);

    return () => clearInterval(interval);
  }, []);

  const fetchServers = async () => {
    try {
      setLoading(true);
      const response = await serverAPI.listServers();
      setServers(response.data);
      setError(null);
    } catch (err) {
      console.error('Failed to fetch servers:', err);
      setError(err.response?.data?.detail || 'Failed to load servers');
    } finally {
      setLoading(false);
    }
  };

  const handleAddServer = async (e) => {
    e.preventDefault();

    if (formData.ip_address && !validateIpAddress(formData.ip_address)) {
      setIpError('Please enter a valid IP address (e.g., 192.168.1.100) or domain (e.g., play.example.com)');
      return;
    }
    setIpError('');

    try {
      const response = await serverAPI.createServer(formData);
      addServer(response.data);
      setShowAddModal(false);
      resetForm();
      setSuccessMessage('Server created successfully!');
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (err) {
      console.error('Failed to create server:', err);
      setError(err.response?.data?.detail || 'Failed to create server');
    }
  };

  const handleUpdateServer = async (e) => {
    e.preventDefault();

    if (formData.ip_address && !validateIpAddress(formData.ip_address)) {
      setIpError('Please enter a valid IP address (e.g., 192.168.1.100) or domain (e.g., play.example.com)');
      return;
    }
    setIpError('');

    try {
      const response = await serverAPI.updateServer(editingServer.id, formData);
      updateServer(editingServer.id, response.data);
      setEditingServer(null);
      resetForm();
      setSuccessMessage('Server updated successfully!');
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (err) {
      console.error('Failed to update server:', err);
      setError(err.response?.data?.detail || 'Failed to update server');
    }
  };

  const handleDeleteServer = async (serverId) => {
    if (!confirm('Are you sure you want to delete this server? This action cannot be undone.')) {
      return;
    }
    try {
      await serverAPI.deleteServer(serverId);
      removeServer(serverId);
      setSuccessMessage('Server deleted successfully!');
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (err) {
      console.error('Failed to delete server:', err);
      setError(err.response?.data?.detail || 'Failed to delete server');
    }
  };

  const startEdit = (server) => {
    setEditingServer(server);
    setFormData({
      name: server.name,
      game_type: server.game_type,
      server_identifier: server.server_identifier || '',
      ip_address: server.ip_address || '',
    });
  };

  const resetForm = () => {
    setFormData({
      name: '',
      game_type: 'minecraft',
      server_identifier: '',
      ip_address: '',
    });
    setIpError('');
  };

  const closeModals = () => {
    setShowAddModal(false);
    setEditingServer(null);
    resetForm();
  };

  const navigateToPreFilter = (serverId) => {
    navigate(`/servers/${serverId}/prefilter`);
  };

  const getConnectionHealth = (server) => {
    if (!server.last_ping) {
      return {
        status: 'never_connected',
        label: 'Never Connected',
        color: 'gray',
        dotColor: 'bg-gray-400',
        badgeColor: 'bg-gray-100 text-gray-800'
      };
    }

    const lastPingDate = new Date(server.last_ping);
    const minutesSinceLastPing = (Date.now() - lastPingDate.getTime()) / 1000 / 60;

    if (minutesSinceLastPing < 2) {
      return {
        status: 'excellent',
        label: 'Online - Excellent',
        color: 'green',
        dotColor: 'bg-green-500 animate-pulse',
        badgeColor: 'bg-green-100 text-green-800'
      };
    } else if (minutesSinceLastPing < 5) {
      return {
        status: 'good',
        label: 'Online - Good',
        color: 'green',
        dotColor: 'bg-green-500',
        badgeColor: 'bg-green-100 text-green-800'
      };
    } else if (minutesSinceLastPing < 15) {
      return {
        status: 'degraded',
        label: 'Degraded',
        color: 'yellow',
        dotColor: 'bg-yellow-500',
        badgeColor: 'bg-yellow-100 text-yellow-800'
      };
    } else {
      return {
        status: 'offline',
        label: 'Offline',
        color: 'red',
        dotColor: 'bg-red-500',
        badgeColor: 'bg-red-100 text-red-800'
      };
    }
  };

  const formatLastPing = (lastPing) => {
    if (!lastPing) return 'Never';
    try {
      return formatDistanceToNow(new Date(lastPing), { addSuffix: true });
    } catch {
      return 'Invalid date';
    }
  };

  const gameTypes = [
    { value: 'minecraft', label: 'Minecraft' },
    { value: 'rust', label: 'Rust' },
    { value: 'gmod', label: "Garry's Mod" },
    { value: 'fivem', label: 'FiveM' },
    { value: 'discord', label: 'Discord' },
    { value: 'zomboid', label: 'Project Zomboid' },
  ];

  if (loading) {
    return <LoadingSpinner fullScreen />;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Manage Servers</h1>
          <p className="mt-2 text-gray-600">Configure and manage your game servers</p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="btn btn-primary flex items-center gap-2"
        >
          <span>➕</span>
          Add Server
        </button>
      </div>

      {/* Success Message */}
      {successMessage && (
        <div className="mb-4 bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-lg flex items-center">
          <svg className="h-5 w-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
          </svg>
          {successMessage}
        </div>
      )}

      {/* Error State */}
      {error && (
        <div className="mb-4 bg-red-50 border border-red-200 text-red-800 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}

      {/* Server Cards Grid */}
      {servers.length === 0 ? (
        <Card>
          <div className="text-center py-12">
            <div className="text-6xl mb-4">🎮</div>
            <h3 className="text-xl font-medium text-gray-900 mb-2">No servers configured</h3>
            <p className="text-gray-600 mb-4">Get started by adding your first game server</p>
            <button
              onClick={() => setShowAddModal(true)}
              className="btn btn-primary"
            >
              Add Your First Server
            </button>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {servers.map((server) => {
            const health = getConnectionHealth(server);
            return (
              <Card key={server.id} className="relative">
                <div className="space-y-4">
                  {/* Header */}
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <GameIcon game={server.game_type} size="lg" />
                      <div>
                        <h3 className="text-lg font-bold text-gray-900">{server.name}</h3>
                        <GameBadge game={server.game_type} size="sm" showIcon={false} />
                      </div>
                    </div>
                    <div className={`w-3 h-3 rounded-full ${health.dotColor}`} title={health.label} />
                  </div>

                  {/* Connection Status */}
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-gray-700">Plugin Status:</span>
                      <span className={`px-2 py-1 text-xs font-medium rounded ${health.badgeColor}`}>
                        {health.label}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-600">Last Heartbeat:</span>
                      <span className="text-gray-900 font-medium">
                        {formatLastPing(server.last_ping)}
                      </span>
                    </div>
                  </div>

                  {/* Server Details */}
                  <div className="space-y-2 text-sm border-t border-gray-200 pt-3">
                    {server.ip_address && (
                      <div className="flex items-center justify-between">
                        <span className="text-gray-600">IP Address:</span>
                        <span className="font-mono text-gray-900 text-xs">{server.ip_address}</span>
                      </div>
                    )}
                    {server.server_identifier && (
                      <div className="flex items-center justify-between">
                        <span className="text-gray-600">Identifier:</span>
                        <span className="font-mono text-gray-900 text-xs">{server.server_identifier}</span>
                      </div>
                    )}
                  </div>

                  {/* Connection Warning */}
                  {health.status === 'never_connected' && (
                    <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm">
                      <div className="flex items-start gap-2">
                        <span className="text-blue-600">ℹ️</span>
                        <div className="text-blue-900">
                          <p className="font-medium mb-1">Plugin Not Connected</p>
                          <p className="text-xs text-blue-700">
                            Install the plugin on your server and configure it with your API key.
                          </p>
                        </div>
                      </div>
                    </div>
                  )}

                  {health.status === 'offline' && (
                    <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm">
                      <div className="flex items-start gap-2">
                        <span className="text-red-600">⚠️</span>
                        <div className="text-red-900">
                          <p className="font-medium mb-1">Plugin Offline</p>
                          <p className="text-xs text-red-700">
                            Last heartbeat was {formatLastPing(server.last_ping)}. Check if your server is running.
                          </p>
                        </div>
                      </div>
                    </div>
                  )}

                  {health.status === 'degraded' && (
                    <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3 text-sm">
                      <div className="flex items-start gap-2">
                        <span className="text-yellow-600">⚡</span>
                        <div className="text-yellow-900">
                          <p className="font-medium mb-1">Connection Degraded</p>
                          <p className="text-xs text-yellow-700">
                            Plugin heartbeat is delayed. Check your server's network connection.
                          </p>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Actions */}
                  <div className="grid grid-cols-2 gap-2 pt-4 border-t border-gray-200">
                    <button
                      onClick={() => navigateToPreFilter(server.id)}
                      className="btn btn-primary text-xs py-2"
                    >
                      ⚙️ Configure
                    </button>
                    <button
                      onClick={() => startEdit(server)}
                      className="btn btn-secondary text-xs py-2"
                    >
                      ✏️ Edit
                    </button>
                  </div>
                  <button
                    onClick={() => handleDeleteServer(server.id)}
                    className="btn bg-red-50 text-red-600 hover:bg-red-100 w-full text-xs py-2"
                  >
                    🗑️ Delete Server
                  </button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Add/Edit Server Modal */}
      {(showAddModal || editingServer) && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6">
              {/* Modal Header */}
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-gray-900">
                  {editingServer ? 'Edit Server' : 'Add New Server'}
                </h2>
                <button
                  onClick={closeModals}
                  className="text-gray-400 hover:text-gray-600 text-2xl"
                >
                  ✕
                </button>
              </div>

              {/* Form */}
              <form onSubmit={editingServer ? handleUpdateServer : handleAddServer} className="space-y-6">
                {/* Server Name */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Server Name *
                  </label>
                  <input
                    type="text"
                    required
                    className="input w-full"
                    placeholder="My Awesome Server"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  />
                  <p className="text-xs text-gray-500 mt-1">A friendly name to identify your server</p>
                </div>

                {/* Game Type */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Game Type *
                  </label>
                  <select
                    required
                    className="input w-full"
                    value={formData.game_type}
                    onChange={(e) => setFormData({ ...formData, game_type: e.target.value })}
                  >
                    {gameTypes.map((type) => (
                      <option key={type.value} value={type.value}>
                        {type.label}
                      </option>
                    ))}
                  </select>
                </div>

                {/* IP Address */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    IP Address / Domain
                  </label>
                  <input
                    type="text"
                    className={`input w-full ${ipError ? 'border-red-500' : ''}`}
                    placeholder="play.example.com or 192.168.1.100"
                    value={formData.ip_address}
                    onChange={(e) => {
                      setFormData({ ...formData, ip_address: e.target.value });
                      if (ipError) setIpError('');
                    }}
                  />
                  {ipError ? (
                    <p className="text-xs text-red-600 mt-1">{ipError}</p>
                  ) : (
                    <p className="text-xs text-gray-500 mt-1">Optional: The IP address or domain of your server</p>
                  )}
                </div>

                {/* Server Identifier */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Server Identifier
                  </label>
                  <input
                    type="text"
                    className="input w-full"
                    placeholder="server-1, lobby, survival"
                    value={formData.server_identifier}
                    onChange={(e) => setFormData({ ...formData, server_identifier: e.target.value })}
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Optional: A unique identifier for this server (used by the plugin)
                  </p>
                </div>

                {/* Info Box */}
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                  <div className="flex gap-3">
                    <span className="text-2xl">💡</span>
                    <div className="text-sm text-blue-900">
                      <p className="font-medium mb-1">Next Steps:</p>
                      <ul className="list-disc list-inside space-y-1 text-blue-800">
                        <li>After creating the server, download the plugin from the Download page</li>
                        <li>Install it on your {formData.game_type} server</li>
                        <li>The plugin will automatically connect using your API key</li>
                        <li>Configure the server identifier in the plugin config to match this server</li>
                      </ul>
                    </div>
                  </div>
                </div>

                {/* Form Actions */}
                <div className="flex gap-3 pt-4 border-t border-gray-200">
                  <button
                    type="button"
                    onClick={closeModals}
                    className="btn btn-secondary flex-1"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="btn btn-primary flex-1"
                  >
                    {editingServer ? 'Update Server' : 'Create Server'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ServerManagement;
