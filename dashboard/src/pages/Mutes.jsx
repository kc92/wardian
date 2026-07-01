/**
 * Mutes Management Page
 *
 * Comprehensive mute management interface for viewing and managing
 * all active mutes across all players and servers.
 */

import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { muteAPI, playerAPI } from '../api/client';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import { format } from 'date-fns';

const Mutes = () => {
  const navigate = useNavigate();

  // State
  const [mutes, setMutes] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, per_page: 50, total: 0, pages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const [unmutingId, setUnmutingId] = useState(null);

  // Filter state
  const [searchInput, setSearchInput] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    fetchMutes();
  }, [pagination.page]);

  const fetchMutes = async () => {
    try {
      setLoading(true);
      setError(null);

      const params = {
        page: pagination.page,
        per_page: pagination.per_page,
      };

      const response = await muteAPI.listActiveMutes(params);
      setMutes(response.data.mutes || []);
      setPagination(response.data.pagination || pagination);
    } catch (error) {
      console.error('Failed to fetch mutes:', error);
      setError(error.response?.data?.detail || 'Failed to load mutes');
    } finally {
      setLoading(false);
    }
  };

  const handleUnmute = async (playerUuid, playerName) => {
    if (!confirm(`Are you sure you want to unmute ${playerName || playerUuid}?`)) {
      return;
    }

    try {
      setUnmutingId(playerUuid);
      await playerAPI.unmutePlayer(playerUuid);

      // Refresh the list
      await fetchMutes();

      setSuccessMessage(`${playerName || playerUuid} has been unmuted successfully!`);
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (error) {
      console.error('Failed to unmute player:', error);
      setError(error.response?.data?.detail || 'Failed to unmute player');
    } finally {
      setUnmutingId(null);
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

  const formatDuration = (remainingMinutes) => {
    if (remainingMinutes === null) return 'Permanent';

    if (remainingMinutes < 60) {
      return `${remainingMinutes}m remaining`;
    } else if (remainingMinutes < 1440) {
      const hours = Math.floor(remainingMinutes / 60);
      const mins = remainingMinutes % 60;
      return `${hours}h ${mins}m remaining`;
    } else {
      const days = Math.floor(remainingMinutes / 1440);
      const hours = Math.floor((remainingMinutes % 1440) / 60);
      return `${days}d ${hours}h remaining`;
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

  const getProgressColor = (remainingMinutes) => {
    if (remainingMinutes === null) return 'bg-red-500'; // Permanent
    if (remainingMinutes < 60) return 'bg-yellow-500'; // Less than 1 hour
    if (remainingMinutes < 1440) return 'bg-orange-500'; // Less than 1 day
    return 'bg-red-500'; // More than 1 day
  };

  // Filter mutes by search term
  const filteredMutes = mutes.filter(mute => {
    if (!searchTerm) return true;
    const term = searchTerm.toLowerCase();
    return (
      (mute.player_name && mute.player_name.toLowerCase().includes(term)) ||
      mute.player_uuid.toLowerCase().includes(term) ||
      (mute.reason && mute.reason.toLowerCase().includes(term))
    );
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Mute Management</h1>
        <p className="mt-2 text-gray-600">View and manage all active mutes</p>
      </div>

      {/* Search and Stats */}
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

          {/* Stats */}
          <div className="flex gap-4 text-sm">
            <div className="flex items-center gap-2">
              <span className="text-gray-600">Total Active Mutes:</span>
              <span className="font-semibold text-gray-900">{pagination.total || 0}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-gray-600">Showing:</span>
              <span className="font-semibold text-gray-900">{filteredMutes.length}</span>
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
      ) : filteredMutes.length === 0 ? (
        /* Empty State */
        <Card>
          <div className="text-center py-12">
            <div className="text-6xl mb-4">🔇</div>
            <h3 className="text-xl font-medium text-gray-900 mb-2">No active mutes</h3>
            <p className="text-gray-600">
              {searchTerm
                ? 'No mutes match your search criteria'
                : 'There are currently no active mutes on your servers'}
            </p>
          </div>
        </Card>
      ) : (
        /* Mutes Table */
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Player</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Reason</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Duration</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Issued</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Issued By</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Scope</th>
                  <th className="text-right py-3 px-4 text-sm font-semibold text-gray-700">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {filteredMutes.map((mute) => (
                  <tr key={mute.id} className="hover:bg-gray-50 transition-colors">
                    {/* Player */}
                    <td className="py-3 px-4">
                      <div>
                        <div className="font-medium text-gray-900">
                          {mute.player_name || 'Unknown'}
                        </div>
                        <div className="text-xs text-gray-500 font-mono">
                          {mute.player_uuid.substring(0, 8)}...
                        </div>
                      </div>
                    </td>

                    {/* Reason */}
                    <td className="py-3 px-4 max-w-xs">
                      <div className="text-sm text-gray-900 truncate" title={mute.reason}>
                        {mute.reason}
                      </div>
                    </td>

                    {/* Duration */}
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <div className={`w-2 h-2 rounded-full ${getProgressColor(mute.remaining_minutes)}`} />
                        <span className="text-sm text-gray-900">
                          {formatDuration(mute.remaining_minutes)}
                        </span>
                      </div>
                      {mute.expires_at && (
                        <div className="text-xs text-gray-500 mt-1">
                          Expires: {formatDateTime(mute.expires_at)}
                        </div>
                      )}
                    </td>

                    {/* Issued */}
                    <td className="py-3 px-4">
                      <div className="text-sm text-gray-900">
                        {formatDateTime(mute.issued_at)}
                      </div>
                    </td>

                    {/* Issued By */}
                    <td className="py-3 px-4">
                      <div className="text-sm text-gray-900">
                        {mute.issued_by}
                      </div>
                    </td>

                    {/* Scope */}
                    <td className="py-3 px-4">
                      {mute.is_global ? (
                        <span className="px-2 py-1 text-xs font-medium rounded bg-purple-100 text-purple-800">
                          Global
                        </span>
                      ) : (
                        <span className="px-2 py-1 text-xs font-medium rounded bg-blue-100 text-blue-800">
                          Server: {mute.server_id}
                        </span>
                      )}
                    </td>

                    {/* Actions */}
                    <td className="py-3 px-4 text-right">
                      <div className="flex justify-end gap-2">
                        <button
                          onClick={() => handleViewPlayer(mute.player_uuid)}
                          className="btn btn-secondary text-xs py-1 px-3"
                        >
                          View Profile
                        </button>
                        <button
                          onClick={() => handleUnmute(mute.player_uuid, mute.player_name)}
                          disabled={unmutingId === mute.player_uuid}
                          className="btn bg-green-50 text-green-700 hover:bg-green-100 text-xs py-1 px-3 disabled:opacity-50"
                        >
                          {unmutingId === mute.player_uuid ? 'Unmuting...' : 'Unmute'}
                        </button>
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

export default Mutes;
