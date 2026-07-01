import React, { useState, useEffect } from 'react';
import { Plus, Trash2, Globe, Shield, AlertCircle, Filter } from 'lucide-react';

/**
 * URL Whitelist Manager Component
 *
 * Manages whitelisted domains that are allowed in chat messages.
 * Supports filtering by game type and category, shows global vs game-specific domains.
 */
const URLWhitelistManager = ({
  gameType,
  onWhitelistChange,
  disabled = false,
  apiClient
}) => {
  const [whitelist, setWhitelist] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [addDomain, setAddDomain] = useState('');
  const [addCategory, setAddCategory] = useState('gaming_platform');
  const [addDescription, setAddDescription] = useState('');
  const [isGlobal, setIsGlobal] = useState(false);
  const [filterCategory, setFilterCategory] = useState('all');

  const categories = [
    { value: 'gaming_platform', label: 'Gaming Platform' },
    { value: 'media_hosting', label: 'Media Hosting' },
    { value: 'community', label: 'Community' },
    { value: 'documentation', label: 'Documentation' },
    { value: 'server_related', label: 'Server Related' },
    { value: 'other', label: 'Other' }
  ];

  // Load whitelist on mount and when gameType changes
  useEffect(() => {
    loadWhitelist();
  }, [gameType]);

  const loadWhitelist = async () => {
    if (!apiClient) {
      setLoading(false);
      return;
    }

    setLoading(true);
    setError('');

    try {
      const params = new URLSearchParams();
      if (gameType) params.append('game_type', gameType);

      const response = await apiClient.get(`/api/url-whitelist?${params.toString()}`);
      setWhitelist(response.data || []);

      if (onWhitelistChange) {
        onWhitelistChange(response.data || []);
      }
    } catch (err) {
      console.error('Failed to load URL whitelist:', err);
      setError('Failed to load URL whitelist');
    } finally {
      setLoading(false);
    }
  };

  const validateDomain = (domain) => {
    // Basic domain validation
    const domainRegex = /^([a-z0-9]+(-[a-z0-9]+)*\.)+[a-z]{2,}$/i;
    return domainRegex.test(domain);
  };

  const handleAddDomain = async () => {
    const domain = addDomain.trim().toLowerCase();

    if (!domain) {
      setError('Please enter a domain');
      return;
    }

    if (!validateDomain(domain)) {
      setError('Invalid domain format (e.g., example.com)');
      return;
    }

    if (whitelist.some(entry => entry.domain === domain && entry.game_type === gameType)) {
      setError('Domain already in whitelist');
      return;
    }

    if (!apiClient) {
      setError('API client not available');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await apiClient.post(`/api/url-whitelist?game_type=${gameType}`, {
        domain,
        category: addCategory,
        description: addDescription || null,
        is_global: isGlobal
      });

      // Add to local state
      setWhitelist([...whitelist, response.data]);

      // Clear form
      setAddDomain('');
      setAddDescription('');
      setIsGlobal(false);

      if (onWhitelistChange) {
        onWhitelistChange([...whitelist, response.data]);
      }
    } catch (err) {
      console.error('Failed to add domain:', err);
      setError(err.response?.data?.detail || 'Failed to add domain');
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveDomain = async (entryId) => {
    if (!apiClient) {
      setError('API client not available');
      return;
    }

    if (!confirm('Are you sure you want to remove this domain from the whitelist?')) {
      return;
    }

    setLoading(true);
    setError('');

    try {
      await apiClient.delete(`/api/url-whitelist/${entryId}`);

      // Remove from local state
      const updatedList = whitelist.filter(entry => entry.id !== entryId);
      setWhitelist(updatedList);

      if (onWhitelistChange) {
        onWhitelistChange(updatedList);
      }
    } catch (err) {
      console.error('Failed to remove domain:', err);
      setError(err.response?.data?.detail || 'Failed to remove domain');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      handleAddDomain();
    }
  };

  // Filter whitelist by category
  const filteredWhitelist = filterCategory === 'all'
    ? whitelist
    : whitelist.filter(entry => entry.category === filterCategory);

  // Separate global and game-specific entries
  const globalEntries = filteredWhitelist.filter(entry => entry.is_global);
  const gameEntries = filteredWhitelist.filter(entry => !entry.is_global);

  const getCategoryColor = (category) => {
    const colors = {
      gaming_platform: 'bg-blue-100 text-blue-800',
      media_hosting: 'bg-purple-100 text-purple-800',
      community: 'bg-green-100 text-green-800',
      documentation: 'bg-yellow-100 text-yellow-800',
      server_related: 'bg-orange-100 text-orange-800',
      other: 'bg-gray-100 text-gray-800'
    };
    return colors[category] || colors.other;
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div>
        <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
          <Shield className="w-5 h-5" />
          URL Whitelist
        </h3>
        <p className="text-sm text-gray-600 mt-1">
          Manage domains that are allowed in chat messages for {gameType || 'all games'}
        </p>
      </div>

      {/* Add Domain Form */}
      {!disabled && (
        <div className="bg-gray-50 rounded-lg p-4 space-y-3">
          <h4 className="font-semibold text-gray-900">Add Domain</h4>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Domain
              </label>
              <input
                type="text"
                value={addDomain}
                onChange={(e) => setAddDomain(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="example.com"
                disabled={loading}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Category
              </label>
              <select
                value={addCategory}
                onChange={(e) => setAddCategory(e.target.value)}
                disabled={loading}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100"
              >
                {categories.map(cat => (
                  <option key={cat.value} value={cat.value}>{cat.label}</option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Description (Optional)
            </label>
            <input
              type="text"
              value={addDescription}
              onChange={(e) => setAddDescription(e.target.value)}
              placeholder="Brief description of this domain"
              disabled={loading}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100"
            />
          </div>

          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="is-global"
              checked={isGlobal}
              onChange={(e) => setIsGlobal(e.target.checked)}
              disabled={loading}
              className="w-4 h-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
            />
            <label htmlFor="is-global" className="text-sm text-gray-700 flex items-center gap-1">
              <Globe className="w-4 h-4" />
              Apply to all game types (global whitelist)
            </label>
          </div>

          {error && (
            <p className="text-sm text-red-600 flex items-center gap-1">
              <AlertCircle className="w-4 h-4" />
              {error}
            </p>
          )}

          <button
            type="button"
            onClick={handleAddDomain}
            disabled={loading || !addDomain.trim()}
            className="flex items-center gap-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Plus className="w-4 h-4" />
            Add Domain
          </button>
        </div>
      )}

      {/* Filter */}
      <div className="flex items-center gap-2">
        <Filter className="w-4 h-4 text-gray-600" />
        <label className="text-sm font-medium text-gray-700">Filter by category:</label>
        <select
          value={filterCategory}
          onChange={(e) => setFilterCategory(e.target.value)}
          className="px-3 py-1.5 border border-gray-300 rounded-md text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        >
          <option value="all">All Categories</option>
          {categories.map(cat => (
            <option key={cat.value} value={cat.value}>{cat.label}</option>
          ))}
        </select>
      </div>

      {/* Whitelist Display */}
      {loading && whitelist.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <p>Loading whitelist...</p>
        </div>
      ) : (
        <div className="space-y-4">
          {/* Global Domains */}
          {globalEntries.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Globe className="w-4 h-4 text-gray-600" />
                <h4 className="text-sm font-semibold text-gray-700">
                  Global Domains ({globalEntries.length})
                </h4>
                <span className="text-xs text-gray-500">(applies to all games)</span>
              </div>
              <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Domain</th>
                      <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Category</th>
                      <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Description</th>
                      {!disabled && (
                        <th className="px-4 py-2 text-right text-xs font-medium text-gray-500 uppercase">Actions</th>
                      )}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {globalEntries.map((entry) => (
                      <tr key={entry.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3 text-sm font-medium text-gray-900">
                          {entry.domain}
                        </td>
                        <td className="px-4 py-3 text-sm">
                          <span className={`inline-flex px-2 py-1 rounded-full text-xs font-medium ${getCategoryColor(entry.category)}`}>
                            {categories.find(c => c.value === entry.category)?.label || entry.category}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-600">
                          {entry.description || '-'}
                        </td>
                        {!disabled && (
                          <td className="px-4 py-3 text-right text-sm">
                            <button
                              type="button"
                              onClick={() => handleRemoveDomain(entry.id)}
                              disabled={loading}
                              className="text-red-600 hover:text-red-800 transition-colors disabled:opacity-50"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Game-Specific Domains */}
          {gameEntries.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Shield className="w-4 h-4 text-gray-600" />
                <h4 className="text-sm font-semibold text-gray-700">
                  {gameType} Domains ({gameEntries.length})
                </h4>
              </div>
              <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Domain</th>
                      <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Category</th>
                      <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Description</th>
                      {!disabled && (
                        <th className="px-4 py-2 text-right text-xs font-medium text-gray-500 uppercase">Actions</th>
                      )}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {gameEntries.map((entry) => (
                      <tr key={entry.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3 text-sm font-medium text-gray-900">
                          {entry.domain}
                        </td>
                        <td className="px-4 py-3 text-sm">
                          <span className={`inline-flex px-2 py-1 rounded-full text-xs font-medium ${getCategoryColor(entry.category)}`}>
                            {categories.find(c => c.value === entry.category)?.label || entry.category}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-600">
                          {entry.description || '-'}
                        </td>
                        {!disabled && (
                          <td className="px-4 py-3 text-right text-sm">
                            <button
                              type="button"
                              onClick={() => handleRemoveDomain(entry.id)}
                              disabled={loading}
                              className="text-red-600 hover:text-red-800 transition-colors disabled:opacity-50"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Empty State */}
          {whitelist.length === 0 && !loading && (
            <div className="text-center py-8 text-gray-500 border-2 border-dashed border-gray-300 rounded-lg">
              <Shield className="w-12 h-12 mx-auto mb-2 text-gray-400" />
              <p className="text-sm">No whitelisted domains</p>
              <p className="text-xs mt-1">Add domains above to allow specific URLs in chat</p>
            </div>
          )}

          {/* No results after filtering */}
          {whitelist.length > 0 && filteredWhitelist.length === 0 && (
            <div className="text-center py-8 text-gray-500 border border-gray-300 rounded-lg">
              <Filter className="w-12 h-12 mx-auto mb-2 text-gray-400" />
              <p className="text-sm">No domains match the selected category</p>
            </div>
          )}
        </div>
      )}

      {/* Stats */}
      <div className="bg-gray-50 rounded-lg p-3 text-sm text-gray-700">
        <div className="flex justify-between">
          <span>Total Whitelisted Domains:</span>
          <span className="font-semibold">{whitelist.length}</span>
        </div>
        <div className="flex justify-between mt-1">
          <span>Global:</span>
          <span className="font-semibold text-blue-600">{globalEntries.length}</span>
        </div>
        <div className="flex justify-between mt-1">
          <span>{gameType}-Specific:</span>
          <span className="font-semibold text-green-600">{gameEntries.length}</span>
        </div>
      </div>

      {/* Help Text */}
      <div className="text-xs text-gray-600 space-y-1">
        <p>• Whitelisted domains will not trigger URL blocking in chat messages</p>
        <p>• Global domains apply to all game types automatically</p>
        <p>• Subdomains are automatically included (e.g., discord.com includes discord.gg)</p>
      </div>
    </div>
  );
};

export default URLWhitelistManager;
