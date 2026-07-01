/**
 * Protected Route Component
 *
 * Protects routes based on authentication, verification, and subscription status.
 * Redirects users to appropriate pages based on their state.
 *
 * Protection levels:
 * - requireAuth: User must be logged in
 * - requireVerified: User must have verified email
 * - requireSubscription: User must have active/trial subscription
 */

import { Navigate } from 'react-router-dom';
import { useAuth } from '../store/AuthContext';

const ProtectedRoute = ({
  children,
  requireAuth = true,
  requireVerified = false,
  requireSubscription = false,
}) => {
  const { user, subscription, loading, isAuthenticated, isVerified, hasActiveSubscription } = useAuth();

  // Show loading state while checking auth
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-grass-600"></div>
      </div>
    );
  }

  // Check authentication
  if (requireAuth && !isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  // Check email verification
  if (requireVerified && !isVerified) {
    return <Navigate to="/verify-email-sent" replace />;
  }

  // Check subscription
  if (requireSubscription && !hasActiveSubscription) {
    return <Navigate to="/subscribe" replace />;
  }

  // All checks passed, render children
  return children;
};

export default ProtectedRoute;
