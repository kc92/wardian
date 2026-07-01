/**
 * Email Verification Banner
 * Shows at top of dashboard if email not verified
 * Cannot be dismissed until email is verified
 */

import { useState } from 'react';
import { useAuth } from '../store/AuthContext';
import { authAPI } from '../api/client';

const EmailVerificationBanner = () => {
  const { user, isVerified } = useAuth();
  const [resending, setResending] = useState(false);
  const [resent, setResent] = useState(false);

  // Don't show if user is verified
  if (isVerified) {
    return null;
  }

  const handleResendEmail = async () => {
    setResending(true);

    try {
      await authAPI.resendVerificationEmail();
      setResent(true);
      setTimeout(() => setResent(false), 5000);
    } catch (err) {
      console.error('Failed to resend verification email:', err);
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="bg-yellow-50 border-b border-yellow-200 px-4 py-3">
      <div className="max-w-7xl mx-auto flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-3">
          <svg
            className="w-5 h-5 text-yellow-600 flex-shrink-0"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
            />
          </svg>
          <div>
            <p className="text-sm font-medium text-yellow-800">
              ⚠️ Please verify your email address to continue
            </p>
            <p className="text-xs text-yellow-700 mt-0.5">
              We sent a verification email to <span className="font-semibold">{user?.email}</span>
            </p>
          </div>
        </div>

        <button
          onClick={handleResendEmail}
          disabled={resending || resent}
          className="text-sm font-medium text-yellow-800 hover:text-yellow-900 underline disabled:opacity-50 disabled:no-underline"
        >
          {resending ? 'Sending...' : resent ? 'Email sent!' : 'Resend email'}
        </button>
      </div>
    </div>
  );
};

export default EmailVerificationBanner;
