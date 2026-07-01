/**
 * Audit Log Hooks
 *
 * Provides hooks for fetching and managing audit logs:
 * - useAudit: Combined hook with all audit functionality
 * - useAuditLogs: Paginated audit log fetching
 * - useAuditSummary: Audit summary statistics
 * - useAuditExport: Export audit logs
 */

import { useState, useEffect, useCallback } from 'react';
import { auditAPI } from '../api/client';

/**
 * Hook for fetching paginated audit logs with filters
 *
 * @param {Object} initialFilters - Initial filter values
 * @returns {Object} - Logs data, loading state, error, and actions
 */
export function useAuditLogs(initialFilters = {}) {
  const [logs, setLogs] = useState([]);
  const [pagination, setPagination] = useState({
    page: 1,
    perPage: 50,
    total: 0,
    pages: 0,
  });
  const [filters, setFilters] = useState({
    category: null,
    action: null,
    actorEmail: null,
    targetType: null,
    targetId: null,
    success: null,
    serverId: null,
    startDate: null,
    endDate: null,
    search: null,
    ...initialFilters,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Fetch logs
  const fetchLogs = useCallback(async (page = 1) => {
    setLoading(true);
    setError(null);

    try {
      const params = {
        page,
        per_page: pagination.perPage,
      };

      // Add filters to params
      if (filters.category) params.category = filters.category;
      if (filters.action) params.action = filters.action;
      if (filters.actorEmail) params.actor_email = filters.actorEmail;
      if (filters.targetType) params.target_type = filters.targetType;
      if (filters.targetId) params.target_id = filters.targetId;
      if (filters.success !== null) params.success = filters.success;
      if (filters.serverId) params.server_id = filters.serverId;
      if (filters.startDate) params.start_date = filters.startDate;
      if (filters.endDate) params.end_date = filters.endDate;
      if (filters.search) params.search = filters.search;

      const response = await auditAPI.getLogs(params);

      if (response.data.success) {
        setLogs(response.data.logs);
        setPagination({
          page: response.data.pagination.page,
          perPage: response.data.pagination.per_page,
          total: response.data.pagination.total,
          pages: response.data.pagination.pages,
        });
      }
    } catch (err) {
      console.error('Failed to fetch audit logs:', err);
      setError(err.response?.data?.detail || 'Failed to fetch audit logs');
    } finally {
      setLoading(false);
    }
  }, [filters, pagination.perPage]);

  // Update filters
  const updateFilters = useCallback((newFilters) => {
    setFilters(prev => ({ ...prev, ...newFilters }));
  }, []);

  // Reset filters
  const resetFilters = useCallback(() => {
    setFilters({
      category: null,
      action: null,
      actorEmail: null,
      targetType: null,
      targetId: null,
      success: null,
      serverId: null,
      startDate: null,
      endDate: null,
      search: null,
    });
  }, []);

  // Go to page
  const goToPage = useCallback((page) => {
    fetchLogs(page);
  }, [fetchLogs]);

  // Refresh logs
  const refresh = useCallback(() => {
    fetchLogs(pagination.page);
  }, [fetchLogs, pagination.page]);

  // Initial fetch
  useEffect(() => {
    fetchLogs(1);
  }, [filters]); // Re-fetch when filters change

  return {
    logs,
    pagination,
    filters,
    loading,
    error,
    fetchLogs,
    updateFilters,
    resetFilters,
    goToPage,
    refresh,
  };
}

/**
 * Hook for fetching audit summary statistics
 *
 * @param {number} days - Number of days to summarize (default: 7)
 * @returns {Object} - Summary data, loading state, and error
 */
export function useAuditSummary(days = 7) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchSummary = useCallback(async (numDays = days) => {
    setLoading(true);
    setError(null);

    try {
      const response = await auditAPI.getSummary(numDays);

      if (response.data.success) {
        setSummary({
          periodStart: response.data.period_start,
          periodEnd: response.data.period_end,
          totalEvents: response.data.total_events,
          eventsByCategory: response.data.events_by_category,
          eventsByAction: response.data.events_by_action,
          eventsByActor: response.data.events_by_actor,
          recentCriticalEvents: response.data.recent_critical_events,
        });
      }
    } catch (err) {
      console.error('Failed to fetch audit summary:', err);
      setError(err.response?.data?.detail || 'Failed to fetch audit summary');
    } finally {
      setLoading(false);
    }
  }, [days]);

  // Initial fetch
  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  return {
    summary,
    loading,
    error,
    refresh: fetchSummary,
  };
}

/**
 * Hook for exporting audit logs
 *
 * @returns {Object} - Export function, loading state, and error
 */
export function useAuditExport() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const exportLogs = useCallback(async (filters = {}) => {
    setLoading(true);
    setError(null);

    try {
      const params = {};

      // Add filters to params
      if (filters.category) params.category = filters.category;
      if (filters.action) params.action = filters.action;
      if (filters.startDate) params.start_date = filters.startDate;
      if (filters.endDate) params.end_date = filters.endDate;
      if (filters.limit) params.limit = filters.limit;

      const response = await auditAPI.exportLogs(params);

      // Create download link
      const blob = new Blob([response.data], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;

      // Get filename from content-disposition header or generate one
      const contentDisposition = response.headers['content-disposition'];
      let filename = `audit_logs_${new Date().toISOString().slice(0, 10)}.csv`;
      if (contentDisposition) {
        const match = contentDisposition.match(/filename="?(.+)"?/);
        if (match) filename = match[1];
      }

      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      return { success: true };
    } catch (err) {
      console.error('Failed to export audit logs:', err);
      setError(err.response?.data?.detail || 'Failed to export audit logs');
      return { success: false, error: err };
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    exportLogs,
    loading,
    error,
  };
}

/**
 * Hook for fetching single audit log detail
 *
 * @param {number} logId - Audit log ID
 * @returns {Object} - Log data, loading state, and error
 */
export function useAuditLogDetail(logId) {
  const [log, setLog] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchLog = useCallback(async () => {
    if (!logId) return;

    setLoading(true);
    setError(null);

    try {
      const response = await auditAPI.getLogDetail(logId);

      if (response.data.success) {
        setLog(response.data.log);
      }
    } catch (err) {
      console.error('Failed to fetch audit log detail:', err);
      setError(err.response?.data?.detail || 'Failed to fetch audit log detail');
    } finally {
      setLoading(false);
    }
  }, [logId]);

  useEffect(() => {
    fetchLog();
  }, [fetchLog]);

  return {
    log,
    loading,
    error,
    refresh: fetchLog,
  };
}

/**
 * Hook for fetching available filter options
 *
 * @returns {Object} - Categories, actions, loading states
 */
export function useAuditFilters() {
  const [categories, setCategories] = useState([]);
  const [actions, setActions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchFilters = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const [categoriesRes, actionsRes] = await Promise.all([
        auditAPI.getCategories(),
        auditAPI.getActions(),
      ]);

      if (categoriesRes.data.success) {
        setCategories(categoriesRes.data.categories);
      }
      if (actionsRes.data.success) {
        setActions(actionsRes.data.actions);
      }
    } catch (err) {
      console.error('Failed to fetch filter options:', err);
      setError(err.response?.data?.detail || 'Failed to fetch filter options');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchFilters();
  }, [fetchFilters]);

  return {
    categories,
    actions,
    loading,
    error,
    refresh: fetchFilters,
  };
}

/**
 * Combined hook with all audit functionality
 */
export function useAudit(options = {}) {
  const { initialFilters = {}, summaryDays = 7 } = options;

  const logs = useAuditLogs(initialFilters);
  const summary = useAuditSummary(summaryDays);
  const exportHook = useAuditExport();
  const filterOptions = useAuditFilters();

  return {
    // Logs
    logs: logs.logs,
    pagination: logs.pagination,
    filters: logs.filters,
    logsLoading: logs.loading,
    logsError: logs.error,
    fetchLogs: logs.fetchLogs,
    updateFilters: logs.updateFilters,
    resetFilters: logs.resetFilters,
    goToPage: logs.goToPage,
    refreshLogs: logs.refresh,

    // Summary
    summary: summary.summary,
    summaryLoading: summary.loading,
    summaryError: summary.error,
    refreshSummary: summary.refresh,

    // Export
    exportLogs: exportHook.exportLogs,
    exportLoading: exportHook.loading,
    exportError: exportHook.error,

    // Filter Options
    categories: filterOptions.categories,
    availableActions: filterOptions.actions,
    filterOptionsLoading: filterOptions.loading,
  };
}

export default useAudit;
