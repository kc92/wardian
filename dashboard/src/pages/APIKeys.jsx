/**
 * API Keys Management Page
 *
 * Secure self-service API key management for customers.
 * Create, list, update, and revoke API keys with audit trail.
 */

import { useEffect, useState } from 'react';
import { accountAPI } from '../api/client';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import { format } from 'date-fns';

const APIKeys = () => {
  const [keys, setKeys] = useState([]);
  const [loading, setLoading] = useState(true);
  const [includeInactive, setIncludeInactive] = useState(false);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);

  // Modals
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showKeyCreatedModal, setShowKeyCreatedModal] = useState(false);
  const [showUpdateModal, setShowUpdateModal] = useState(false);
  const [showRevokeModal, setShowRevokeModal] = useState(false);

  // Form data
  const [createData, setCreateData] = useState({ name: '', description: '', prefix: 'sk_live' });
  const [updateData, setUpdateData] = useState({ name: '', description: '' });
  const [selectedKey, setSelectedKey] = useState(null);
  const [createdApiKey, setCreatedApiKey] = useState(null);

  // Loading states
  const [actionLoading, setActionLoading] = useState(false);

  // Copy to clipboard
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    fetchApiKeys();
  }, [includeInactive]);

  const fetchApiKeys = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await accountAPI.listApiKeys({ include_inactive: includeInactive });
      setKeys(response.data.keys);
    } catch (error) {
      console.error('Failed to fetch API keys:', error);
      setError('Failed to load API keys. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateKey = async () => {
    if (!createData.name) {
      setError('Key name is required');
      return;
    }

    try {
      setActionLoading(true);
      setError(null);
      const response = await accountAPI.createApiKey(createData);

      // Show the created key (one-time display!)
      setCreatedApiKey(response.data.api_key);
      setShowKeyCreatedModal(true);
      setShowCreateModal(false);

      // Reset form
      setCreateData({ name: '', description: '', prefix: 'sk_live' });

      // Refresh list
      fetchApiKeys();
    } catch (error) {
      console.error('Failed to create API key:', error);
      const message = error.response?.data?.detail || 'Failed to create API key. Please try again.';
      setError(message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleUpdateKey = async () => {
    if (!selectedKey) return;

    if (!updateData.name && !updateData.description) {
      setError('Provide at least one field to update');
      return;
    }

    try {
      setActionLoading(true);
      setError(null);
      const response = await accountAPI.updateApiKey(selectedKey.id, updateData);

      setSuccessMessage('API key updated successfully');
      setShowUpdateModal(false);
      setSelectedKey(null);
      setUpdateData({ name: '', description: '' });

      // Refresh list
      fetchApiKeys();

      // Clear success message after 3 seconds
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (error) {
      console.error('Failed to update API key:', error);
      setError(error.response?.data?.detail || 'Failed to update API key. Please try again.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRevokeKey = async () => {
    if (!selectedKey) return;

    try {
      setActionLoading(true);
      setError(null);
      await accountAPI.revokeApiKey(selectedKey.id);

      setSuccessMessage('API key revoked successfully');
      setShowRevokeModal(false);
      setSelectedKey(null);

      // Refresh list
      fetchApiKeys();

      // Clear success message after 3 seconds
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (error) {
      console.error('Failed to revoke API key:', error);
      setError(error.response?.data?.detail || 'Failed to revoke API key. Please try again.');
    } finally {
      setActionLoading(false);
    }
  };

  const copyToClipboard = async (text) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      console.error('Failed to copy:', error);
    }
  };

  const openUpdateModal = (key) => {
    setSelectedKey(key);
    setUpdateData({ name: key.name, description: key.description || '' });
    setShowUpdateModal(true);
  };

  const openRevokeModal = (key) => {
    setSelectedKey(key);
    setShowRevokeModal(true);
  };

  if (loading && keys.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">API Keys</h1>
          <p className="mt-2 text-gray-600">
            Manage your API keys for authenticating with the Wardian API
          </p>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}
          className="btn btn-primary"
        >
          + Create New Key
        </button>
      </div>

      {/* Success Message */}
      {successMessage && (
        <div className="bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-lg flex items-center">
          <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
          </svg>
          {successMessage}
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-800 px-4 py-3 rounded-lg flex items-center justify-between">
          <div className="flex items-center">
            <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
            </svg>
            {error}
          </div>
          <button onClick={() => setError(null)} className="text-red-600 hover:text-red-800">
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
            </svg>
          </button>
        </div>
      )}

      {/* Security Notice */}
      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
        <div className="flex items-start">
          <svg className="w-5 h-5 text-yellow-600 mr-3 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
          </svg>
          <div>
            <h3 className="text-sm font-medium text-yellow-800">Security Best Practices</h3>
            <ul className="mt-2 text-sm text-yellow-700 list-disc list-inside space-y-1">
              <li>API keys are only shown once at creation - save them securely</li>
              <li>Never commit API keys to version control</li>
              <li>Use different keys for production and testing</li>
              <li>Revoke compromised keys immediately</li>
              <li>Rotate keys regularly for enhanced security</li>
            </ul>
          </div>
        </div>
      </div>

      {/* Filter Toggle */}
      <div className="flex items-center">
        <label className="flex items-center cursor-pointer">
          <input
            type="checkbox"
            checked={includeInactive}
            onChange={(e) => setIncludeInactive(e.target.checked)}
            className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
          />
          <span className="ml-2 text-sm text-gray-700">Show revoked keys</span>
        </label>
      </div>

      {/* Keys List */}
      {keys.length === 0 ? (
        <Card>
          <div className="text-center py-12">
            <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
            </svg>
            <h3 className="mt-2 text-lg font-medium text-gray-900">No API Keys</h3>
            <p className="mt-1 text-sm text-gray-500">
              Get started by creating your first API key
            </p>
            <button
              onClick={() => setShowCreateModal(true)}
              className="mt-4 btn btn-primary"
            >
              Create API Key
            </button>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-6">
          {keys.map((key) => (
            <Card key={key.id}>
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3">
                    <h3 className="text-lg font-semibold text-gray-900">{key.name}</h3>
                    {key.is_active ? (
                      <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800">
                        Active
                      </span>
                    ) : (
                      <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-gray-100 text-gray-800">
                        Revoked
                      </span>
                    )}
                  </div>

                  {key.description && (
                    <p className="mt-1 text-sm text-gray-600">{key.description}</p>
                  )}

                  <div className="mt-4 flex items-center gap-6 text-sm text-gray-500">
                    <div>
                      <span className="font-medium">Key Prefix:</span>{' '}
                      <code className="bg-gray-100 px-2 py-1 rounded">{key.key_prefix}</code>
                    </div>
                    <div>
                      <span className="font-medium">Created:</span>{' '}
                      {format(new Date(key.created_at), 'MMM d, yyyy')}
                    </div>
                    {key.last_used_at && (
                      <div>
                        <span className="font-medium">Last Used:</span>{' '}
                        {format(new Date(key.last_used_at), 'MMM d, yyyy')}
                      </div>
                    )}
                  </div>
                </div>

                {key.is_active && (
                  <div className="flex gap-2 ml-4">
                    <button
                      onClick={() => openUpdateModal(key)}
                      className="text-sm text-indigo-600 hover:text-indigo-800 font-medium"
                    >
                      Edit
                    </button>
                    <button
                      onClick={() => openRevokeModal(key)}
                      className="text-sm text-red-600 hover:text-red-800 font-medium"
                    >
                      Revoke
                    </button>
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Create Key Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" onClick={() => !actionLoading && setShowCreateModal(false)}>
          <div className="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-lg bg-white" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold text-gray-900">Create New API Key</h3>
              <button onClick={() => !actionLoading && setShowCreateModal(false)} disabled={actionLoading} className="text-gray-400 hover:text-gray-600">
                <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Name *</label>
                <input
                  type="text"
                  className="input w-full"
                  value={createData.name}
                  onChange={(e) => setCreateData({ ...createData, name: e.target.value })}
                  placeholder="e.g., Production Server 1"
                  disabled={actionLoading}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <textarea
                  className="input w-full"
                  rows="3"
                  value={createData.description}
                  onChange={(e) => setCreateData({ ...createData, description: e.target.value })}
                  placeholder="Optional description"
                  disabled={actionLoading}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Prefix</label>
                <select
                  className="input w-full"
                  value={createData.prefix}
                  onChange={(e) => setCreateData({ ...createData, prefix: e.target.value })}
                  disabled={actionLoading}
                >
                  <option value="sk_live">sk_live (Production)</option>
                  <option value="sk_test">sk_test (Testing)</option>
                </select>
              </div>

              <div className="bg-yellow-50 border border-yellow-200 rounded p-3 text-sm text-yellow-800">
                <p className="font-medium">⚠️ Important</p>
                <p className="mt-1">The API key will only be shown once. Save it securely before closing this window.</p>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  onClick={handleCreateKey}
                  disabled={!createData.name || actionLoading}
                  className="flex-1 bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 font-medium disabled:opacity-50"
                >
                  {actionLoading ? 'Creating...' : 'Create API Key'}
                </button>
                <button
                  onClick={() => !actionLoading && setShowCreateModal(false)}
                  disabled={actionLoading}
                  className="flex-1 bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 font-medium"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Key Created Modal */}
      {showKeyCreatedModal && createdApiKey && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50">
          <div className="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-lg bg-white">
            <div className="text-center">
              <div className="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-green-100 mb-4">
                <svg className="h-6 w-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" />
                </svg>
              </div>

              <h3 className="text-lg font-bold text-gray-900 mb-2">API Key Created!</h3>
              <p className="text-sm text-gray-600 mb-4">
                Save this key now - you won't be able to see it again!
              </p>

              <div className="bg-gray-50 border border-gray-300 rounded-lg p-3 mb-4">
                <code className="text-sm break-all">{createdApiKey}</code>
              </div>

              <button
                onClick={() => copyToClipboard(createdApiKey)}
                className="w-full bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 font-medium mb-2"
              >
                {copied ? '✓ Copied!' : 'Copy to Clipboard'}
              </button>

              <button
                onClick={() => {
                  setShowKeyCreatedModal(false);
                  setCreatedApiKey(null);
                }}
                className="w-full bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 font-medium"
              >
                Done
              </button>

              <div className="mt-4 bg-red-50 border border-red-200 rounded p-3 text-sm text-red-800">
                <p className="font-medium">🔒 Security Reminder</p>
                <p className="mt-1">Store this key securely. Never share it or commit it to version control.</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Update Key Modal */}
      {showUpdateModal && selectedKey && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" onClick={() => !actionLoading && setShowUpdateModal(false)}>
          <div className="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-lg bg-white" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold text-gray-900">Update API Key</h3>
              <button onClick={() => !actionLoading && setShowUpdateModal(false)} disabled={actionLoading} className="text-gray-400 hover:text-gray-600">
                <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Name</label>
                <input
                  type="text"
                  className="input w-full"
                  value={updateData.name}
                  onChange={(e) => setUpdateData({ ...updateData, name: e.target.value })}
                  disabled={actionLoading}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <textarea
                  className="input w-full"
                  rows="3"
                  value={updateData.description}
                  onChange={(e) => setUpdateData({ ...updateData, description: e.target.value })}
                  disabled={actionLoading}
                />
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  onClick={handleUpdateKey}
                  disabled={actionLoading}
                  className="flex-1 bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 font-medium disabled:opacity-50"
                >
                  {actionLoading ? 'Updating...' : 'Update'}
                </button>
                <button
                  onClick={() => !actionLoading && setShowUpdateModal(false)}
                  disabled={actionLoading}
                  className="flex-1 bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 font-medium"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Revoke Key Modal */}
      {showRevokeModal && selectedKey && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" onClick={() => !actionLoading && setShowRevokeModal(false)}>
          <div className="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-lg bg-white" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold text-gray-900">Revoke API Key?</h3>
              <button onClick={() => !actionLoading && setShowRevokeModal(false)} disabled={actionLoading} className="text-gray-400 hover:text-gray-600">
                <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="space-y-4">
              <p className="text-sm text-gray-700">
                Are you sure you want to revoke the API key <strong>{selectedKey.name}</strong>?
              </p>

              <div className="bg-red-50 border border-red-200 rounded p-3 text-sm text-red-800">
                <p className="font-medium">⚠️ Warning</p>
                <ul className="mt-1 list-disc list-inside space-y-1">
                  <li>This action cannot be undone</li>
                  <li>The key will stop working immediately</li>
                  <li>You'll need to create a new key if needed</li>
                </ul>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  onClick={handleRevokeKey}
                  disabled={actionLoading}
                  className="flex-1 bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 font-medium disabled:opacity-50"
                >
                  {actionLoading ? 'Revoking...' : 'Yes, Revoke Key'}
                </button>
                <button
                  onClick={() => !actionLoading && setShowRevokeModal(false)}
                  disabled={actionLoading}
                  className="flex-1 bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 font-medium"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default APIKeys;
