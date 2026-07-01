/**
 * Configuration Page
 * Manage moderation settings
 */

import { useEffect, useState } from 'react';
import { dashboardAPI } from '../api/client';
import useStore from '../store/useStore';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';

const Configuration = () => {
  const { configData, loading, setConfigData, setLoading } = useStore();
  const [formData, setFormData] = useState({});
  const [saveStatus, setSaveStatus] = useState(null);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      setLoading('config', true);
      const response = await dashboardAPI.getConfig();
      setConfigData(response.data);
      setFormData(response.data.config);
    } catch (error) {
      console.error('Failed to fetch config:', error);
    } finally {
      setLoading('config', false);
    }
  };

  const handleSave = async () => {
    try {
      setSaveStatus('saving');
      await dashboardAPI.updateConfig(formData);
      setSaveStatus('success');
      setTimeout(() => setSaveStatus(null), 3000);
      fetchConfig(); // Refresh
    } catch (error) {
      console.error('Failed to save config:', error);
      setSaveStatus('error');
      setTimeout(() => setSaveStatus(null), 3000);
    }
  };

  if (loading.config) {
    return <LoadingSpinner fullScreen />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Configuration</h1>
        <p className="mt-2 text-gray-600">Manage your moderation settings</p>
      </div>

      <Card title="Server Rules">
        <textarea
          className="input h-32"
          value={formData.server_rules || ''}
          onChange={(e) => setFormData({ ...formData, server_rules: e.target.value })}
          placeholder="Enter your server rules..."
        />
        <p className="mt-2 text-sm text-gray-500">These rules will be used by the AI for context</p>
      </Card>

      <Card title="Automation Settings">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Automation Level</label>
            <select
              className="input"
              value={formData.automation_level || 'auto_warn'}
              onChange={(e) => setFormData({ ...formData, automation_level: e.target.value })}
            >
              <option value="monitor_only">Monitor Only</option>
              <option value="auto_warn">Auto Warn</option>
              <option value="auto_mute">Auto Mute</option>
              <option value="auto_kick">Auto Kick</option>
              <option value="auto_ban">Auto Ban</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Confidence Threshold</label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.01"
              value={formData.confidence_threshold || 0.7}
              onChange={(e) => setFormData({ ...formData, confidence_threshold: parseFloat(e.target.value) })}
              className="w-full"
            />
            <p className="text-sm text-gray-600 mt-1">{((formData.confidence_threshold || 0.7) * 100).toFixed(0)}%</p>
          </div>
        </div>
      </Card>

      <Card title="Pre-filter Settings">
        <div className="space-y-4">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={formData.pre_filter_config?.enabled !== false}
              onChange={(e) => setFormData({
                ...formData,
                pre_filter_config: { ...formData.pre_filter_config, enabled: e.target.checked }
              })}
              className="w-4 h-4"
            />
            <span className="text-sm font-medium text-gray-700">Enable Pre-filter</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={formData.escalation_enabled !== false}
              onChange={(e) => setFormData({ ...formData, escalation_enabled: e.target.checked })}
              className="w-4 h-4"
            />
            <span className="text-sm font-medium text-gray-700">Enable Escalation</span>
          </label>
        </div>
      </Card>

      <div className="flex gap-4">
        <button onClick={handleSave} className="btn btn-primary">
          {saveStatus === 'saving' ? 'Saving...' : 'Save Changes'}
        </button>
        {saveStatus === 'success' && <span className="text-green-600 py-2">✓ Saved successfully</span>}
        {saveStatus === 'error' && <span className="text-red-600 py-2">✗ Failed to save</span>}
      </div>
    </div>
  );
};

export default Configuration;
