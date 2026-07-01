/**
 * Add Tag Modal Component
 * Form to add tags to a player profile with suggested options
 */

import { useState, useEffect } from 'react';
import { playerAPI } from '../../api/client';

const AddTagModal = ({ isOpen, onClose, playerUuid, playerName, existingTags = [], onSuccess }) => {
  const [tagName, setTagName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const MAX_LENGTH = 50;

  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape' && isOpen) onClose();
    };
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  // Suggested tags with descriptions
  const suggestedTags = [
    { name: 'VIP', description: 'Premium/VIP player', color: 'bg-purple-100 text-purple-800 hover:bg-purple-200' },
    { name: 'Staff', description: 'Server staff member', color: 'bg-blue-100 text-blue-800 hover:bg-blue-200' },
    { name: 'Suspicious', description: 'Suspicious behavior detected', color: 'bg-red-100 text-red-800 hover:bg-red-200' },
    { name: 'Warning', description: 'Player has been warned', color: 'bg-yellow-100 text-yellow-800 hover:bg-yellow-200' },
    { name: 'Griefer', description: 'Known griefer', color: 'bg-orange-100 text-orange-800 hover:bg-orange-200' },
    { name: 'Trusted', description: 'Trusted community member', color: 'bg-green-100 text-green-800 hover:bg-green-200' },
  ];

  const validate = (tag) => {
    const trimmedTag = tag.trim();

    if (!trimmedTag || trimmedTag.length === 0) {
      setError('Tag cannot be empty');
      return false;
    }

    if (trimmedTag.length > MAX_LENGTH) {
      setError(`Tag must be ${MAX_LENGTH} characters or less`);
      return false;
    }

    // Check for alphanumeric + spaces only
    if (!/^[a-zA-Z0-9 ]+$/.test(trimmedTag)) {
      setError('Tag can only contain letters, numbers, and spaces');
      return false;
    }

    // Check for duplicates (case-insensitive)
    if (existingTags.some(existingTag => existingTag.toLowerCase() === trimmedTag.toLowerCase())) {
      setError('This tag already exists on this player');
      return false;
    }

    return true;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!validate(tagName)) return;

    try {
      setLoading(true);
      setError(null);

      await playerAPI.addTag(playerUuid, { tag: tagName.trim() });

      // Success
      if (onSuccess) {
        onSuccess('Tag added successfully');
      }
      setTagName(''); // Clear form
      onClose();
    } catch (error) {
      console.error('Failed to add tag:', error);
      setError(error.response?.data?.detail || 'Failed to add tag. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleSuggestedTagClick = async (tag) => {
    // Check if tag already exists
    if (existingTags.some(existingTag => existingTag.toLowerCase() === tag.toLowerCase())) {
      setError('This tag already exists on this player');
      return;
    }

    try {
      setLoading(true);
      setError(null);

      await playerAPI.addTag(playerUuid, { tag });

      // Success
      if (onSuccess) {
        onSuccess(`Tag "${tag}" added successfully`);
      }
      onClose();
    } catch (error) {
      console.error('Failed to add tag:', error);
      setError(error.response?.data?.detail || 'Failed to add tag. Please try again.');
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
          <h3 className="text-xl font-bold text-gray-900">Add Tag</h3>
          <button
            onClick={onClose}
            aria-label="Close modal"
            className="text-gray-400 hover:text-gray-600 transition-colors"
            disabled={loading}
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
            Adding tag for: <span className="font-medium text-gray-900">{playerName}</span>
          </p>
          <p className="text-xs text-gray-500 font-mono mt-1">{playerUuid}</p>
          {existingTags.length > 0 && (
            <div className="mt-2">
              <p className="text-xs text-gray-600 mb-1">Existing tags:</p>
              <div className="flex flex-wrap gap-1">
                {existingTags.map((tag, index) => (
                  <span
                    key={index}
                    className="px-2 py-1 text-xs font-medium rounded bg-gray-200 text-gray-800"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Quick Select Tags */}
        <div className="mb-6">
          <label className="block text-sm font-medium text-gray-700 mb-3">
            Quick Select
          </label>
          <div className="grid grid-cols-2 gap-3">
            {suggestedTags.map((tag) => {
              const alreadyExists = existingTags.some(
                existingTag => existingTag.toLowerCase() === tag.name.toLowerCase()
              );

              return (
                <button
                  key={tag.name}
                  onClick={() => handleSuggestedTagClick(tag.name)}
                  disabled={loading || alreadyExists}
                  className={`p-3 rounded-lg border-2 transition-all text-left ${
                    alreadyExists
                      ? 'bg-gray-100 border-gray-200 text-gray-400 cursor-not-allowed'
                      : `${tag.color} border-transparent cursor-pointer`
                  }`}
                >
                  <div className="font-medium text-sm">{tag.name}</div>
                  <div className="text-xs opacity-75 mt-1">{tag.description}</div>
                  {alreadyExists && (
                    <div className="text-xs mt-1 font-medium">Already added</div>
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* Divider */}
        <div className="flex items-center my-6">
          <div className="flex-1 border-t border-gray-300"></div>
          <div className="px-3 text-sm text-gray-500">or add custom tag</div>
          <div className="flex-1 border-t border-gray-300"></div>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Custom Tag Input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Custom Tag <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              className="input w-full"
              placeholder="Enter custom tag (e.g., Moderator, Builder, Donor)"
              value={tagName}
              onChange={(e) => {
                setTagName(e.target.value);
                setError(null);
              }}
              maxLength={MAX_LENGTH}
              disabled={loading}
            />
            <div className="flex justify-between items-center mt-1">
              <p className="text-xs text-gray-500">
                Tags help categorize and filter players
              </p>
              <p className={`text-xs ${tagName.length > MAX_LENGTH * 0.9 ? 'text-orange-600 font-medium' : 'text-gray-500'}`}>
                {tagName.length}/{MAX_LENGTH}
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
              disabled={loading || !tagName.trim()}
              className="flex-1 btn btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Adding Tag...' : 'Add Custom Tag'}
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
            <strong>Tip:</strong> Use tags to categorize players for easy filtering. Tags are visible to all admins and help organize your player base.
          </p>
        </div>
      </div>
    </div>
  );
};

export default AddTagModal;
