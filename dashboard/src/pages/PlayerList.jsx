/**
 * Player List Page
 * View and manage all players with search, filters, and actions
 */

import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { playerAPI } from '../api/client';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import { format } from 'date-fns';

const PlayerList = () => {
  const navigate = useNavigate();

  // State
  const [players, setPlayers] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, per_page: 50, total: 0, pages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Filter state
  const [search, setSearch] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [bannedFilter, setBannedFilter] = useState('all'); // 'all', 'banned', 'not_banned'
  const [tagFilter, setTagFilter] = useState('');
  const [sortBy, setSortBy] = useState('last_seen');
  const [sortOrder, setSortOrder] = useState('desc');

  useEffect(() => {
    fetchPlayers();
  }, [search, bannedFilter, tagFilter, sortBy, sortOrder, pagination.page]);

  const fetchPlayers = async () => {
    try {
      setLoading(true);
      setError(null);

      const params = {
        page: pagination.page,
        per_page: pagination.per_page,
        sort_by: sortBy,
        order: sortOrder,
      };

      if (search) params.search = search;
      if (bannedFilter === 'banned') params.banned = true;
      if (bannedFilter === 'not_banned') params.banned = false;
      if (tagFilter) params.tag = tagFilter;

      const response = await playerAPI.listPlayers(params);
      setPlayers(response.data.players || []);
      setPagination(response.data.pagination || pagination);
    } catch (error) {
      console.error('Failed to fetch players:', error);
      setError(error.response?.data?.detail || 'Failed to load players');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = () => {
    setSearch(searchInput);
    setPagination({ ...pagination, page: 1 }); // Reset to page 1 on new search
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  const handlePlayerClick = (uuid) => {
    navigate(`/players/${uuid}`);
  };

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setBannedFilter('all');
    setTagFilter('');
    setSortBy('last_seen');
    setSortOrder('desc');
    setPagination({ ...pagination, page: 1 });
  };

  const getBanStatusBadge = (isBanned) => {
    if (isBanned) {
      return <span className="px-2 py-1 text-xs font-medium rounded bg-red-100 text-red-800">Banned</span>;
    }
    return <span className="px-2 py-1 text-xs font-medium rounded bg-green-100 text-green-800">Active</span>;
  };

  const getTagBadges = (tags) => {
    if (!tags || tags.length === 0) return <span className="text-gray-400 text-xs">No tags</span>;

    const tagColors = {
      VIP: 'bg-purple-100 text-purple-800',
      Staff: 'bg-blue-100 text-blue-800',
      Suspicious: 'bg-red-100 text-red-800',
      Warning: 'bg-yellow-100 text-yellow-800',
      Griefer: 'bg-orange-100 text-orange-800',
    };

    return (
      <div className="flex flex-wrap gap-1">
        {tags.slice(0, 3).map((tag, index) => (
          <span
            key={index}
            className={`px-2 py-1 text-xs font-medium rounded ${tagColors[tag] || 'bg-gray-100 text-gray-800'}`}
          >
            {tag}
          </span>
        ))}
        {tags.length > 3 && (
          <span className="px-2 py-1 text-xs font-medium rounded bg-gray-100 text-gray-600">
            +{tags.length - 3}
          </span>
        )}
      </div>
    );
  };

  const formatLastSeen = (lastSeen) => {
    if (!lastSeen) return 'Never';
    try {
      return format(new Date(lastSeen), 'MMM d, yyyy HH:mm');
    } catch {
      return 'Invalid date';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Player Management</h1>
        <p className="mt-2 text-gray-600">Search, filter, and manage all players</p>
      </div>

      {/* Search and Filters */}
      <Card title="Search & Filters">
        <div className="space-y-4">
          {/* Search Bar */}
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Search by player name or UUID..."
              className="input flex-1"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              onKeyPress={handleKeyPress}
            />
            <button onClick={handleSearch} className="btn btn-primary">
              Search
            </button>
          </div>

          {/* Filters Row */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            {/* Ban Status Filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Status</label>
              <select
                className="input"
                value={bannedFilter}
                onChange={(e) => setBannedFilter(e.target.value)}
              >
                <option value="all">All Players</option>
                <option value="banned">Banned Only</option>
                <option value="not_banned">Active Only</option>
              </select>
            </div>

            {/* Tag Filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Tag</label>
              <select
                className="input"
                value={tagFilter}
                onChange={(e) => setTagFilter(e.target.value)}
              >
                <option value="">All Tags</option>
                <option value="VIP">VIP</option>
                <option value="Staff">Staff</option>
                <option value="Suspicious">Suspicious</option>
                <option value="Warning">Warning</option>
                <option value="Griefer">Griefer</option>
              </select>
            </div>

            {/* Sort By */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Sort By</label>
              <select
                className="input"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
              >
                <option value="last_seen">Last Seen</option>
                <option value="violations">Violations</option>
                <option value="name">Player Name</option>
              </select>
            </div>

            {/* Sort Order */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Order</label>
              <select
                className="input"
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value)}
              >
                <option value="desc">Descending</option>
                <option value="asc">Ascending</option>
              </select>
            </div>

            {/* Reset Button */}
            <div className="flex items-end">
              <button onClick={resetFilters} className="btn btn-secondary w-full">
                Reset Filters
              </button>
            </div>
          </div>
        </div>
      </Card>

      {/* Players Table */}
      <Card title={`Players (${pagination.total || 0} total)`}>
        {loading ? (
          <LoadingSpinner />
        ) : error ? (
          <div className="text-center py-12">
            <p className="text-red-600">{error}</p>
            <button onClick={fetchPlayers} className="btn btn-primary mt-4">
              Retry
            </button>
          </div>
        ) : players.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Player</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Violations</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Last Seen</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Tags</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {players.map((player) => (
                  <tr
                    key={player.player_uuid}
                    className="table-row cursor-pointer"
                    onClick={() => handlePlayerClick(player.player_uuid)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => e.key === 'Enter' && handlePlayerClick(player.player_uuid)}
                    aria-label={`View details for ${player.player_name || 'Unknown'}`}
                  >
                    <td className="px-4 py-3 text-sm">
                      <div className="font-medium text-gray-900">
                        {player.player_name || 'Unknown'}
                      </div>
                      <div className="text-gray-500 text-xs font-mono">
                        {player.player_uuid.substring(0, 8)}...
                      </div>
                    </td>
                    <td className="px-4 py-3 text-sm">
                      <span className={`font-semibold ${player.total_violations > 10 ? 'text-red-600' : player.total_violations > 5 ? 'text-yellow-600' : 'text-gray-900'}`}>
                        {player.total_violations}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-900">
                      {formatLastSeen(player.last_seen)}
                    </td>
                    <td className="px-4 py-3">
                      {getBanStatusBadge(player.is_banned)}
                      {player.is_muted && (
                        <span className="ml-2 px-2 py-1 text-xs font-medium rounded bg-orange-100 text-orange-800">
                          Muted
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {getTagBadges(player.tags)}
                    </td>
                    <td className="px-4 py-3">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handlePlayerClick(player.player_uuid);
                        }}
                        className="text-grass-600 hover:text-grass-700 text-sm font-medium"
                      >
                        View Profile →
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            {/* Pagination */}
            <div className="mt-4 flex items-center justify-between">
              <div className="text-sm text-gray-600">
                Showing page {pagination.page} of {pagination.pages} ({pagination.total} total players)
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setPagination({ ...pagination, page: pagination.page - 1 })}
                  disabled={pagination.page === 1}
                  className="btn btn-secondary disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Previous
                </button>
                <div className="flex items-center px-3 text-sm text-gray-700">
                  Page {pagination.page} of {pagination.pages}
                </div>
                <button
                  onClick={() => setPagination({ ...pagination, page: pagination.page + 1 })}
                  disabled={pagination.page >= pagination.pages}
                  className="btn btn-secondary disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div className="text-center py-12">
            <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
            <p className="mt-2 text-gray-500">No players found</p>
            <p className="text-sm text-gray-400">Try adjusting your search or filters</p>
          </div>
        )}
      </Card>
    </div>
  );
};

export default PlayerList;
