/**
 * Pre-Filter Settings Page
 *
 * Comprehensive management of pre-filter configuration for server-specific settings.
 * Includes tolerance level, custom blocked words, URL whitelisting, and live testing.
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Save, RotateCcw, AlertCircle, Info, CheckCircle } from 'lucide-react';
import { dashboardAPI } from '../api/client';
import apiClient from '../api/client';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import Card from '../components/shared/Card';
import ToleranceLevelSelector from '../components/prefilter/ToleranceLevelSelector';
import BlockedWordsManager from '../components/prefilter/BlockedWordsManager';
import URLWhitelistManager from '../components/prefilter/URLWhitelistManager';
import LivePreviewPanel from '../components/prefilter/LivePreviewPanel';

const PreFilterSettings = () => {
  const { serverId } = useParams();
  const navigate = useNavigate();

  // State
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState(null);
  const [error, setError] = useState('');

  // Config data
  const [serverInfo, setServerInfo] = useState(null);
  const [config, setConfig] = useState(null);
  const [effectiveConfig, setEffectiveConfig] = useState(null);
  const [inheritedFrom, setInheritedFrom] = useState('');

  // Form state
  const [enabled, setEnabled] = useState(true);
  const [blockUrls, setBlockUrls] = useState(true);
  const [blockSpam, setBlockSpam] = useState(true);
  const [maxCapsPercentage, setMaxCapsPercentage] = useState(70);
  const [toleranceLevel, setToleranceLevel] = useState('moderate');
  const [customBlockedWords, setCustomBlockedWords] = useState([]);

  // For BlockedWordsManager - inherited words
  const [inheritedWords, setInheritedWords] = useState([]);

  // Load config on mount
  useEffect(() => {
    if (serverId) {
      loadConfig();
    } else {
      setError('No server ID provided');
      setLoading(false);
    }
  }, [serverId]);

  const loadConfig = async () => {
    setLoading(true);
    setError('');

    try {
      // Fetch pre-filter config for this server
      const response = await apiClient.get(`/api/servers/${serverId}/prefilter-config`);
      const data = response.data;

      setServerInfo({
        id: data.server_id,
        name: data.server_name,
        game_type: data.game_type
      });

      setConfig(data.config);
      setEffectiveConfig(data.effective_config);
      setInheritedFrom(data.inherited_from);

      // Populate form with effective config
      const eff = data.effective_config;
      setEnabled(eff.enabled !== false);
      setBlockUrls(eff.block_urls !== false);
      setBlockSpam(eff.block_spam !== false);
      setMaxCapsPercentage(eff.max_caps_percentage || 70);
      setToleranceLevel(eff.tolerance_level || 'moderate');
      setCustomBlockedWords(eff.custom_blocked_words || []);

      // Calculate inherited words (words in effective but not in server-specific)
      const serverWords = data.config?.custom_blocked_words || [];
      const effectiveWords = eff.custom_blocked_words || [];
      const inherited = effectiveWords.filter(word => !serverWords.includes(word));
      setInheritedWords(inherited);

    } catch (err) {
      console.error('Failed to load pre-filter config:', err);
      setError(err.response?.data?.detail || 'Failed to load pre-filter configuration');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setSaveStatus(null);
    setError('');

    try {
      // Build update payload (only send server-specific custom words)
      const payload = {
        enabled,
        block_urls: blockUrls,
        block_spam: blockSpam,
        max_caps_percentage: maxCapsPercentage,
        tolerance_level: toleranceLevel,
        custom_blocked_words: customBlockedWords
      };

      await apiClient.put(`/api/servers/${serverId}/prefilter-config`, payload);

      setSaveStatus('success');
      setTimeout(() => setSaveStatus(null), 3000);

      // Reload config to get updated inheritance info
      await loadConfig();

    } catch (err) {
      console.error('Failed to save pre-filter config:', err);
      setError(err.response?.data?.detail || 'Failed to save configuration');
      setSaveStatus('error');
      setTimeout(() => setSaveStatus(null), 3000);
    } finally {
      setSaving(false);
    }
  };

  const handleReset = async () => {
    if (!confirm('Are you sure you want to reset this server\'s pre-filter configuration to defaults? This will remove all server-specific overrides.')) {
      return;
    }

    setSaving(true);
    setError('');

    try {
      await apiClient.delete(`/api/servers/${serverId}/prefilter-config`);

      setSaveStatus('reset');
      setTimeout(() => setSaveStatus(null), 3000);

      // Reload config
      await loadConfig();

    } catch (err) {
      console.error('Failed to reset pre-filter config:', err);
      setError(err.response?.data?.detail || 'Failed to reset configuration');
    } finally {
      setSaving(false);
    }
  };

  const handleBack = () => {
    navigate('/servers');
  };

  if (loading) {
    return <LoadingSpinner fullScreen />;
  }

  if (error && !serverInfo) {
    return (
      <div className="space-y-6">
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-center gap-3">
          <AlertCircle className="w-6 h-6 text-red-600" />
          <div>
            <h3 className="text-red-900 font-semibold">Failed to Load Configuration</h3>
            <p className="text-red-700 text-sm">{error}</p>
          </div>
        </div>
        <button
          onClick={handleBack}
          className="flex items-center gap-2 px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-md transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Servers
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-20">
      {/* Header */}
      <div>
        <button
          onClick={handleBack}
          className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-4 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Servers
        </button>

        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Pre-Filter Settings</h1>
            {serverInfo && (
              <p className="mt-2 text-gray-600">
                Configure pre-filter rules for <span className="font-semibold">{serverInfo.name}</span>
                {' '}({serverInfo.game_type})
              </p>
            )}
          </div>

          <div className="flex gap-2">
            <button
              onClick={handleReset}
              disabled={saving || inheritedFrom === 'game_default'}
              className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <RotateCcw className="w-4 h-4" />
              Reset to Defaults
            </button>
            <button
              onClick={handleSave}
              disabled={saving}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {saving ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  <Save className="w-4 h-4" />
                  Save Changes
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Save Status */}
      {saveStatus && (
        <div
          className={`rounded-lg p-4 flex items-center gap-3 ${
            saveStatus === 'success' || saveStatus === 'reset'
              ? 'bg-green-50 border border-green-200'
              : 'bg-red-50 border border-red-200'
          }`}
        >
          {saveStatus === 'success' || saveStatus === 'reset' ? (
            <>
              <CheckCircle className="w-6 h-6 text-green-600" />
              <p className="text-green-900">
                {saveStatus === 'success' ? 'Configuration saved successfully!' : 'Configuration reset to defaults!'}
              </p>
            </>
          ) : (
            <>
              <AlertCircle className="w-6 h-6 text-red-600" />
              <p className="text-red-900">Failed to save configuration</p>
            </>
          )}
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-center gap-3">
          <AlertCircle className="w-6 h-6 text-red-600" />
          <p className="text-red-900">{error}</p>
        </div>
      )}

      {/* Inheritance Info */}
      {inheritedFrom && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 flex items-start gap-3">
          <Info className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-blue-900">
            <p className="font-semibold mb-1">Configuration Inheritance</p>
            {inheritedFrom === 'server' && (
              <p>This server has custom pre-filter settings. Changes will only apply to this server.</p>
            )}
            {inheritedFrom === 'customer' && (
              <p>This server is using your account-wide defaults. Any changes will create server-specific overrides.</p>
            )}
            {inheritedFrom === 'game_default' && (
              <p>This server is using default settings for {serverInfo?.game_type}. Any changes will create server-specific overrides.</p>
            )}
          </div>
        </div>
      )}

      {/* Global Enable/Disable */}
      <Card>
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-gray-900">Pre-Filter Status</h3>
            <p className="text-sm text-gray-600 mt-1">
              Enable or disable the entire pre-filter system for this server
            </p>
          </div>
          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={enabled}
              onChange={(e) => setEnabled(e.target.checked)}
              disabled={saving}
              className="sr-only peer"
            />
            <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            <span className="ml-3 text-sm font-medium text-gray-900">
              {enabled ? 'Enabled' : 'Disabled'}
            </span>
          </label>
        </div>
      </Card>

      {/* Tolerance Level */}
      <Card>
        <ToleranceLevelSelector
          selected={toleranceLevel}
          onChange={setToleranceLevel}
          gameType={serverInfo?.game_type}
          disabled={!enabled || saving}
        />
      </Card>

      {/* Filter Options */}
      <Card title="Filter Options">
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <label className="text-sm font-medium text-gray-900">Block URLs</label>
              <p className="text-xs text-gray-600">Block messages containing URLs (except whitelisted domains)</p>
            </div>
            <input
              type="checkbox"
              checked={blockUrls}
              onChange={(e) => setBlockUrls(e.target.checked)}
              disabled={!enabled || saving}
              className="w-5 h-5 text-blue-600 focus:ring-blue-500 border-gray-300 rounded disabled:opacity-50"
            />
          </div>

          <div className="flex items-center justify-between">
            <div>
              <label className="text-sm font-medium text-gray-900">Block Spam Patterns</label>
              <p className="text-xs text-gray-600">Block game-specific spam patterns (e.g., server ads, begging)</p>
            </div>
            <input
              type="checkbox"
              checked={blockSpam}
              onChange={(e) => setBlockSpam(e.target.checked)}
              disabled={!enabled || saving}
              className="w-5 h-5 text-blue-600 focus:ring-blue-500 border-gray-300 rounded disabled:opacity-50"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-900 mb-2">
              Maximum Caps Percentage: {maxCapsPercentage}%
            </label>
            <input
              type="range"
              min="0"
              max="100"
              step="5"
              value={maxCapsPercentage}
              onChange={(e) => setMaxCapsPercentage(parseInt(e.target.value))}
              disabled={!enabled || saving}
              className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer disabled:opacity-50"
            />
            <p className="text-xs text-gray-600 mt-1">
              Messages exceeding this percentage of capital letters will be blocked
            </p>
          </div>
        </div>
      </Card>

      {/* Custom Blocked Words */}
      <Card>
        <BlockedWordsManager
          words={customBlockedWords}
          onChange={setCustomBlockedWords}
          inheritedWords={inheritedWords}
          disabled={!enabled || saving}
        />
      </Card>

      {/* URL Whitelist */}
      <Card>
        <URLWhitelistManager
          gameType={serverInfo?.game_type}
          apiClient={apiClient}
          disabled={!enabled || saving}
        />
      </Card>

      {/* Live Preview */}
      <Card>
        <LivePreviewPanel
          serverId={serverId}
          gameType={serverInfo?.game_type}
          toleranceLevel={toleranceLevel}
          apiClient={apiClient}
          disabled={!enabled || saving}
        />
      </Card>

      {/* Floating Save Bar */}
      <div className="fixed bottom-0 left-0 right-0 bg-white border-t border-gray-200 shadow-lg px-6 py-4 z-10">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <p className="text-sm text-gray-600">
            {inheritedFrom === 'server' ? 'Server-specific settings active' : 'Using inherited settings'}
          </p>
          <div className="flex gap-2">
            <button
              onClick={handleReset}
              disabled={saving || inheritedFrom === 'game_default'}
              className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Reset
            </button>
            <button
              onClick={handleSave}
              disabled={saving}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {saving ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default PreFilterSettings;
