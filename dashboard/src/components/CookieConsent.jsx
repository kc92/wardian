/**
 * Cookie Consent Banner
 * EU GDPR-compliant cookie consent component
 *
 * Shows a banner to users asking for cookie consent.
 * Essential cookies are always allowed; non-essential require consent.
 */

import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';

const CookieConsent = () => {
  const [showBanner, setShowBanner] = useState(false);
  const [showDetails, setShowDetails] = useState(false);

  // Cookie consent storage key
  const CONSENT_KEY = 'wardian_cookie_consent';

  useEffect(() => {
    // Check if user has already made a choice
    const consent = localStorage.getItem(CONSENT_KEY);
    if (!consent) {
      // Show banner after a short delay for better UX
      setTimeout(() => setShowBanner(true), 1000);
    }
  }, []);

  const handleAcceptAll = () => {
    // Store consent for all cookies
    const consent = {
      essential: true,
      functional: true,
      analytics: false, // We don't currently use analytics, but prepare for future
      timestamp: new Date().toISOString(),
    };
    localStorage.setItem(CONSENT_KEY, JSON.stringify(consent));
    setShowBanner(false);
  };

  const handleAcceptEssential = () => {
    // Store consent for essential cookies only
    const consent = {
      essential: true,
      functional: false,
      analytics: false,
      timestamp: new Date().toISOString(),
    };
    localStorage.setItem(CONSENT_KEY, JSON.stringify(consent));
    setShowBanner(false);
  };

  if (!showBanner) {
    return null;
  }

  return (
    <div className="fixed bottom-0 left-0 right-0 z-50 bg-white border-t-2 border-gray-200 shadow-2xl">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
        {!showDetails ? (
          // Simple view
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="flex-1">
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                We value your privacy
              </h3>
              <p className="text-sm text-gray-600">
                We use cookies to provide essential functionality and improve your experience.
                Essential cookies are required for the site to work and cannot be disabled.
                You can choose to accept or reject optional cookies.{' '}
                <Link to="/cookie-policy" className="text-grass-600 hover:text-grass-700 underline">
                  Learn more about our cookies
                </Link>
              </p>
            </div>
            <div className="flex flex-col sm:flex-row gap-2 w-full sm:w-auto">
              <button
                onClick={() => setShowDetails(true)}
                className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-grass-500 transition-colors"
              >
                Customize
              </button>
              <button
                onClick={handleAcceptEssential}
                className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-grass-500 transition-colors"
              >
                Essential Only
              </button>
              <button
                onClick={handleAcceptAll}
                className="px-4 py-2 text-sm font-medium text-white bg-grass-600 rounded-md hover:bg-grass-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-grass-500 transition-colors"
              >
                Accept All
              </button>
            </div>
          </div>
        ) : (
          // Detailed view with individual cookie categories
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-gray-900">
                Cookie Preferences
              </h3>
              <button
                onClick={() => setShowDetails(false)}
                className="text-gray-400 hover:text-gray-600 transition-colors"
                aria-label="Close detailed view"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <p className="text-sm text-gray-600">
              Choose which cookies you want to accept. Essential cookies are required and cannot be disabled.
            </p>

            <div className="space-y-3">
              {/* Essential Cookies */}
              <div className="flex items-start justify-between p-3 bg-gray-50 rounded-lg">
                <div className="flex-1">
                  <div className="flex items-center">
                    <h4 className="text-sm font-semibold text-gray-900">Essential Cookies</h4>
                    <span className="ml-2 inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-200 text-gray-800">
                      Always Active
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-gray-600">
                    Required for authentication, security, and core functionality. These cannot be disabled.
                  </p>
                </div>
                <div className="ml-4">
                  <input
                    type="checkbox"
                    checked={true}
                    disabled
                    className="h-4 w-4 text-grass-600 border-gray-300 rounded opacity-50 cursor-not-allowed"
                  />
                </div>
              </div>

              {/* Functional Cookies */}
              <div className="flex items-start justify-between p-3 bg-white border border-gray-200 rounded-lg">
                <div className="flex-1">
                  <div className="flex items-center">
                    <h4 className="text-sm font-semibold text-gray-900">Functional Cookies</h4>
                    <span className="ml-2 inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-800">
                      Recommended
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-gray-600">
                    Remember your preferences like dashboard layout, theme, and language settings.
                  </p>
                </div>
                <div className="ml-4">
                  <input
                    type="checkbox"
                    id="functional"
                    defaultChecked
                    className="h-4 w-4 text-grass-600 focus:ring-grass-500 border-gray-300 rounded"
                  />
                </div>
              </div>

              {/* Analytics Cookies */}
              <div className="flex items-start justify-between p-3 bg-white border border-gray-200 rounded-lg opacity-50">
                <div className="flex-1">
                  <div className="flex items-center">
                    <h4 className="text-sm font-semibold text-gray-900">Analytics Cookies</h4>
                    <span className="ml-2 inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-200 text-gray-600">
                      Not Currently Used
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-gray-600">
                    Help us understand how you use the service to improve it. We don't currently use analytics cookies.
                  </p>
                </div>
                <div className="ml-4">
                  <input
                    type="checkbox"
                    id="analytics"
                    disabled
                    className="h-4 w-4 text-grass-600 border-gray-300 rounded opacity-50 cursor-not-allowed"
                  />
                </div>
              </div>
            </div>

            <div className="flex flex-col sm:flex-row gap-2 pt-3 border-t border-gray-200">
              <button
                onClick={handleAcceptEssential}
                className="flex-1 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-grass-500 transition-colors"
              >
                Save Preferences
              </button>
              <button
                onClick={handleAcceptAll}
                className="flex-1 px-4 py-2 text-sm font-medium text-white bg-grass-600 rounded-md hover:bg-grass-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-grass-500 transition-colors"
              >
                Accept All Cookies
              </button>
            </div>

            <p className="text-xs text-gray-500 text-center">
              You can change your preferences at any time in your{' '}
              <Link to="/settings" className="text-grass-600 hover:text-grass-700 underline">
                account settings
              </Link>
              {' '}or by clearing your browser cookies.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default CookieConsent;
