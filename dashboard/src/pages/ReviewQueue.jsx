/**
 * Manual Review Queue Page
 *
 * Displays pending moderation reviews that require human judgment.
 * Allows admins to approve, reject, or customize AI recommendations.
 */

import { useEffect, useState, useRef } from 'react';
import { reviewAPI } from '../api/client';
import { useAuth } from '../store/AuthContext';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import { format } from 'date-fns';

const ReviewQueue = () => {
  const { user } = useAuth();
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [totalReviews, setTotalReviews] = useState(0);
  const [selectedReview, setSelectedReview] = useState(null);
  const [showDetailModal, setShowDetailModal] = useState(false);
  const [showActionModal, setShowActionModal] = useState(false);
  const [actionType, setActionType] = useState(null); // 'approve', 'reject', 'customize'
  const [actionData, setActionData] = useState({ reviewed_by: '', comments: '', custom_action: 'warn' });
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);
  const pollingInterval = useRef(null);

  // Pagination
  const [limit] = useState(20);
  const [offset, setOffset] = useState(0);

  // Set up polling for real-time updates
  useEffect(() => {
    fetchPendingReviews();

    // Poll every 30 seconds for new reviews
    pollingInterval.current = setInterval(() => {
      fetchPendingReviews(true); // silent refresh
    }, 30000);

    return () => {
      if (pollingInterval.current) {
        clearInterval(pollingInterval.current);
      }
    };
  }, [offset]);

  // Pre-fill reviewed_by from auth
  useEffect(() => {
    if (user?.email) {
      setActionData(prev => ({ ...prev, reviewed_by: user.email }));
    }
  }, [user]);

  const fetchPendingReviews = async (silent = false) => {
    try {
      if (!silent) {
        setLoading(true);
        setError(null);
      }
      const response = await reviewAPI.getPendingReviews({ limit, offset });
      setReviews(response.data.reviews);
      setTotalReviews(response.data.total);
      setLastUpdated(new Date());
    } catch (error) {
      console.error('[ReviewQueue] Failed to fetch pending reviews:', error);

      // Only show error for non-silent fetches
      if (!silent) {
        if (error.response?.status === 401) {
          setError('Authentication failed. Please log in again.');
        } else if (error.response?.status === 403) {
          setError('Access denied. Please check your permissions.');
        } else if (error.response?.data?.detail) {
          setError(error.response.data.detail);
        } else {
          setError('Failed to load pending reviews. Please try again.');
        }
      }
    } finally {
      if (!silent) {
        setLoading(false);
      }
    }
  };

  // Skip current review (move to end of queue or close modal)
  const handleSkip = () => {
    closeDetailModal();
    // Optionally could call API to mark as skipped
    setSuccessMessage('Review skipped. You can come back to it later.');
    setTimeout(() => setSuccessMessage(null), 3000);
  };

  const openDetailModal = async (review) => {
    try {
      setLoading(true);
      const response = await reviewAPI.getReviewDetails(review.id);
      setSelectedReview(response.data);
      setShowDetailModal(true);
    } catch (error) {
      console.error('Failed to fetch review details:', error);
      setError('Failed to load review details.');
    } finally {
      setLoading(false);
    }
  };

  const closeDetailModal = () => {
    setShowDetailModal(false);
    setSelectedReview(null);
  };

  const openActionModal = (type) => {
    setActionType(type);
    setShowActionModal(true);
    setActionData({ ...actionData, comments: '', custom_action: 'warn' });
  };

  const closeActionModal = () => {
    setShowActionModal(false);
    setActionType(null);
    setActionData({ ...actionData, comments: '', custom_action: 'warn' });
  };

  const handleAction = async () => {
    if (!selectedReview) return;

    try {
      setActionLoading(true);
      setError(null);

      let response;
      switch (actionType) {
        case 'approve':
          response = await reviewAPI.approveReview(selectedReview.id, {
            reviewed_by: actionData.reviewed_by,
            comments: actionData.comments || undefined
          });
          break;
        case 'reject':
          response = await reviewAPI.rejectReview(selectedReview.id, {
            reviewed_by: actionData.reviewed_by,
            comments: actionData.comments || undefined
          });
          break;
        case 'customize':
          response = await reviewAPI.customizeReview(selectedReview.id, {
            reviewed_by: actionData.reviewed_by,
            custom_action: actionData.custom_action,
            comments: actionData.comments || undefined
          });
          break;
      }

      // Show success message
      setSuccessMessage(response.data.message);

      // Close modals
      closeActionModal();
      closeDetailModal();

      // Refresh the review list
      fetchPendingReviews();

      // Clear success message after 3 seconds
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (error) {
      console.error('Failed to perform action:', error);
      setError(error.response?.data?.detail || 'Failed to perform action. Please try again.');
    } finally {
      setActionLoading(false);
    }
  };

  const getActionColor = (action) => {
    const colors = {
      warn: 'bg-yellow-100 text-yellow-800',
      mute: 'bg-orange-100 text-orange-800',
      kick: 'bg-red-100 text-red-800',
      ban: 'bg-red-200 text-red-900',
      none: 'bg-gray-100 text-gray-800',
    };
    return colors[action] || 'bg-gray-100 text-gray-800';
  };

  const getSeverityColor = (severity) => {
    if (severity >= 8) return 'text-red-600 font-semibold';
    if (severity >= 5) return 'text-orange-600 font-medium';
    return 'text-yellow-600';
  };

  const getConfidenceColor = (confidence) => {
    if (confidence >= 0.8) return 'text-green-600';
    if (confidence >= 0.6) return 'text-yellow-600';
    return 'text-red-600';
  };

  if (loading && reviews.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Manual Review Queue</h1>
          <p className="mt-2 text-gray-600">
            Review flagged moderation decisions requiring human judgment
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="text-right">
            <div className="text-2xl font-bold text-indigo-600">{totalReviews}</div>
            <div className="text-sm text-gray-500">Pending Reviews</div>
            {lastUpdated && (
              <div className="text-xs text-gray-400">
                Updated {format(lastUpdated, 'HH:mm:ss')}
              </div>
            )}
          </div>
          <button
            onClick={() => fetchPendingReviews(false)}
            className="btn btn-secondary"
            disabled={loading}
          >
            {loading ? 'Refreshing...' : 'Refresh'}
          </button>
        </div>
      </div>

      {/* Success Message */}
      {successMessage && (
        <div className="bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-lg flex items-center">
          <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
          </svg>
          {successMessage}
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-800 px-4 py-3 rounded-lg flex items-center justify-between">
          <div className="flex items-center">
            <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
            </svg>
            {error}
          </div>
          <button onClick={() => setError(null)} className="text-red-600 hover:text-red-800" aria-label="Dismiss error">
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
            </svg>
          </button>
        </div>
      )}

      {/* Reviews List */}
      {reviews.length === 0 ? (
        <Card>
          <div className="text-center py-12">
            <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <h3 className="mt-2 text-lg font-medium text-gray-900">No Pending Reviews</h3>
            <p className="mt-1 text-sm text-gray-500">
              All moderation decisions have been reviewed. Great job!
            </p>
          </div>
        </Card>
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Created
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Player
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Message
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    AI Assessment
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Recommended Action
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {reviews.map((review) => (
                  <tr key={review.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {format(new Date(review.created_at), 'MMM d, HH:mm')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm font-medium text-gray-900">{review.player_name || 'Unknown'}</div>
                      <div className="text-xs text-gray-500">{review.player_uuid.slice(0, 8)}...</div>
                    </td>
                    <td className="px-6 py-4 max-w-md">
                      <div className="text-sm text-gray-900 truncate">{review.message}</div>
                      {review.ai_category && (
                        <div className="text-xs text-gray-500 mt-1">
                          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-indigo-100 text-indigo-800">
                            {review.ai_category}
                          </span>
                        </div>
                      )}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm text-gray-900">
                        Severity: <span className={getSeverityColor(review.ai_severity)}>{review.ai_severity}/10</span>
                      </div>
                      <div className="text-xs text-gray-500">
                        Confidence: <span className={getConfidenceColor(review.ai_confidence)}>{(review.ai_confidence * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getActionColor(review.recommended_action)}`}>
                        {review.recommended_action}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                      <button
                        onClick={() => openDetailModal(review)}
                        className="text-indigo-600 hover:text-indigo-900"
                        aria-label={`Review ${review.player_name || 'player'}`}
                      >
                        Review
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          {totalReviews > limit && (
            <div className="border-t border-gray-200 px-6 py-4 flex items-center justify-between">
              <div className="text-sm text-gray-700">
                Showing {offset + 1} to {Math.min(offset + limit, totalReviews)} of {totalReviews} reviews
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setOffset(Math.max(0, offset - limit))}
                  disabled={offset === 0}
                  className="btn btn-secondary disabled:opacity-50"
                >
                  Previous
                </button>
                <button
                  onClick={() => setOffset(offset + limit)}
                  disabled={offset + limit >= totalReviews}
                  className="btn btn-secondary disabled:opacity-50"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </Card>
      )}

      {/* Detail Modal */}
      {showDetailModal && selectedReview && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" onClick={closeDetailModal}>
          <div className="relative top-20 mx-auto p-5 border w-11/12 max-w-4xl shadow-lg rounded-lg bg-white" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-2xl font-bold text-gray-900">Review Details</h3>
              <button onClick={closeDetailModal} className="text-gray-400 hover:text-gray-600">
                <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="space-y-6">
              {/* Player & Message */}
              <div>
                <h4 className="text-sm font-medium text-gray-700 mb-2">Message</h4>
                <div className="bg-gray-50 p-4 rounded-lg">
                  <div className="text-sm text-gray-500 mb-2">
                    <strong>{selectedReview.log.player_name}</strong> ({selectedReview.log.player_uuid})
                  </div>
                  <div className="text-lg font-medium text-gray-900">{selectedReview.log.message}</div>
                  <div className="text-xs text-gray-500 mt-2">
                    {format(new Date(selectedReview.log.timestamp), 'PPpp')}
                  </div>
                </div>
              </div>

              {/* AI Analysis */}
              <div>
                <h4 className="text-sm font-medium text-gray-700 mb-2">AI Analysis</h4>
                <div className="bg-gray-50 p-4 rounded-lg space-y-3">
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <div className="text-xs text-gray-500">Category</div>
                      <div className="text-sm font-medium text-gray-900">{selectedReview.log.ai_category || 'N/A'}</div>
                    </div>
                    <div>
                      <div className="text-xs text-gray-500">Severity</div>
                      <div className={`text-sm font-medium ${getSeverityColor(selectedReview.log.ai_severity)}`}>
                        {selectedReview.log.ai_severity}/10
                      </div>
                    </div>
                    <div>
                      <div className="text-xs text-gray-500">Confidence</div>
                      <div className={`text-sm font-medium ${getConfidenceColor(selectedReview.log.ai_confidence)}`}>
                        {(selectedReview.log.ai_confidence * 100).toFixed(0)}%
                      </div>
                    </div>
                    <div>
                      <div className="text-xs text-gray-500">Recommended Action</div>
                      <div>
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getActionColor(selectedReview.log.recommended_action)}`}>
                          {selectedReview.log.recommended_action}
                        </span>
                      </div>
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-500 mb-1">Reasoning</div>
                    <div className="text-sm text-gray-700">{selectedReview.log.ai_reasoning}</div>
                  </div>
                </div>
              </div>

              {/* Player Context */}
              {selectedReview.log.player_context && (
                <div>
                  <h4 className="text-sm font-medium text-gray-700 mb-2">Player History</h4>
                  <div className="bg-gray-50 p-4 rounded-lg">
                    <div className="grid grid-cols-4 gap-4 text-center">
                      <div>
                        <div className="text-2xl font-bold text-gray-900">{selectedReview.log.player_context.warnings_count || 0}</div>
                        <div className="text-xs text-gray-500">Warnings</div>
                      </div>
                      <div>
                        <div className="text-2xl font-bold text-gray-900">{selectedReview.log.player_context.mutes_count || 0}</div>
                        <div className="text-xs text-gray-500">Mutes</div>
                      </div>
                      <div>
                        <div className="text-2xl font-bold text-gray-900">{selectedReview.log.player_context.kicks_count || 0}</div>
                        <div className="text-xs text-gray-500">Kicks</div>
                      </div>
                      <div>
                        <div className="text-2xl font-bold text-gray-900">{selectedReview.log.player_context.total_messages || 0}</div>
                        <div className="text-xs text-gray-500">Messages</div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Action Buttons */}
              <div className="flex gap-3 pt-4 border-t">
                <button
                  onClick={() => openActionModal('approve')}
                  className="flex-1 bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 font-medium"
                >
                  ✓ Approve
                </button>
                <button
                  onClick={() => openActionModal('customize')}
                  className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 font-medium"
                >
                  ✎ Customize
                </button>
                <button
                  onClick={() => openActionModal('reject')}
                  className="flex-1 bg-gray-600 text-white px-4 py-2 rounded-lg hover:bg-gray-700 font-medium"
                >
                  ✗ Reject
                </button>
                <button
                  onClick={handleSkip}
                  className="flex-1 bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 font-medium"
                >
                  ⏭ Skip
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Action Modal */}
      {showActionModal && selectedReview && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" onClick={closeActionModal}>
          <div className="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-lg bg-white" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold text-gray-900">
                {actionType === 'approve' && 'Approve Review'}
                {actionType === 'reject' && 'Reject Review'}
                {actionType === 'customize' && 'Customize Action'}
              </h3>
              <button onClick={closeActionModal} className="text-gray-400 hover:text-gray-600">
                <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="space-y-4">
              {/* Reviewer Email */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Your Email *</label>
                <input
                  type="email"
                  className="input w-full"
                  value={actionData.reviewed_by}
                  onChange={(e) => setActionData({ ...actionData, reviewed_by: e.target.value })}
                  placeholder="admin@example.com"
                  required
                />
              </div>

              {/* Custom Action Selector */}
              {actionType === 'customize' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Action *</label>
                  <select
                    className="input w-full"
                    value={actionData.custom_action}
                    onChange={(e) => setActionData({ ...actionData, custom_action: e.target.value })}
                  >
                    <option value="none">No Action</option>
                    <option value="warn">Warning</option>
                    <option value="mute">Mute</option>
                    <option value="kick">Kick</option>
                    <option value="ban">Ban</option>
                  </select>
                </div>
              )}

              {/* Comments */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Comments {actionType === 'reject' && '(recommended)'}
                </label>
                <textarea
                  className="input w-full"
                  rows="3"
                  value={actionData.comments}
                  onChange={(e) => setActionData({ ...actionData, comments: e.target.value })}
                  placeholder={
                    actionType === 'approve'
                      ? 'Optional: Add notes about your approval'
                      : actionType === 'reject'
                      ? 'Why are you rejecting this review?'
                      : 'Why are you applying a custom action?'
                  }
                />
              </div>

              {/* Action Buttons */}
              <div className="flex gap-2 pt-2">
                <button
                  onClick={handleAction}
                  disabled={!actionData.reviewed_by || actionLoading}
                  className={`flex-1 px-4 py-2 rounded-lg font-medium text-white disabled:opacity-50 ${
                    actionType === 'approve'
                      ? 'bg-green-600 hover:bg-green-700'
                      : actionType === 'reject'
                      ? 'bg-gray-600 hover:bg-gray-700'
                      : 'bg-blue-600 hover:bg-blue-700'
                  }`}
                >
                  {actionLoading ? 'Processing...' : 'Confirm'}
                </button>
                <button
                  onClick={closeActionModal}
                  disabled={actionLoading}
                  className="flex-1 bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 font-medium"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ReviewQueue;
