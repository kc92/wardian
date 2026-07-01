/**
 * Pending Actions Page
 *
 * Comprehensive view of all mod eration actions (ban, kick, mute, etc.)
 * Shows pending, executing, completed, and failed actions with full details.
 */

import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { actionAPI } from '../api/client';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import { format } from 'date-fns';

const Actions = () => {
  const navigate = useNavigate();

  // State
  const [actions, setActions] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, per_page: 50, total: 0, pages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const [cancelingId, setCancelingId] = useState(null);

  // Filter state
  const [statusFilter, setStatusFilter] = useState('all');
  const [actionTypeFilter, setActionTypeFilter] = useState('all');
  const [searchInput, setSearchInput] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    fetchActions();
  }, [pagination.page, statusFilter, actionTypeFilter]);

  const fetchActions = async () => {
    try {
      setLoading(true);
      setError(null);

      const params = {
        page: pagination.page,
        per_page: pagination.per_page,
      };

      if (statusFilter !== 'all') params.status_filter = statusFilter;
      if (actionTypeFilter !== 'all') params.action_type = actionTypeFilter;

      const response = await actionAPI.listActions(params);
      setActions(response.data.actions || []);
      setPagination(response.data.pagination || pagination);
    } catch (error) {
      console.error('Failed to fetch actions:', error);
      setError(error.response?.data?.detail || 'Failed to load actions');
    } finally {
      setLoading(false);
    }
  };

  const handleCancelAction = async (actionId, playerName) => {
    if (!confirm(`Are you sure you want to cancel this action for ${playerName}?`)) {
      return;
    }

    try {
      setCancelingId(actionId);
      await actionAPI.cancelAction(actionId);

      // Refresh the list
      await fetchActions();

      setSuccessMessage('Action canceled successfully!');
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (error) {
      console.error('Failed to cancel action:', error);
      setError(error.response?.data?.detail || 'Failed to cancel action');
    } finally {
      setCancelingId(null);
    }
  };

  const handleViewPlayer = (uuid) => {
    navigate(`/players/${uuid}`);
  };

  const handleSearch = () => {
    setSearchTerm(searchInput);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  const formatDateTime = (datetime) => {
    if (!datetime) return 'N/A';
    try {
      return format(new Date(datetime), 'MMM d, yyyy HH:mm');
    } catch {
      return 'Invalid date';
    }
  };

  const getStatusBadge = (status) => {
    const badges = {
      pending: 'bg-yellow-100 text-yellow-800',
      claimed: 'bg-blue-100 text-blue-800',
      executing: 'bg-purple-100 text-purple-800',
      completed: 'bg-green-100 text-green-800',
      failed: 'bg-red-100 text-red-800',
    };

    return (
      <span className={`px-2 py-1 text-xs font-medium rounded ${badges[status] || 'bg-gray-100 text-gray-800'}`}>
        {status}
      </span>
    );
  };

  const getActionIcon = (actionType) => {
    const icons = {
      ban: '🔨',
      unban: '🔓',
      kick: '👢',
      mute: '🔇',
      unmute: '🔊',
      warn: '⚠️',
    };
    return icons[actionType] || '📋';
  };

  const getPriorityBadge = (priority) => {
    if (priority <= 2) return <span className="text-red-600 font-bold">High</span>;
    if (priority <= 5) return <span className="text-orange-600 font-medium">Medium</span>;
    return <span className="text-gray-600">Low</span>;
  };

  // Filter actions by search term
  const filteredActions = actions.filter(action => {
    if (!searchTerm) return true;
    const term = searchTerm.toLowerCase();
    return (
      (action.player_name && action.player_name.toLowerCase().includes(term)) ||
      action.player_uuid.toLowerCase().includes(term) ||
      (action.reason && action.reason.toLowerCase().includes(term))
    );
  });

  // Stats calculations
  const stats = {
    total: pagination.total || 0,
    pending: actions.filter(a => a.status === 'pending').length,
    executing: actions.filter(a => a.status === 'executing' || a.status === 'claimed').length,
    completed: actions.filter(a => a.status === 'completed').length,
    failed: actions.filter(a => a.status === 'failed').length,
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Action Queue</h1>
        <p className="mt-2 text-gray-600">Monitor and manage moderation actions</p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <Card className="text-center">
          <div className="text-2xl font-bold text-gray-900">{stats.total}</div>
          <div className="text-sm text-gray-600">Total Actions</div>
        </Card>
        <Card className="text-center">
          <div className="text-2xl font-bold text-yellow-600">{stats.pending}</div>
          <div className="text-sm text-gray-600">Pending</div>
        </Card>
        <Card className="text-center">
          <div className="text-2xl font-bold text-purple-600">{stats.executing}</div>
          <div className="text-sm text-gray-600">Executing</div>
        </Card>
        <Card className="text-center">
          <div className="text-2xl font-bold text-green-600">{stats.completed}</div>
          <div className="text-sm text-gray-600">Completed</div>
        </Card>
        <Card className="text-center">
          <div className="text-2xl font-bold text-red-600">{stats.failed}</div>
          <div className="text-sm text-gray-600">Failed</div>
        </Card>
      </div>

      {/* Search and Filters */}
      <Card>
        <div className="space-y-4">
          {/* Search Bar */}
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Search by player name, UUID, or reason..."
              className="input flex-1"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              onKeyPress={handleKeyPress}
            />
            <button onClick={handleSearch} className="btn btn-primary">
              Search
            </button>
          </div>

          {/* Filters */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Status</label>
              <select
                className="input"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                <option value="all">All Statuses</option>
                <option value="pending">Pending</option>
                <option value="claimed">Claimed</option>
                <option value="executing">Executing</option>
                <option value="completed">Completed</option>
                <option value="failed">Failed</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Action Type</label>
              <select
                className="input"
                value={actionTypeFilter}
                onChange={(e) => setActionTypeFilter(e.target.value)}
              >
                <option value="all">All Types</option>
                <option value="ban">Ban</option>
                <option value="unban">Unban</option>
                <option value="kick">Kick</option>
                <option value="mute">Mute</option>
                <option value="unmute">Unmute</option>
                <option value="warn">Warn</option>
              </select>
            </div>
          </div>
        </div>
      </Card>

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

      {/* Loading State */}
      {loading ? (
        <LoadingSpinner fullScreen />
      ) : filteredActions.length === 0 ? (
        /* Empty State */
        <Card>
          <div className="text-center py-12">
            <div className="text-6xl mb-4">📋</div>
            <h3 className="text-xl font-medium text-gray-900 mb-2">No actions found</h3>
            <p className="text-gray-600">
              {searchTerm
                ? 'No actions match your search criteria'
                : 'There are currently no actions in the queue'}
            </p>
          </div>
        </Card>
      ) : (
        /* Actions Table */
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">ID</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Action</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Player</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Reason</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Status</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Priority</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Created</th>
                  <th className="text-right py-3 px-4 text-sm font-semibold text-gray-700">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {filteredActions.map((action) => (
                  <tr key={action.id} className="hover:bg-gray-50 transition-colors">
                    {/* ID */}
                    <td className="py-3 px-4">
                      <div className="text-sm font-mono text-gray-900">#{action.id}</div>
                    </td>

                    {/* Action Type */}
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <span className="text-xl">{getActionIcon(action.action_type)}</span>
                        <div>
                          <div className="text-sm font-medium text-gray-900 capitalize">
                            {action.action_type}
                          </div>
                          {action.duration && (
                            <div className="text-xs text-gray-500">Duration: {action.duration}</div>
                          )}
                        </div>
                      </div>
                    </td>

                    {/* Player */}
                    <td className="py-3 px-4">
                      <div>
                        <div className="font-medium text-gray-900">
                          {action.player_name || 'Unknown'}
                        </div>
                        <div className="text-xs text-gray-500 font-mono">
                          {action.player_uuid.substring(0, 8)}...
                        </div>
                      </div>
                    </td>

                    {/* Reason */}
                    <td className="py-3 px-4 max-w-xs">
                      <div className="text-sm text-gray-900 truncate" title={action.reason}>
                        {action.reason}
                      </div>
                      {action.last_error && (
                        <div className="text-xs text-red-600 mt-1 truncate" title={action.last_error}>
                          Error: {action.last_error}
                        </div>
                      )}
                      {action.retry_count > 0 && (
                        <div className="text-xs text-orange-600 mt-1">
                          Retry {action.retry_count}/{action.max_retries}
                        </div>
                      )}
                    </td>

                    {/* Status */}
                    <td className="py-3 px-4">
                      {getStatusBadge(action.status)}
                      {action.claimed_by && (
                        <div className="text-xs text-gray-500 mt-1">
                          By: {action.claimed_by}
                        </div>
                      )}
                    </td>

                    {/* Priority */}
                    <td className="py-3 px-4">
                      {getPriorityBadge(action.priority)}
                    </td>

                    {/* Created */}
                    <td className="py-3 px-4">
                      <div className="text-sm text-gray-900">
                        {formatDateTime(action.created_at)}
                      </div>
                      <div className="text-xs text-gray-500">
                        by {action.created_by}
                      </div>
                    </td>

                    {/* Actions */}
                    <td className="py-3 px-4 text-right">
                      <div className="flex justify-end gap-2">
                        <button
                          onClick={() => handleViewPlayer(action.player_uuid)}
                          className="btn btn-secondary text-xs py-1 px-3"
                        >
                          View Player
                        </button>
                        {(action.status === 'pending' || action.status === 'claimed') && (
                          <button
                            onClick={() => handleCancelAction(action.id, action.player_name)}
                            disabled={cancelingId === action.id}
                            className="btn bg-red-50 text-red-700 hover:bg-red-100 text-xs py-1 px-3 disabled:opacity-50"
                          >
                            {cancelingId === action.id ? 'Canceling...' : 'Cancel'}
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Pagination */}
      {pagination.pages > 1 && (
        <Card>
          <div className="flex items-center justify-between">
            <div className="text-sm text-gray-600">
              Page {pagination.page} of {pagination.pages} ({pagination.total} total)
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setPagination({ ...pagination, page: pagination.page - 1 })}
                disabled={pagination.page === 1}
                className="btn btn-secondary disabled:opacity-50"
              >
                Previous
              </button>
              <button
                onClick={() => setPagination({ ...pagination, page: pagination.page + 1 })}
                disabled={pagination.page === pagination.pages}
                className="btn btn-secondary disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
};

export default Actions;
