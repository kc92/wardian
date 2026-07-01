/**
 * AuditTimeline Component
 *
 * Displays audit logs in a timeline format with filtering
 * and search capabilities.
 */

import { useState, useCallback } from 'react';
import { useAuditLogs, useAuditFilters, useAuditExport } from '../../hooks/useAudit';

// Category icons and colors
const CATEGORY_STYLES = {
  authentication: { icon: '🔐', color: 'text-blue-400', bg: 'bg-blue-500/10' },
  authorization: { icon: '🔑', color: 'text-purple-400', bg: 'bg-purple-500/10' },
  moderation: { icon: '🛡️', color: 'text-orange-400', bg: 'bg-orange-500/10' },
  config: { icon: '⚙️', color: 'text-gray-400', bg: 'bg-gray-500/10' },
  data_access: { icon: '📊', color: 'text-cyan-400', bg: 'bg-cyan-500/10' },
  security: { icon: '🚨', color: 'text-red-400', bg: 'bg-red-500/10' },
  compliance: { icon: '📋', color: 'text-green-400', bg: 'bg-green-500/10' },
  system: { icon: '🔧', color: 'text-gray-500', bg: 'bg-gray-500/10' },
};

// Action type labels
const ACTION_LABELS = {
  login_success: 'Login Successful',
  login_failure: 'Login Failed',
  logout: 'Logout',
  api_key_created: 'API Key Created',
  api_key_deleted: 'API Key Deleted',
  api_key_rotated: 'API Key Rotated',
  player_banned: 'Player Banned',
  player_unbanned: 'Player Unbanned',
  player_muted: 'Player Muted',
  player_unmuted: 'Player Unmuted',
  player_kicked: 'Player Kicked',
  player_warned: 'Player Warned',
  player_note_added: 'Note Added',
  config_updated: 'Config Updated',
  prefilter_config_changed: 'Prefilter Changed',
  server_added: 'Server Added',
  server_removed: 'Server Removed',
  rate_limit_exceeded: 'Rate Limit Exceeded',
  usage_limit_exceeded: 'Usage Limit Exceeded',
  security_alert: 'Security Alert',
  manual_review_approved: 'Review Approved',
  manual_review_rejected: 'Review Rejected',
};

/**
 * Single audit log entry in timeline
 */
function AuditEntry({ log, onViewDetails }) {
  const categoryStyle = CATEGORY_STYLES[log.category] || CATEGORY_STYLES.system;
  const actionLabel = ACTION_LABELS[log.action] || log.action;

  return (
    <div className="flex gap-4 group">
      {/* Timeline line and dot */}
      <div className="flex flex-col items-center">
        <div className={`w-8 h-8 rounded-full flex items-center justify-center ${categoryStyle.bg}`}>
          <span className="text-sm">{categoryStyle.icon}</span>
        </div>
        <div className="w-0.5 flex-1 bg-gray-700 group-last:hidden"></div>
      </div>

      {/* Content */}
      <div className="flex-1 pb-4">
        <div className="bg-gray-800 rounded-lg border border-gray-700 p-3">
          {/* Header */}
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <span className={`font-medium ${categoryStyle.color}`}>{actionLabel}</span>
              {!log.success && (
                <span className="text-xs px-1.5 py-0.5 rounded bg-red-500/20 text-red-400">
                  Failed
                </span>
              )}
            </div>
            <span className="text-xs text-gray-500">
              {new Date(log.timestamp).toLocaleString()}
            </span>
          </div>

          {/* Actor */}
          {log.actor_email && (
            <div className="text-sm text-gray-400">
              <span className="text-gray-500">By:</span> {log.actor_email}
            </div>
          )}

          {/* Target */}
          {log.target_type && (
            <div className="text-sm text-gray-400">
              <span className="text-gray-500">Target:</span>{' '}
              {log.target_name || log.target_id}{' '}
              <span className="text-xs text-gray-600">({log.target_type})</span>
            </div>
          )}

          {/* Description */}
          {log.description && (
            <div className="text-sm text-gray-300 mt-2">{log.description}</div>
          )}

          {/* Error message if failed */}
          {log.error_message && (
            <div className="text-sm text-red-400 mt-2 p-2 bg-red-500/10 rounded">
              {log.error_message}
            </div>
          )}

          {/* Footer */}
          <div className="flex items-center justify-between mt-3 pt-2 border-t border-gray-700">
            <div className="flex gap-2 text-xs text-gray-500">
              <span className={`px-1.5 py-0.5 rounded ${categoryStyle.bg} ${categoryStyle.color}`}>
                {log.category}
              </span>
              {log.ip_address && (
                <span className="text-gray-600">IP: {log.ip_address}</span>
              )}
            </div>
            <button
              onClick={() => onViewDetails?.(log)}
              className="text-xs text-emerald-400 hover:text-emerald-300"
            >
              View Details
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

/**
 * Filter bar for audit logs
 */
function FilterBar({ filters, categories, actions, onFilterChange, onReset }) {
  return (
    <div className="flex flex-wrap gap-3 p-3 bg-gray-800 rounded-lg border border-gray-700 mb-4">
      {/* Category filter */}
      <select
        value={filters.category || ''}
        onChange={(e) => onFilterChange({ category: e.target.value || null })}
        className="bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-white"
      >
        <option value="">All Categories</option>
        {categories.map((cat) => (
          <option key={cat} value={cat}>{cat}</option>
        ))}
      </select>

      {/* Action filter */}
      <select
        value={filters.action || ''}
        onChange={(e) => onFilterChange({ action: e.target.value || null })}
        className="bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-white"
      >
        <option value="">All Actions</option>
        {actions.map((action) => (
          <option key={action} value={action}>
            {ACTION_LABELS[action] || action}
          </option>
        ))}
      </select>

      {/* Success filter */}
      <select
        value={filters.success === null ? '' : filters.success.toString()}
        onChange={(e) => {
          const val = e.target.value;
          onFilterChange({ success: val === '' ? null : val === 'true' });
        }}
        className="bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-white"
      >
        <option value="">All Status</option>
        <option value="true">Success</option>
        <option value="false">Failed</option>
      </select>

      {/* Search */}
      <input
        type="text"
        placeholder="Search..."
        value={filters.search || ''}
        onChange={(e) => onFilterChange({ search: e.target.value || null })}
        className="bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-white flex-1 min-w-[150px]"
      />

      {/* Reset button */}
      <button
        onClick={onReset}
        className="px-3 py-1.5 text-sm text-gray-400 hover:text-white"
      >
        Reset
      </button>
    </div>
  );
}

/**
 * Pagination controls
 */
function Pagination({ pagination, onPageChange }) {
  const { page, pages, total } = pagination;

  return (
    <div className="flex items-center justify-between py-3">
      <span className="text-sm text-gray-500">
        Showing page {page} of {pages} ({total} total)
      </span>
      <div className="flex gap-2">
        <button
          onClick={() => onPageChange(page - 1)}
          disabled={page <= 1}
          className="px-3 py-1 rounded bg-gray-700 text-white disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-600"
        >
          Previous
        </button>
        <button
          onClick={() => onPageChange(page + 1)}
          disabled={page >= pages}
          className="px-3 py-1 rounded bg-gray-700 text-white disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-600"
        >
          Next
        </button>
      </div>
    </div>
  );
}

/**
 * AuditTimeline - Main component
 */
export default function AuditTimeline({
  className = '',
  onViewDetails,
  initialFilters = {},
}) {
  const {
    logs,
    pagination,
    filters,
    loading,
    error,
    updateFilters,
    resetFilters,
    goToPage,
  } = useAuditLogs(initialFilters);

  const { categories, actions: availableActions } = useAuditFilters();
  const { exportLogs, loading: exportLoading } = useAuditExport();

  const handleExport = useCallback(async () => {
    await exportLogs(filters);
  }, [exportLogs, filters]);

  return (
    <div className={`${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold text-white">Audit Trail</h2>
        <button
          onClick={handleExport}
          disabled={exportLoading}
          className="px-4 py-2 rounded bg-emerald-600 text-white hover:bg-emerald-500 disabled:opacity-50"
        >
          {exportLoading ? 'Exporting...' : 'Export CSV'}
        </button>
      </div>

      {/* Filters */}
      <FilterBar
        filters={filters}
        categories={categories}
        actions={availableActions}
        onFilterChange={updateFilters}
        onReset={resetFilters}
      />

      {/* Error state */}
      {error && (
        <div className="p-4 mb-4 rounded bg-red-500/10 border border-red-500/20 text-red-400">
          {error}
        </div>
      )}

      {/* Loading state */}
      {loading && (
        <div className="flex items-center justify-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-500"></div>
        </div>
      )}

      {/* Timeline */}
      {!loading && logs.length === 0 && (
        <div className="text-center py-8 text-gray-500">
          No audit logs found
        </div>
      )}

      {!loading && logs.length > 0 && (
        <div className="space-y-0">
          {logs.map((log) => (
            <AuditEntry
              key={log.id}
              log={log}
              onViewDetails={onViewDetails}
            />
          ))}
        </div>
      )}

      {/* Pagination */}
      {!loading && pagination.pages > 1 && (
        <Pagination
          pagination={pagination}
          onPageChange={goToPage}
        />
      )}
    </div>
  );
}
