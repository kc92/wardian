/**
 * Main App Component
 * React Router setup and layout
 */

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './store/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Navbar from './components/layout/Navbar';
import Sidebar from './components/layout/Sidebar';
import Footer from './components/layout/Footer';
import EmailVerificationBanner from './components/EmailVerificationBanner';
import useStore from './store/useStore';

// Public Pages
import Landing from './pages/Landing';
import Login from './pages/auth/Login';
import Signup from './pages/auth/Signup';
import VerifyEmail from './pages/auth/VerifyEmail';
import VerifyEmailSent from './pages/auth/VerifyEmailSent';
import ForgotPassword from './pages/auth/ForgotPassword';
import ResetPassword from './pages/auth/ResetPassword';

// Dashboard Pages
import Dashboard from './pages/Dashboard';
import Logs from './pages/Logs';
import ReviewQueue from './pages/ReviewQueue';
import APIKeys from './pages/APIKeys';
import ServerManagement from './pages/ServerManagement';
import PreFilterSettings from './pages/PreFilterSettings';
import Analytics from './pages/Analytics';
import PlayerList from './pages/PlayerList';
import PlayerDetailProfile from './pages/PlayerDetailProfile';
import Mutes from './pages/Mutes';
import Actions from './pages/Actions';
import AuditLog from './pages/AuditLog';
import Configuration from './pages/Configuration';
import Documentation from './pages/Documentation';
import Support from './pages/Support';
import Download from './pages/Download';

// Legal Pages
import PrivacyPolicy from './pages/legal/PrivacyPolicy';
import TermsOfService from './pages/legal/TermsOfService';
import CookiePolicy from './pages/legal/CookiePolicy';
import DataProcessingAgreement from './pages/legal/DataProcessingAgreement';
import AcceptableUsePolicy from './pages/legal/AcceptableUsePolicy';

// Main Layout
const Layout = ({ children }) => {
  const sidebarOpen = useStore((state) => state.sidebarOpen);

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Navbar />
      <EmailVerificationBanner />
      <Sidebar />
      <main
        className={`pt-16 flex-grow transition-all duration-300 ${
          sidebarOpen ? 'ml-64' : 'ml-0'
        }`}
      >
        <div className="p-6 max-w-7xl mx-auto">
          {children}
        </div>
      </main>
      <Footer />
    </div>
  );
};

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Public routes */}
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/verify-email" element={<VerifyEmail />} />
          <Route path="/verify-email-sent" element={<VerifyEmailSent />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />

          {/* Legal routes - public access */}
          <Route path="/privacy" element={<PrivacyPolicy />} />
          <Route path="/terms" element={<TermsOfService />} />
          <Route path="/cookie-policy" element={<CookiePolicy />} />
          <Route path="/dpa" element={<DataProcessingAgreement />} />
          <Route path="/acceptable-use" element={<AcceptableUsePolicy />} />

          {/* Dashboard routes - require auth and verification */}
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <Dashboard />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/logs"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <Logs />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/review"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <ReviewQueue />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/analytics"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <Analytics />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/players"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <PlayerList />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/players/:uuid"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <PlayerDetailProfile />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/mutes"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <Mutes />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/actions"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <Actions />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/audit"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <AuditLog />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/api-keys"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <APIKeys />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/servers"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <ServerManagement />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/servers/:serverId/prefilter"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <PreFilterSettings />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/config"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <Configuration />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/documentation"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <Documentation />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/support"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <Support />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/download"
            element={
              <ProtectedRoute requireAuth={true} requireVerified={true} requireSubscription={true}>
                <Layout>
                  <Download />
                </Layout>
              </ProtectedRoute>
            }
          />

          {/* Catch all - redirect to landing */}
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
