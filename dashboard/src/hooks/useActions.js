/**
 * Action Management Hooks
 *
 * Provides hooks for executing and managing player actions:
 * - useActions: List and manage pending actions
 * - useExecuteAction: Execute actions from dashboard
 * - usePluginStatus: Check plugin connection status
 */

import { useState, useEffect, useCallback } from 'react';
import { actionAPI } from '../api/client';
import { useDashboardStream, EventType } from './useWebSocket';

/**
 * Hook for listing and managing actions
 *
 * @param {Object} options - Configuration options
 * @returns {Object} - Actions data, loading state, and management functions
 */
export function useActions(options = {}) {
  const { autoRefresh = false, refreshInterval = 30000 } = options;

  const [actions, setActions] = useState([]);
  const [pagination, setPagination] = useState({
    page: 1,
    perPage: 50,
    total: 0,
    pages: 0,
  });
  const [filters, setFilters] = useState({
    status: null,
    actionType: null,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Subscribe to real-time action updates
  const handleActionUpdate = useCallback((data) => {
    setActions(prev => {
      const index = prev.findIndex(a => a.id === data.action_id);
      if (index >= 0) {
        // Update existing action
        const updated = [...prev];
        updated[index] = { ...updated[index], status: data.status };
        return updated;
      }
      return prev;
    });
  }, []);

  // WebSocket for real-time updates
  const { isConnected } = useDashboardStream({
    onActionUpdate: handleActionUpdate,
    autoConnect: autoRefresh,
  });

  // Fetch actions
  const fetchActions = useCallback(async (page = 1) => {
    setLoading(true);
    setError(null);

    try {
      const params = {
        page,
        per_page: pagination.perPage,
      };

      if (filters.status) params.status_filter = filters.status;
      if (filters.actionType) params.action_type = filters.actionType;

      const response = await actionAPI.listActions(params);

      if (response.data.success) {
        setActions(response.data.actions);
        setPagination({
          page: response.data.pagination.page,
          perPage: response.data.pagination.per_page,
          total: response.data.pagination.total,
          pages: response.data.pagination.pages,
        });
      }
    } catch (err) {
      console.error('Failed to fetch actions:', err);
      setError(err.response?.data?.detail || 'Failed to fetch actions');
    } finally {
      setLoading(false);
    }
  }, [filters, pagination.perPage]);

  // Cancel an action
  const cancelAction = useCallback(async (actionId) => {
    try {
      const response = await actionAPI.cancelAction(actionId);

      if (response.data.success) {
        // Update local state
        setActions(prev =>
          prev.map(a => a.id === actionId ? { ...a, status: 'failed', last_error: 'Canceled by user' } : a)
        );
        return { success: true };
      }
      return { success: false, error: 'Failed to cancel action' };
    } catch (err) {
      console.error('Failed to cancel action:', err);
      return { success: false, error: err.response?.data?.detail || 'Failed to cancel action' };
    }
  }, []);

  // Update filters
  const updateFilters = useCallback((newFilters) => {
    setFilters(prev => ({ ...prev, ...newFilters }));
  }, []);

  // Go to page
  const goToPage = useCallback((page) => {
    fetchActions(page);
  }, [fetchActions]);

  // Refresh
  const refresh = useCallback(() => {
    fetchActions(pagination.page);
  }, [fetchActions, pagination.page]);

  // Initial fetch
  useEffect(() => {
    fetchActions(1);
  }, [filters]); // Re-fetch when filters change

  // Auto-refresh interval (if not using WebSocket)
  useEffect(() => {
    if (autoRefresh && !isConnected && refreshInterval > 0) {
      const interval = setInterval(refresh, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [autoRefresh, isConnected, refreshInterval, refresh]);

  return {
    actions,
    pagination,
    filters,
    loading,
    error,
    isWebSocketConnected: isConnected,
    fetchActions,
    cancelAction,
    updateFilters,
    goToPage,
    refresh,
  };
}

/**
 * Hook for executing actions from dashboard
 *
 * @returns {Object} - Execute function, loading state, and result
 */
export function useExecuteAction() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastResult, setLastResult] = useState(null);

  const executeAction = useCallback(async ({
    actionType,
    playerUuid,
    playerName,
    reason,
    duration = null,
    serverId = null,
    actionParams = null,
  }) => {
    setLoading(true);
    setError(null);

    try {
      const response = await actionAPI.executeAction({
        action_type: actionType,
        player_uuid: playerUuid,
        player_name: playerName,
        reason,
        duration,
        server_id: serverId,
        action_params: actionParams,
      });

      setLastResult(response.data);
      return {
        success: true,
        actionId: response.data.action_id,
        pushedViaWebSocket: response.data.pushed_via_websocket,
        message: response.data.message,
      };
    } catch (err) {
      console.error('Failed to execute action:', err);
      const errorMsg = err.response?.data?.detail || 'Failed to execute action';
      setError(errorMsg);
      return { success: false, error: errorMsg };
    } finally {
      setLoading(false);
    }
  }, []);

  // Convenience methods for specific action types
  const banPlayer = useCallback((playerUuid, playerName, reason, duration, serverId) => {
    return executeAction({
      actionType: 'ban',
      playerUuid,
      playerName,
      reason,
      duration,
      serverId,
    });
  }, [executeAction]);

  const kickPlayer = useCallback((playerUuid, playerName, reason, serverId) => {
    return executeAction({
      actionType: 'kick',
      playerUuid,
      playerName,
      reason,
      serverId,
    });
  }, [executeAction]);

  const mutePlayer = useCallback((playerUuid, playerName, reason, duration, serverId) => {
    return executeAction({
      actionType: 'mute',
      playerUuid,
      playerName,
      reason,
      duration,
      serverId,
    });
  }, [executeAction]);

  const warnPlayer = useCallback((playerUuid, playerName, reason, serverId) => {
    return executeAction({
      actionType: 'warn',
      playerUuid,
      playerName,
      reason,
      serverId,
    });
  }, [executeAction]);

  return {
    executeAction,
    banPlayer,
    kickPlayer,
    mutePlayer,
    warnPlayer,
    loading,
    error,
    lastResult,
  };
}

/**
 * Hook for checking plugin connection status
 *
 * @param {Object} options - Configuration options
 * @returns {Object} - Plugin status data and refresh function
 */
export function usePluginStatus(options = {}) {
  const { autoRefresh = true, refreshInterval = 60000 } = options;

  const [servers, setServers] = useState([]);
  const [onlineCount, setOnlineCount] = useState(0);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastChecked, setLastChecked] = useState(null);

  const fetchStatus = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await actionAPI.getPluginStatus();

      if (response.data.success) {
        setServers(response.data.servers);
        setOnlineCount(response.data.online_count);
        setTotalCount(response.data.total_count);
        setLastChecked(new Date(response.data.checked_at));
      }
    } catch (err) {
      console.error('Failed to fetch plugin status:', err);
      setError(err.response?.data?.detail || 'Failed to fetch plugin status');
    } finally {
      setLoading(false);
    }
  }, []);

  // Check specific server status
  const checkServer = useCallback(async (serverIdentifier) => {
    try {
      const response = await actionAPI.getServerPluginStatus(serverIdentifier);
      return response.data;
    } catch (err) {
      console.error('Failed to check server status:', err);
      return { online: false, error: err.message };
    }
  }, []);

  // Initial fetch
  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  // Auto-refresh
  useEffect(() => {
    if (autoRefresh && refreshInterval > 0) {
      const interval = setInterval(fetchStatus, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [autoRefresh, refreshInterval, fetchStatus]);

  return {
    servers,
    onlineCount,
    totalCount,
    loading,
    error,
    lastChecked,
    refresh: fetchStatus,
    checkServer,
  };
}

export default useActions;
