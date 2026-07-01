/**
 * Auth Context - Manages user authentication and subscription state
 *
 * Provides:
 * - User state (id, email, verified)
 * - Subscription state (tier, status, usage)
 * - Authentication methods (login, logout, register)
 * - Auto-load user on mount
 */

import { createContext, useContext, useState, useEffect } from 'react';
import { authAPI } from '../api/client';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [subscription, setSubscription] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Load user on mount if token exists
  useEffect(() => {
    const loadUser = async () => {
      if (!authAPI.isAuthenticated()) {
        setLoading(false);
        return;
      }

      try {
        // Fetch user info
        const userResponse = await authAPI.getCurrentUser();
        setUser(userResponse.data);

        // Self-host: every account is treated as an unlimited/free tier.
      } catch (err) {
        console.error('Failed to load user:', err);
        // If token is invalid, clear it
        if (err.response?.status === 401) {
          authAPI.clearToken();
          setUser(null);
          setSubscription(null);
        }
      } finally {
        setLoading(false);
      }
    };

    loadUser();
  }, []);

  // Register new user
  const register = async (email, password) => {
    try {
      const response = await authAPI.register(email, password);
      const { access_token, user: userData } = response.data;

      // Store token
      authAPI.setToken(access_token);

      // Update state
      setUser(userData);
      setError(null);

      return { success: true, user: userData };
    } catch (err) {
      const message = err.response?.data?.detail || 'Registration failed';
      setError(message);
      return { success: false, error: message };
    }
  };

  // Login user
  const login = async (email, password) => {
    try {
      const response = await authAPI.login(email, password);
      const { access_token, user: userData } = response.data;

      // Store token
      authAPI.setToken(access_token);

      // Update state
      setUser(userData);
      setError(null);

      return { success: true, user: userData };
    } catch (err) {
      const message = err.response?.data?.detail || 'Login failed';
      setError(message);
      return { success: false, error: message };
    }
  };

  // Logout user
  const logout = () => {
    authAPI.clearToken();
    setUser(null);
    setSubscription(null);
    setError(null);
  };

  // Refresh user data
  const refreshUser = async () => {
    try {
      const response = await authAPI.getCurrentUser();
      setUser(response.data);
    } catch (err) {
      console.error('Failed to refresh user:', err);
    }
  };

  // Refresh subscription data (self-host: no-op, unlimited access)
  const refreshSubscription = async () => {
    // Subscriptions are not used in the self-hosted build.
  };

  const value = {
    user,
    subscription,
    loading,
    error,
    register,
    login,
    logout,
    refreshUser,
    refreshSubscription,
    isAuthenticated: !!user,
    isVerified: !!user?.verified,
    // Self-host: every authenticated account has unlimited access.
    hasActiveSubscription: true,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

// Custom hook to use auth context
export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export default AuthContext;
