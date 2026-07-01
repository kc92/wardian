/**
 * Zustand Global State Store
 * Manages application state for dashboard
 */

import { create } from 'zustand';

const useStore = create((set, get) => ({
  // ============================================================================
  // USER STATE
  // ============================================================================
  user: null,
  apiKey: localStorage.getItem('api_key') || null,

  setUser: (user) => set({ user }),
  setApiKey: (apiKey) => {
    localStorage.setItem('api_key', apiKey);
    set({ apiKey });
  },
  clearAuth: () => {
    localStorage.removeItem('api_key');
    set({ user: null, apiKey: null });
  },

  // ============================================================================
  // DASHBOARD DATA
  // ============================================================================
  overviewData: null,
  logsData: null,
  analyticsData: null,
  configData: null,
  usageData: null,

  setOverviewData: (data) => set({ overviewData: data }),
  setLogsData: (data) => set({ logsData: data }),
  setAnalyticsData: (data) => set({ analyticsData: data }),
  setConfigData: (data) => set({ configData: data }),
  setUsageData: (data) => set({ usageData: data }),

  // ============================================================================
  // LOADING STATES
  // ============================================================================
  loading: {
    overview: false,
    logs: false,
    analytics: false,
    config: false,
    usage: false,
  },

  setLoading: (key, value) =>
    set((state) => ({
      loading: { ...state.loading, [key]: value },
    })),

  // ============================================================================
  // ERROR STATES
  // ============================================================================
  errors: {
    overview: null,
    logs: null,
    analytics: null,
    config: null,
    usage: null,
  },

  setError: (key, error) =>
    set((state) => ({
      errors: { ...state.errors, [key]: error },
    })),

  clearError: (key) =>
    set((state) => ({
      errors: { ...state.errors, [key]: null },
    })),

  // ============================================================================
  // UI STATE
  // ============================================================================
  sidebarOpen: true,
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),

  currentPage: 'dashboard',
  setCurrentPage: (page) => set({ currentPage: page }),

  // Filter states for logs page
  logsFilters: {
    limit: 50,
    offset: 0,
    filter: 'all',
    player: null,
    startDate: null,
    endDate: null,
  },

  setLogsFilters: (filters) =>
    set((state) => ({
      logsFilters: { ...state.logsFilters, ...filters },
    })),

  resetLogsFilters: () =>
    set({
      logsFilters: {
        limit: 50,
        offset: 0,
        filter: 'all',
        player: null,
        startDate: null,
        endDate: null,
      },
    }),

  // Analytics filters
  analyticsFilters: {
    period: '7d',
    granularity: 'day',
  },

  setAnalyticsFilters: (filters) =>
    set((state) => ({
      analyticsFilters: { ...state.analyticsFilters, ...filters },
    })),

  // ============================================================================
  // SERVER MANAGEMENT
  // ============================================================================
  // Selected server (null = "All Servers" aggregate view)
  selectedServerId: localStorage.getItem('selectedServerId') ? parseInt(localStorage.getItem('selectedServerId')) : null,

  // List of user's servers
  servers: [],

  // Server status map (server_id -> status)
  serverStatus: {},

  setSelectedServer: (serverId) => {
    if (serverId === null) {
      localStorage.removeItem('selectedServerId');
    } else {
      localStorage.setItem('selectedServerId', serverId.toString());
    }
    set({ selectedServerId: serverId });
  },

  setServers: (servers) => set({ servers }),

  updateServerStatus: (serverId, status) =>
    set((state) => ({
      serverStatus: { ...state.serverStatus, [serverId]: status },
    })),

  addServer: (server) =>
    set((state) => ({
      servers: [...state.servers, server],
    })),

  updateServer: (serverId, updates) =>
    set((state) => ({
      servers: state.servers.map(s => s.id === serverId ? { ...s, ...updates } : s),
    })),

  removeServer: (serverId) =>
    set((state) => ({
      servers: state.servers.filter(s => s.id !== serverId),
      // If deleted server was selected, reset to "All Servers"
      selectedServerId: state.selectedServerId === serverId ? null : state.selectedServerId,
    })),

  // ============================================================================
  // HELPER FUNCTIONS
  // ============================================================================
  resetAllData: () =>
    set({
      overviewData: null,
      logsData: null,
      analyticsData: null,
      configData: null,
      usageData: null,
      errors: {
        overview: null,
        logs: null,
        analytics: null,
        config: null,
        usage: null,
      },
    }),
}));

export default useStore;
