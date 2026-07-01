/**
 * Add Note Modal Component
 * Form to add admin notes to a player profile
 */

import { useState, useEffect } from 'react';
import { playerAPI } from '../../api/client';

const AddNoteModal = ({ isOpen, onClose, playerUuid, playerName, onSuccess }) => {
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const MAX_LENGTH = 2000;

  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape' && isOpen) onClose();
    };
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  const handleSubmit = async (e) => {
    e.preventDefault();

    // Validation
    if (!note || note.trim().length === 0) {
      setError('Note cannot be empty');
      return;
    }

    if (note.length > MAX_LENGTH) {
      setError(`Note must be ${MAX_LENGTH} characters or less`);
      return;
    }

    try {
      setLoading(true);
      setError(null);

      await playerAPI.addNote(playerUuid, { note: note.trim() });

      // Success
      if (onSuccess) {
        onSuccess('Note added successfully');
      }
      setNote(''); // Clear form
      onClose();
    } catch (error) {
      console.error('Failed to add note:', error);
      setError(error.response?.data?.detail || 'Failed to add note. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50"
      onClick={onClose}
    >
      <div
        className="relative top-20 mx-auto p-6 border w-full max-w-2xl shadow-lg rounded-lg bg-white"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-bold text-gray-900">Add Note</h3>
          <button
            onClick={onClose}
            aria-label="Close modal"
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Player Info */}
        <div className="mb-6 p-3 bg-gray-50 rounded-lg">
          <p className="text-sm text-gray-600">
            Adding note for: <span className="font-medium text-gray-900">{playerName}</span>
          </p>
          <p className="text-xs text-gray-500 font-mono mt-1">{playerUuid}</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Note Textarea */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Note <span className="text-red-500">*</span>
            </label>
            <textarea
              className="input w-full"
              rows="6"
              placeholder="Enter admin note about this player (e.g., Warned for behavior, Monitor closely, VIP player, etc.)"
              value={note}
              onChange={(e) => {
                setNote(e.target.value);
                setError(null);
              }}
              maxLength={MAX_LENGTH}
              required
            />
            <div className="flex justify-between items-center mt-1">
              <p className="text-xs text-gray-500">
                Notes are visible to all admins and help track player behavior patterns
              </p>
              <p className={`text-xs ${note.length > MAX_LENGTH * 0.9 ? 'text-orange-600 font-medium' : 'text-gray-500'}`}>
                {note.length}/{MAX_LENGTH}
              </p>
            </div>
          </div>

          {/* Error Message */}
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-800 px-4 py-3 rounded-lg">
              {error}
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex gap-3 pt-2">
            <button
              type="submit"
              disabled={loading || !note.trim()}
              className="flex-1 btn btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Adding Note...' : 'Add Note'}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="flex-1 btn btn-secondary"
              disabled={loading}
            >
              Cancel
            </button>
          </div>
        </form>

        {/* Info Box */}
        <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
          <p className="text-xs text-blue-800">
            <strong>Tip:</strong> Use notes to document important information like warnings given, behavior patterns observed, or special player status (VIP, staff member, etc.).
          </p>
        </div>
      </div>
    </div>
  );
};

export default AddNoteModal;
