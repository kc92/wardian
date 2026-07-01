/**
 * Audit Log Page
 *
 * Full audit trail viewer with timeline, summary stats,
 * and log detail modal.
 */

import { useState, useCallback } from 'react';
import AuditTimeline from '../components/audit/AuditTimeline';
import { useAuditSummary } from '../hooks/useAudit';

/**
 * Summary stat card
 */
function StatCard({ title, value, icon, color = 'emerald' }) {
  return (
    <div className="bg-gray-800 rounded-lg border border-gray-700 p-4">
      <div className="flex items-center justify-between">
        <span className="text-2xl">{icon}</span>
        <span className={`text-2xl font-bold text-${color}-400`}>{value}</span>
      </div>
      <div className="text-sm text-gray-400 mt-2">{title}</div>
    </div>
  );
}

/**
 * Category breakdown chart (simple bar visualization)
 */
function CategoryBreakdown({ eventsByCategory }) {
  if (!eventsByCategory) return null;

  const total = Object.values(eventsByCategory).reduce((a, b) => a + b, 0);
  const categoryColors = {
    authentication: 'bg-blue-500',
    authorization: 'bg-purple-500',
    moderation: 'bg-orange-500',
    config: 'bg-gray-500',
    data_access: 'bg-cyan-500',
    security: 'bg-red-500',
    compliance: 'bg-green-500',
    system: 'bg-gray-600',
  };

  return (
    <div className="bg-gray-800 rounded-lg border border-gray-700 p-4">
      <h3 className="text-white font-medium mb-4">Events by Category</h3>
      <div className="space-y-3">
        {Object.entries(eventsByCategory).map(([category, count]) => {
          const percentage = total > 0 ? (count / total) * 100 : 0;
          return (
            <div key={category}>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-gray-400 capitalize">{category}</span>
                <span className="text-gray-300">{count}</span>
              </div>
              <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                <div
                  className={`h-full ${categoryColors[category] || 'bg-gray-500'} rounded-full`}
                  style={{ width: `${percentage}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/**
 * Top actors list
 */
function TopActors({ eventsByActor }) {
  if (!eventsByActor || eventsByActor.length === 0) return null;

  return (
    <div className="bg-gray-800 rounded-lg border border-gray-700 p-4">
      <h3 className="text-white font-medium mb-4">Top Actors</h3>
      <div className="space-y-2">
        {eventsByActor.map((actor, index) => (
          <div
            key={actor.actor_email}
            className="flex items-center justify-between py-2 border-b border-gray-700 last:border-0"
          >
            <div className="flex items-center gap-2">
              <span className="text-gray-500 text-sm">#{index + 1}</span>
              <span className="text-gray-300">{actor.actor_email}</span>
            </div>
            <span className="text-emerald-400 font-medium">{actor.event_count}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

/**
 * Critical events list
 */
function CriticalEvents({ events }) {
  if (!events || events.length === 0) {
    return (
      <div className="bg-gray-800 rounded-lg border border-gray-700 p-4">
        <h3 className="text-white font-medium mb-4">Recent Critical Events</h3>
        <div className="text-center text-gray-500 py-4">
          No critical events in this period
        </div>
      </div>
    );
  }

  return (
    <div className="bg-gray-800 rounded-lg border border-gray-700 p-4">
      <h3 className="text-white font-medium mb-4">Recent Critical Events</h3>
      <div className="space-y-2">
        {events.map((event) => (
          <div
            key={event.id}
            className={`p-2 rounded ${event.success ? 'bg-yellow-500/10' : 'bg-red-500/10'}`}
          >
            <div className="flex items-center justify-between">
              <span className={`text-sm font-medium ${event.success ? 'text-yellow-400' : 'text-red-400'}`}>
                {event.action.replace(/_/g, ' ')}
              </span>
              <span className="text-xs text-gray-500">
                {new Date(event.timestamp).toLocaleString()}
              </span>
            </div>
            {event.description && (
              <div className="text-xs text-gray-400 mt-1">{event.description}</div>
            )}
            {event.actor_email && (
              <div className="text-xs text-gray-500 mt-1">By: {event.actor_email}</div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

/**
 * Log detail modal
 */
function LogDetailModal({ log, onClose }) {
  if (!log) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-gray-800 rounded-lg shadow-xl w-full max-w-2xl mx-4 border border-gray-700 max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-700">
          <h2 className="text-lg font-semibold text-white">Audit Log Details</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white"
          >
            ×
          </button>
        </div>

        {/* Content */}
        <div className="p-4 space-y-4">
          {/* Basic info */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-gray-500">ID</label>
              <div className="text-gray-300 font-mono">{log.id}</div>
            </div>
            <div>
              <label className="text-xs text-gray-500">Timestamp</label>
              <div className="text-gray-300">{new Date(log.timestamp).toLocaleString()}</div>
            </div>
            <div>
              <label className="text-xs text-gray-500">Action</label>
              <div className="text-gray-300">{log.action}</div>
            </div>
            <div>
              <label className="text-xs text-gray-500">Category</label>
              <div className="text-gray-300">{log.category}</div>
            </div>
            <div>
              <label className="text-xs text-gray-500">Status</label>
              <div className={log.success ? 'text-green-400' : 'text-red-400'}>
                {log.success ? 'Success' : 'Failed'}
              </div>
            </div>
            <div>
              <label className="text-xs text-gray-500">Actor Type</label>
              <div className="text-gray-300">{log.actor_type}</div>
            </div>
          </div>

          {/* Actor info */}
          {log.actor_email && (
            <div>
              <label className="text-xs text-gray-500">Actor</label>
              <div className="text-gray-300">{log.actor_email}</div>
            </div>
          )}

          {/* Target info */}
          {log.target_type && (
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-gray-500">Target Type</label>
                <div className="text-gray-300">{log.target_type}</div>
              </div>
              <div>
                <label className="text-xs text-gray-500">Target ID</label>
                <div className="text-gray-300 font-mono">{log.target_id}</div>
              </div>
              {log.target_name && (
                <div className="col-span-2">
                  <label className="text-xs text-gray-500">Target Name</label>
                  <div className="text-gray-300">{log.target_name}</div>
                </div>
              )}
            </div>
          )}

          {/* Description */}
          {log.description && (
            <div>
              <label className="text-xs text-gray-500">Description</label>
              <div className="text-gray-300">{log.description}</div>
            </div>
          )}

          {/* Error message */}
          {log.error_message && (
            <div>
              <label className="text-xs text-gray-500">Error</label>
              <div className="p-2 bg-red-500/10 rounded text-red-400">
                {log.error_message}
              </div>
            </div>
          )}

          {/* Old/New values */}
          {(log.old_value || log.new_value) && (
            <div className="grid grid-cols-2 gap-4">
              {log.old_value && (
                <div>
                  <label className="text-xs text-gray-500">Previous Value</label>
                  <pre className="text-xs text-gray-300 bg-gray-900 rounded p-2 overflow-x-auto">
                    {JSON.stringify(log.old_value, null, 2)}
                  </pre>
                </div>
              )}
              {log.new_value && (
                <div>
                  <label className="text-xs text-gray-500">New Value</label>
                  <pre className="text-xs text-gray-300 bg-gray-900 rounded p-2 overflow-x-auto">
                    {JSON.stringify(log.new_value, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          )}

          {/* Metadata */}
          {log.metadata && Object.keys(log.metadata).length > 0 && (
            <div>
              <label className="text-xs text-gray-500">Metadata</label>
              <pre className="text-xs text-gray-300 bg-gray-900 rounded p-2 overflow-x-auto">
                {JSON.stringify(log.metadata, null, 2)}
              </pre>
            </div>
          )}

          {/* Network info */}
          <div className="grid grid-cols-2 gap-4 pt-4 border-t border-gray-700">
            {log.ip_address && (
              <div>
                <label className="text-xs text-gray-500">IP Address</label>
                <div className="text-gray-300 font-mono">{log.ip_address}</div>
              </div>
            )}
            {log.server_id && (
              <div>
                <label className="text-xs text-gray-500">Server ID</label>
                <div className="text-gray-300">{log.server_id}</div>
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-gray-700">
          <button
            onClick={onClose}
            className="w-full px-4 py-2 rounded bg-gray-700 text-white hover:bg-gray-600"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

/**
 * AuditLog Page - Main component
 */
export default function AuditLog() {
  const [selectedLog, setSelectedLog] = useState(null);
  const [summaryDays, setSummaryDays] = useState(7);
  const { summary, loading: summaryLoading, refresh: refreshSummary } = useAuditSummary(summaryDays);

  const handleViewDetails = useCallback((log) => {
    setSelectedLog(log);
  }, []);

  const handleCloseDetails = useCallback(() => {
    setSelectedLog(null);
  }, []);

  return (
    <div className="p-6">
      {/* Page header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Audit Log</h1>
          <p className="text-gray-400">Track all actions and changes across your servers</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-sm text-gray-500">Summary period:</span>
          <select
            value={summaryDays}
            onChange={(e) => {
              setSummaryDays(parseInt(e.target.value));
            }}
            className="bg-gray-700 border border-gray-600 rounded px-3 py-1 text-white text-sm"
          >
            <option value="7">Last 7 days</option>
            <option value="14">Last 14 days</option>
            <option value="30">Last 30 days</option>
            <option value="90">Last 90 days</option>
          </select>
        </div>
      </div>

      {/* Summary stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <StatCard
          title="Total Events"
          value={summaryLoading ? '...' : (summary?.totalEvents || 0).toLocaleString()}
          icon="📊"
        />
        <StatCard
          title="Authentication Events"
          value={summaryLoading ? '...' : (summary?.eventsByCategory?.authentication || 0).toLocaleString()}
          icon="🔐"
          color="blue"
        />
        <StatCard
          title="Moderation Actions"
          value={summaryLoading ? '...' : (summary?.eventsByCategory?.moderation || 0).toLocaleString()}
          icon="🛡️"
          color="orange"
        />
        <StatCard
          title="Security Events"
          value={summaryLoading ? '...' : (summary?.eventsByCategory?.security || 0).toLocaleString()}
          icon="🚨"
          color="red"
        />
      </div>

      {/* Main content grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Timeline (2/3 width on large screens) */}
        <div className="lg:col-span-2">
          <AuditTimeline onViewDetails={handleViewDetails} />
        </div>

        {/* Sidebar (1/3 width on large screens) */}
        <div className="space-y-6">
          <CategoryBreakdown eventsByCategory={summary?.eventsByCategory} />
          <TopActors eventsByActor={summary?.eventsByActor} />
          <CriticalEvents events={summary?.recentCriticalEvents} />
        </div>
      </div>

      {/* Log detail modal */}
      <LogDetailModal log={selectedLog} onClose={handleCloseDetails} />
    </div>
  );
}
