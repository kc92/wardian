/**
 * API Client Module
 * Axios instance with authentication and error handling
 */

import axios from 'axios';

// API base URL - change to production URL when deploying
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Create axios instance
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - add auth token
apiClient.interceptors.request.use(
  (config) => {
    // Check for JWT token first (new SaaS system), fallback to API key (legacy)
    const jwtToken = localStorage.getItem('jwt_token');
    const apiKey = localStorage.getItem('api_key');

    if (jwtToken) {
      config.headers.Authorization = `Bearer ${jwtToken}`;
    } else if (apiKey) {
      config.headers.Authorization = `Bearer ${apiKey}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Helper function to extract error message from various response formats
const getErrorMessage = (data) => {
  return data?.detail || data?.error || data?.message || data?.errors?.[0]?.message || 'Unknown error';
};

// Response interceptor - handle errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const endpoint = error.config?.url || 'unknown endpoint';

    if (error.response) {
      // Server responded with error status
      const { status, data } = error.response;

      if (status === 401) {
        // Unauthorized - let the component/route handle this
        // Only clear tokens if the error explicitly says token is invalid
        const detail = typeof data?.detail === 'string' ? data.detail.toLowerCase() : '';
        if (detail.includes('invalid') || detail.includes('expired') || detail.includes('revoked')) {
          localStorage.removeItem('jwt_token');
          localStorage.removeItem('api_key');
          // Don't redirect here - let React Router and ProtectedRoute handle it
          // This preserves app state and prevents logout loops
        }
      } else if (status === 403) {
        // Forbidden - log but don't redirect (let component handle)
        console.warn('Access forbidden:', endpoint, getErrorMessage(data));
      } else if (status >= 500) {
        console.error('Server error:', endpoint, status, getErrorMessage(data));
      }
    } else if (error.request) {
      // Request made but no response
      console.error('Network error:', endpoint, 'No response from server');
    } else {
      // Something else happened
      console.error('Request error:', endpoint, error.message);
    }

    return Promise.reject(error);
  }
);

// ============================================================================
// API FUNCTIONS
// ============================================================================

/**
 * Dashboard API functions
 */
export const dashboardAPI = {
  // Get overview statistics
  getOverview: (period = '24h', server_id = null) => {
    const params = { period };
    if (server_id) params.server_id = server_id;
    return apiClient.get(`/api/dashboard/overview`, { params });
  },

  // Get recent logs (supports server_id filtering)
  getRecentLogs: (params = {}) =>
    apiClient.get(`/api/dashboard/recent-logs`, { params }),

  // Get analytics data
  getAnalytics: (period = '7d', granularity = 'day', server_id = null) => {
    const params = { period, granularity };
    if (server_id) params.server_id = server_id;
    return apiClient.get(`/api/dashboard/analytics`, { params });
  },

  // Get player profile
  getPlayerProfile: (uuid) =>
    apiClient.get(`/api/dashboard/player/${uuid}`),

  // Get configuration
  getConfig: () =>
    apiClient.get(`/api/dashboard/config`),

  // Update configuration
  updateConfig: (configData) =>
    apiClient.put(`/api/dashboard/config`, configData),

  // Get usage statistics
  getUsage: () =>
    apiClient.get(`/api/dashboard/usage`),

  // Get performance metrics
  getPerformance: (period = '24h') =>
    apiClient.get(`/api/dashboard/performance`, { params: { period } }),

  // Health check
  healthCheck: () =>
    apiClient.get(`/api/dashboard/health`),
};

/**
 * Manual Review API functions
 */
export const reviewAPI = {
  // Get pending reviews
  getPendingReviews: (params = {}) =>
    apiClient.get(`/v1/review/pending`, { params }),

  // Get review details
  getReviewDetails: (reviewId) =>
    apiClient.get(`/v1/review/${reviewId}`),

  // Approve review (execute AI recommendation)
  approveReview: (reviewId, data) =>
    apiClient.post(`/v1/review/${reviewId}/approve`, data),

  // Reject/dismiss review
  rejectReview: (reviewId, data) =>
    apiClient.post(`/v1/review/${reviewId}/reject`, data),

  // Customize action
  customizeReview: (reviewId, data) =>
    apiClient.post(`/v1/review/${reviewId}/customize`, data),
};

/**
 * Account Management API functions
 */
export const accountAPI = {
  // Create new API key
  createApiKey: (data) =>
    apiClient.post(`/v1/account/keys`, data),

  // List API keys
  listApiKeys: (params = {}) =>
    apiClient.get(`/v1/account/keys`, { params }),

  // Update API key metadata
  updateApiKey: (keyId, data) =>
    apiClient.patch(`/v1/account/keys/${keyId}`, data),

  // Revoke API key
  revokeApiKey: (keyId) =>
    apiClient.delete(`/v1/account/keys/${keyId}`),
};

/**
 * Authentication API functions (JWT-based SaaS)
 */
export const authAPI = {
  // Register new user
  register: (email, password) =>
    apiClient.post(`/v1/auth/register`, { email, password }),

  // Login with email/password
  login: (email, password) =>
    apiClient.post(`/v1/auth/login`, { email, password }),

  // Verify email with token
  verifyEmail: (token) =>
    apiClient.post(`/v1/auth/verify-email`, { token }),

  // Resend verification email
  resendVerificationEmail: () =>
    apiClient.post(`/v1/auth/resend-verification`),

  // Request password reset
  forgotPassword: (email) =>
    apiClient.post(`/v1/auth/forgot-password`, { email }),

  // Reset password with token
  resetPassword: (token, newPassword) =>
    apiClient.post(`/v1/auth/reset-password`, { token, new_password: newPassword }),

  // Get current user info
  getCurrentUser: () =>
    apiClient.get(`/v1/auth/me`),

  // Token management
  setToken: (token) => {
    localStorage.setItem('jwt_token', token);
  },

  getToken: () => {
    return localStorage.getItem('jwt_token');
  },

  clearToken: () => {
    localStorage.removeItem('jwt_token');
    localStorage.removeItem('api_key'); // Clear legacy API key too
  },

  isAuthenticated: () => {
    return !!localStorage.getItem('jwt_token') || !!localStorage.getItem('api_key');
  },
};

/**
 * Usage Limit API functions
 */
export const usageAPI = {
  // Check if over monthly message limit
  checkLimit: () =>
    apiClient.get(`/api/usage/check-limit`),

  // Get detailed current period usage
  getCurrentPeriod: () =>
    apiClient.get(`/api/usage/current-period`),
};

/**
 * Player Management API functions
 */
export const playerAPI = {
  // List all players with optional filtering, search, and pagination
  listPlayers: (params = {}) =>
    apiClient.get(`/api/players`, { params }),

  // Get detailed player profile with violation history
  getPlayerProfile: (uuid) =>
    apiClient.get(`/api/players/${uuid}`),

  // Ban a player
  banPlayer: (uuid, data) =>
    apiClient.post(`/api/players/${uuid}/ban`, data),

  // Unban a player
  unbanPlayer: (uuid) =>
    apiClient.delete(`/api/players/${uuid}/ban`),

  // Mute a player
  mutePlayer: (uuid, data) =>
    apiClient.post(`/api/players/${uuid}/mute`, data),

  // Unmute a player
  unmutePlayer: (uuid) =>
    apiClient.delete(`/api/players/${uuid}/mute`),

  // Get player mute history
  getMuteHistory: (uuid, params = {}) =>
    apiClient.get(`/api/players/${uuid}/mute-history`, { params }),

  // Add admin note to player
  addNote: (uuid, data) =>
    apiClient.post(`/api/players/${uuid}/notes`, data),

  // Add tag to player
  addTag: (uuid, data) =>
    apiClient.post(`/api/players/${uuid}/tags`, data),

  // Remove tag from player
  removeTag: (uuid, tagName) =>
    apiClient.delete(`/api/players/${uuid}/tags/${encodeURIComponent(tagName)}`),
};

/**
 * Server Management API functions
 */
export const serverAPI = {
  // List all servers for the authenticated user
  listServers: (params = {}) =>
    apiClient.get(`/api/servers`, { params }),

  // Get detailed server information
  getServer: (serverId) =>
    apiClient.get(`/api/servers/${serverId}`),

  // Create a new server
  createServer: (data) =>
    apiClient.post(`/api/servers`, data),

  // Update server details
  updateServer: (serverId, data) =>
    apiClient.put(`/api/servers/${serverId}`, data),

  // Delete a server
  deleteServer: (serverId) =>
    apiClient.delete(`/api/servers/${serverId}`),

  // Update server configuration
  updateServerConfig: (serverId, data) =>
    apiClient.put(`/api/servers/${serverId}/config`, data),

  // Ping server (update last_ping timestamp)
  pingServer: (serverId) =>
    apiClient.post(`/api/servers/${serverId}/ping`),
};

/**
 * Mute Management API functions
 */
export const muteAPI = {
  // List all active mutes
  listActiveMutes: (params = {}) =>
    apiClient.get(`/api/mutes/active`, { params }),
};

/**
 * Action Management API functions
 */
export const actionAPI = {
  // List all actions (pending, completed, failed) for dashboard
  listActions: (params = {}) =>
    apiClient.get(`/api/v1/actions/dashboard/list`, { params }),

  // Cancel a pending action
  cancelAction: (actionId) =>
    apiClient.delete(`/api/v1/actions/dashboard/${actionId}/cancel`),

  // Execute action from dashboard (creates and pushes to plugin)
  executeAction: (data) =>
    apiClient.post(`/api/v1/actions/dashboard/execute`, data),

  // Get plugin status for all servers
  getPluginStatus: () =>
    apiClient.get(`/api/v1/actions/dashboard/plugin-status`),

  // Get plugin status for specific server
  getServerPluginStatus: (serverIdentifier) =>
    apiClient.get(`/api/v1/actions/dashboard/plugin-status/${serverIdentifier}`),
};

/**
 * Audit Log API functions
 */
export const auditAPI = {
  // Get paginated audit logs with filters
  getLogs: (params = {}) =>
    apiClient.get(`/api/audit/logs`, { params }),

  // Get single audit log detail
  getLogDetail: (logId) =>
    apiClient.get(`/api/audit/logs/${logId}`),

  // Get audit summary statistics
  getSummary: (days = 7) =>
    apiClient.get(`/api/audit/summary`, { params: { days } }),

  // Export audit logs as CSV
  exportLogs: (params = {}) =>
    apiClient.get(`/api/audit/export`, {
      params,
      responseType: 'blob',
    }),

  // Get available categories
  getCategories: () =>
    apiClient.get(`/api/audit/categories`),

  // Get available actions
  getActions: () =>
    apiClient.get(`/api/audit/actions`),
};

/**
 * Pre-Filter Configuration API functions
 */
export const preFilterAPI = {
  // Get effective pre-filter configuration for a server
  getServerConfig: (serverId) =>
    apiClient.get(`/api/servers/${serverId}/prefilter-config`),

  // Update pre-filter configuration for a server
  updateServerConfig: (serverId, data) =>
    apiClient.put(`/api/servers/${serverId}/prefilter-config`, data),

  // Reset server pre-filter config to inherit from customer defaults
  resetServerConfig: (serverId) =>
    apiClient.delete(`/api/servers/${serverId}/prefilter-config`),

  // Test a message against pre-filter rules
  testMessage: (data) =>
    apiClient.post(`/api/prefilter/test`, data),

  // Get list of all game-specific spam patterns
  getGamePatterns: () =>
    apiClient.get(`/api/prefilter/patterns`),

  // Get URL whitelist entries
  getUrlWhitelist: (params = {}) =>
    apiClient.get(`/api/url-whitelist`, { params }),

  // Add a domain to the URL whitelist
  addUrlWhitelist: (gameType, data) =>
    apiClient.post(`/api/url-whitelist?game_type=${gameType}`, data),

  // Remove a domain from the URL whitelist
  removeUrlWhitelist: (entryId) =>
    apiClient.delete(`/api/url-whitelist/${entryId}`),
};

export default apiClient;
