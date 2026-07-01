/**
 * Logs Page
 * Filterable table of moderation logs
 */

import { useEffect, useState } from 'react';
import { dashboardAPI } from '../api/client';
import useStore from '../store/useStore';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import ServerSelector from '../components/servers/ServerSelector';
import GameBadge from '../components/servers/GameBadge';
import { format } from 'date-fns';

const Logs = () => {
  const {
    logsData,
    loading,
    logsFilters,
    selectedServerId,
    servers,
    setLogsData,
    setLoading,
    setLogsFilters
  } = useStore();
  const [localFilters, setLocalFilters] = useState(logsFilters);

  useEffect(() => {
    fetchLogs();
  }, [logsFilters, selectedServerId]);

  const fetchLogs = async () => {
    try {
      setLoading('logs', true);
      const params = { ...logsFilters };
      if (selectedServerId) {
        params.server_id = selectedServerId;
      }
      const response = await dashboardAPI.getRecentLogs(params);
      setLogsData(response.data);
    } catch (error) {
      console.error('Failed to fetch logs:', error);
    } finally {
      setLoading('logs', false);
    }
  };

  const handleFilterChange = (key, value) => {
    setLocalFilters({ ...localFilters, [key]: value });
  };

  const applyFilters = () => {
    setLogsFilters(localFilters);
  };

  const resetFilters = () => {
    const defaultFilters = { limit: 50, offset: 0, filter: 'all', player: null };
    setLocalFilters(defaultFilters);
    setLogsFilters(defaultFilters);
  };

  const actionColors = {
    warn: 'bg-yellow-100 text-yellow-800',
    mute: 'bg-orange-100 text-orange-800',
    kick: 'bg-red-100 text-red-800',
    ban: 'bg-red-200 text-red-900',
    none: 'bg-gray-100 text-gray-800',
  };

  // Get selected server for display
  const selectedServer = selectedServerId
    ? servers.find(s => s.id === selectedServerId)
    : null;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Moderation Logs</h1>
          <p className="mt-2 text-gray-600">
            View and filter moderation events
            {selectedServer && (
              <span className="ml-2 text-blue-600 font-medium">
                • Viewing: {selectedServer.name}
              </span>
            )}
            {!selectedServerId && servers.length > 0 && (
              <span className="ml-2 text-blue-600 font-medium">
                • Viewing: All Servers
              </span>
            )}
          </p>
        </div>
        <ServerSelector />
      </div>

      {/* Filters */}
      <Card title="Filters">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Action Filter</label>
            <select
              className="input"
              value={localFilters.filter}
              onChange={(e) => handleFilterChange('filter', e.target.value)}
            >
              <option value="all">All Actions</option>
              <option value="warn">Warnings</option>
              <option value="mute">Mutes</option>
              <option value="kick">Kicks</option>
              <option value="ban">Bans</option>
              <option value="none">No Action</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Results Per Page</label>
            <select
              className="input"
              value={localFilters.limit}
              onChange={(e) => handleFilterChange('limit', parseInt(e.target.value))}
            >
              <option value="25">25</option>
              <option value="50">50</option>
              <option value="100">100</option>
            </select>
          </div>

          <div className="md:col-span-2 flex items-end gap-2">
            <button onClick={applyFilters} className="btn btn-primary">
              Apply Filters
            </button>
            <button onClick={resetFilters} className="btn btn-secondary">
              Reset
            </button>
          </div>
        </div>
      </Card>

      {/* Logs Table */}
      <Card title={`Logs (${logsData?.total || 0} total)`}>
        {loading.logs ? (
          <LoadingSpinner />
        ) : logsData?.logs?.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th scope="col" className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Time</th>
                  {!selectedServerId && <th scope="col" className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Server</th>}
                  <th scope="col" className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Player</th>
                  <th scope="col" className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Message</th>
                  <th scope="col" className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Action</th>
                  <th scope="col" className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Confidence</th>
                  <th scope="col" className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Response Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {logsData.logs.map((log) => {
                  const logServer = log.server_id ? servers.find(s => s.id === log.server_id) : null;
                  return (
                    <tr key={log.id} className="table-row">
                      <td className="px-4 py-3 text-sm text-gray-900">
                        {format(new Date(log.timestamp), 'MMM d, HH:mm:ss')}
                      </td>
                      {!selectedServerId && (
                        <td className="px-4 py-3 text-sm">
                          {logServer ? (
                            <GameBadge game={logServer.game_type} size="sm" showIcon={true} showName={false} />
                          ) : (
                            <span className="text-xs text-gray-400">Unknown</span>
                          )}
                        </td>
                      )}
                      <td className="px-4 py-3 text-sm">
                        <div className="font-medium text-gray-900">{log.player_name}</div>
                        <div className="text-gray-500 text-xs">{log.player_uuid.substring(0, 8)}...</div>
                      </td>
                    <td className="px-4 py-3 text-sm text-gray-900 max-w-md truncate">{log.message}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-1 text-xs font-medium rounded ${actionColors[log.final_action] || actionColors.none}`}>
                        {log.final_action}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-900">
                      {log.ai_confidence ? `${(log.ai_confidence * 100).toFixed(0)}%` : '-'}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-900">{log.processing_time_ms || '-'} ms</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>

            {/* Pagination */}
            <div className="mt-4 flex items-center justify-between">
              <div className="text-sm text-gray-600">
                Showing {logsFilters.offset + 1} to {Math.min(logsFilters.offset + logsFilters.limit, logsData.total)} of {logsData.total}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setLogsFilters({ ...logsFilters, offset: Math.max(0, logsFilters.offset - logsFilters.limit) })}
                  disabled={logsFilters.offset === 0}
                  className="btn btn-secondary disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Previous
                </button>
                <button
                  onClick={() => setLogsFilters({ ...logsFilters, offset: logsFilters.offset + logsFilters.limit })}
                  disabled={logsFilters.offset + logsFilters.limit >= logsData.total}
                  className="btn btn-secondary disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div className="text-center py-12 text-gray-400">
            {logsFilters.filter !== 'all' || logsFilters.player || selectedServerId ? (
              <>
                <div className="text-4xl mb-3">🔍</div>
                <p>No logs match your filters</p>
                <button onClick={resetFilters} className="mt-3 text-sm text-blue-600 hover:underline">
                  Clear filters
                </button>
              </>
            ) : (
              <>
                <div className="text-4xl mb-3">📋</div>
                <p>No logs recorded yet</p>
                <p className="text-sm mt-2">Logs will appear here once your servers start sending moderation events</p>
              </>
            )}
          </div>
        )}
      </Card>
    </div>
  );
};

export default Logs;
