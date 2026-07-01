/**
 * Player Detail Profile Page
 * Comprehensive player information with violation history, bans, notes, and tags
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { playerAPI } from '../api/client';
import Card from '../components/shared/Card';
import StatCard from '../components/shared/StatCard';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import BanModal from '../components/modals/BanModal';
import AddNoteModal from '../components/modals/AddNoteModal';
import AddTagModal from '../components/modals/AddTagModal';
import { format, formatDistanceToNow } from 'date-fns';

const PlayerDetailProfile = () => {
  const { uuid } = useParams();
  const navigate = useNavigate();

  // State
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [successMessage, setSuccessMessage] = useState(null);

  // Modals
  const [showBanModal, setShowBanModal] = useState(false);
  const [showUnbanModal, setShowUnbanModal] = useState(false);
  const [showNoteModal, setShowNoteModal] = useState(false);
  const [showTagModal, setShowTagModal] = useState(false);

  useEffect(() => {
    if (uuid) {
      fetchProfile();
    }
  }, [uuid]);

  const fetchProfile = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await playerAPI.getPlayerProfile(uuid);
      setProfile(response.data);
    } catch (error) {
      console.error('Failed to fetch player profile:', error);
      setError(error.response?.data?.detail || 'Failed to load player profile');
    } finally {
      setLoading(false);
    }
  };

  const handleUnban = async () => {
    try {
      setActionLoading(true);
      await playerAPI.unbanPlayer(uuid);
      setSuccessMessage('Player unbanned successfully');
      setTimeout(() => setSuccessMessage(null), 3000);
      setShowUnbanModal(false);
      fetchProfile(); // Refresh profile
    } catch (error) {
      console.error('Failed to unban player:', error);
      setError(error.response?.data?.detail || 'Failed to unban player');
    } finally {
      setActionLoading(false);
    }
  };

  const formatDate = (date) => {
    if (!date) return 'Never';
    try {
      return format(new Date(date), 'MMM d, yyyy HH:mm');
    } catch {
      return 'Invalid date';
    }
  };

  const formatRelativeTime = (date) => {
    if (!date) return 'Never';
    try {
      return formatDistanceToNow(new Date(date), { addSuffix: true });
    } catch {
      return 'Invalid date';
    }
  };

  const getCategoryBadge = (category) => {
    const colors = {
      hate_speech: 'bg-red-100 text-red-800',
      harassment: 'bg-orange-100 text-orange-800',
      spam: 'bg-yellow-100 text-yellow-800',
      threats: 'bg-red-200 text-red-900',
      inappropriate: 'bg-purple-100 text-purple-800',
      other: 'bg-gray-100 text-gray-800',
    };
    return <span className={`px-2 py-1 text-xs font-medium rounded ${colors[category] || colors.other}`}>{category}</span>;
  };

  const getActionBadge = (action) => {
    const colors = {
      warn: 'bg-yellow-100 text-yellow-800',
      mute: 'bg-orange-100 text-orange-800',
      kick: 'bg-red-100 text-red-800',
      ban: 'bg-red-200 text-red-900',
      none: 'bg-gray-100 text-gray-800',
    };
    return <span className={`px-2 py-1 text-xs font-medium rounded ${colors[action] || colors.none}`}>{action}</span>;
  };

  if (loading) {
    return <LoadingSpinner fullScreen />;
  }

  if (error) {
    return (
      <div className="space-y-6">
        <button onClick={() => navigate('/players')} className="btn btn-secondary">
          ← Back to Players
        </button>
        <Card>
          <div className="text-center py-12">
            <p className="text-red-600 mb-4">{error}</p>
            <button onClick={fetchProfile} className="btn btn-primary">
              Retry
            </button>
          </div>
        </Card>
      </div>
    );
  }

  if (!profile) {
    return <div className="text-center py-12 text-gray-400">Player not found</div>;
  }

  return (
    <div className="space-y-6">
      {/* Back Button */}
      <button onClick={() => navigate('/players')} className="btn btn-secondary">
        ← Back to Players
      </button>

      {/* Success Message */}
      {successMessage && (
        <div className="bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-lg">
          ✓ {successMessage}
        </div>
      )}

      {/* Player Header */}
      <Card>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">{profile.player_name || 'Unknown Player'}</h1>
            <p className="mt-1 text-sm text-gray-500 font-mono">{profile.player_uuid}</p>
            <p className="mt-2 text-sm text-gray-600">
              Last seen: {formatRelativeTime(profile.last_seen)} • First seen: {formatDate(profile.first_seen)}
            </p>
          </div>
          <div className="flex gap-2">
            {profile.is_banned ? (
              <button onClick={() => setShowUnbanModal(true)} className="btn bg-green-600 text-white hover:bg-green-700">
                Unban Player
              </button>
            ) : (
              <button onClick={() => setShowBanModal(true)} className="btn bg-red-600 text-white hover:bg-red-700">
                Ban Player
              </button>
            )}
            <button onClick={() => setShowNoteModal(true)} className="btn btn-secondary">
              Add Note
            </button>
            <button onClick={() => setShowTagModal(true)} className="btn btn-secondary">
              Add Tag
            </button>
          </div>
        </div>
      </Card>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <StatCard label="Total Violations" value={profile.total_violations} color="red" />
        <StatCard label="Warnings" value={profile.action_breakdown.warn || 0} color="yellow" />
        <StatCard label="Mutes" value={profile.action_breakdown.mute || 0} color="orange" />
        <StatCard label="Kicks" value={profile.action_breakdown.kick || 0} color="red" />
      </div>

      {/* Active Ban Status */}
      {profile.is_banned && profile.active_ban && (
        <Card title="Active Ban">
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <p className="text-sm font-medium text-gray-700">Reason</p>
                <p className="text-gray-900">{profile.active_ban.reason}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-gray-700">Duration</p>
                <p className="text-gray-900">{profile.active_ban.duration}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-gray-700">Banned By</p>
                <p className="text-gray-900">{profile.active_ban.banned_by}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-gray-700">Expires</p>
                <p className="text-gray-900">
                  {profile.active_ban.expires_at ? formatDate(profile.active_ban.expires_at) : 'Permanent'}
                </p>
              </div>
            </div>
          </div>
        </Card>
      )}

      {/* Violation Breakdown */}
      <Card title="Violation Breakdown">
        {Object.keys(profile.violation_breakdown).length > 0 ? (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {Object.entries(profile.violation_breakdown).map(([category, count]) => (
              <div key={category} className="text-center p-4 bg-gray-50 rounded-lg">
                <p className="text-2xl font-bold text-gray-900">{count}</p>
                <p className="text-sm text-gray-600 capitalize">{category.replace('_', ' ')}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-center py-4 text-gray-400">No violations recorded</p>
        )}
      </Card>

      {/* Recent Violations */}
      <Card title="Recent Violations">
        {profile.recent_violations && profile.recent_violations.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Message</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Categories</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Action</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {profile.recent_violations.map((violation) => (
                  <tr key={violation.id} className="table-row">
                    <td className="px-4 py-3 text-sm text-gray-900">{formatDate(violation.created_at)}</td>
                    <td className="px-4 py-3 text-sm text-gray-900 max-w-md truncate">{violation.message}</td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {violation.categories && violation.categories.map((cat, idx) => (
                          <span key={idx}>{getCategoryBadge(cat)}</span>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3">{getActionBadge(violation.action_taken)}</td>
                    <td className="px-4 py-3 text-sm text-gray-900">
                      {violation.confidence_score ? `${(violation.confidence_score * 100).toFixed(0)}%` : '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-center py-8 text-gray-400">No recent violations</p>
        )}
      </Card>

      {/* Ban History */}
      {profile.ban_history && profile.ban_history.length > 0 && (
        <Card title="Ban History">
          <div className="space-y-3">
            {profile.ban_history.map((ban) => (
              <div key={ban.id} className={`border rounded-lg p-4 ${ban.is_active ? 'border-red-300 bg-red-50' : 'border-gray-200 bg-gray-50'}`}>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <p className="text-xs font-medium text-gray-500">Reason</p>
                    <p className="text-sm text-gray-900">{ban.reason}</p>
                  </div>
                  <div>
                    <p className="text-xs font-medium text-gray-500">Duration</p>
                    <p className="text-sm text-gray-900">{ban.duration}</p>
                  </div>
                  <div>
                    <p className="text-xs font-medium text-gray-500">Banned By</p>
                    <p className="text-sm text-gray-900">{ban.banned_by}</p>
                  </div>
                  <div>
                    <p className="text-xs font-medium text-gray-500">Banned At</p>
                    <p className="text-sm text-gray-900">{formatDate(ban.banned_at)}</p>
                  </div>
                  <div>
                    <p className="text-xs font-medium text-gray-500">Status</p>
                    <p className="text-sm">
                      {ban.is_active ? (
                        <span className="text-red-600 font-medium">Active</span>
                      ) : (
                        <span className="text-gray-500">
                          Unbanned {ban.unbanned_at ? formatRelativeTime(ban.unbanned_at) : ''}
                          {ban.unbanned_by && ` by ${ban.unbanned_by}`}
                        </span>
                      )}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Notes Section - Placeholder */}
      <Card title="Admin Notes">
        {profile.notes && profile.notes.length > 0 ? (
          <div className="space-y-3">
            {profile.notes.map((note) => (
              <div key={note.id} className="border border-gray-200 rounded-lg p-4">
                <p className="text-sm text-gray-900">{note.note}</p>
                <p className="text-xs text-gray-500 mt-2">
                  Added by {note.created_by} • {formatRelativeTime(note.created_at)}
                </p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-center py-8 text-gray-400">No notes added yet</p>
        )}
      </Card>

      {/* Tags Section - Placeholder */}
      <Card title="Player Tags">
        {profile.tags && profile.tags.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {profile.tags.map((tag, index) => {
              const tagColors = {
                VIP: 'bg-purple-100 text-purple-800',
                Staff: 'bg-blue-100 text-blue-800',
                Suspicious: 'bg-red-100 text-red-800',
                Warning: 'bg-yellow-100 text-yellow-800',
                Griefer: 'bg-orange-100 text-orange-800',
              };
              return (
                <span
                  key={index}
                  className={`px-3 py-1 text-sm font-medium rounded ${tagColors[tag] || 'bg-gray-100 text-gray-800'}`}
                >
                  {tag}
                </span>
              );
            })}
          </div>
        ) : (
          <p className="text-center py-8 text-gray-400">No tags added yet</p>
        )}
      </Card>

      {/* Unban Confirmation Modal */}
      {showUnbanModal && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" onClick={() => setShowUnbanModal(false)}>
          <div className="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-lg bg-white" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold text-gray-900">Unban Player</h3>
              <button onClick={() => setShowUnbanModal(false)} className="text-gray-400 hover:text-gray-600">
                <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="space-y-4">
              <p className="text-gray-600">Are you sure you want to unban {profile.player_name}?</p>
              {profile.active_ban && (
                <div className="bg-gray-50 p-3 rounded">
                  <p className="text-sm text-gray-700"><strong>Current ban reason:</strong></p>
                  <p className="text-sm text-gray-900 mt-1">{profile.active_ban.reason}</p>
                </div>
              )}
            </div>

            <div className="flex gap-2 mt-6">
              <button
                onClick={handleUnban}
                disabled={actionLoading}
                className="flex-1 btn bg-green-600 text-white hover:bg-green-700 disabled:opacity-50"
              >
                {actionLoading ? 'Unbanning...' : 'Confirm Unban'}
              </button>
              <button onClick={() => setShowUnbanModal(false)} className="flex-1 btn btn-secondary">
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Ban Modal */}
      <BanModal
        isOpen={showBanModal}
        onClose={() => setShowBanModal(false)}
        playerUuid={uuid}
        playerName={profile.player_name}
        onSuccess={(message) => {
          setSuccessMessage(message);
          setTimeout(() => setSuccessMessage(null), 3000);
          fetchProfile(); // Refresh profile to show new ban
        }}
      />

      {/* Add Note Modal */}
      <AddNoteModal
        isOpen={showNoteModal}
        onClose={() => setShowNoteModal(false)}
        playerUuid={uuid}
        playerName={profile.player_name}
        onSuccess={(message) => {
          setSuccessMessage(message);
          setTimeout(() => setSuccessMessage(null), 3000);
          fetchProfile(); // Refresh profile to show new note
        }}
      />

      {/* Add Tag Modal */}
      <AddTagModal
        isOpen={showTagModal}
        onClose={() => setShowTagModal(false)}
        playerUuid={uuid}
        playerName={profile.player_name}
        existingTags={profile.tags || []}
        onSuccess={(message) => {
          setSuccessMessage(message);
          setTimeout(() => setSuccessMessage(null), 3000);
          fetchProfile(); // Refresh profile to show new tag
        }}
      />
    </div>
  );
};

export default PlayerDetailProfile;
