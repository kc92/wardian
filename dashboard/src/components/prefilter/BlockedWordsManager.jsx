import React, { useState } from 'react';
import { X, Plus, Upload, Download, AlertCircle } from 'lucide-react';

/**
 * Blocked Words Manager Component
 *
 * Tag-style interface for managing custom blocked words.
 * Supports add/remove, import/export, and shows inheritance from global config.
 */
const BlockedWordsManager = ({ words = [], onChange, inheritedWords = [], disabled = false }) => {
  const [inputValue, setInputValue] = useState('');
  const [error, setError] = useState('');

  const handleAdd = () => {
    const word = inputValue.trim().toLowerCase();

    if (!word) {
      setError('Please enter a word');
      return;
    }

    if (word.length < 2) {
      setError('Word must be at least 2 characters');
      return;
    }

    if (words.includes(word)) {
      setError('Word already in list');
      return;
    }

    if (inheritedWords.includes(word)) {
      setError('Word already inherited from global config');
      return;
    }

    onChange([...words, word]);
    setInputValue('');
    setError('');
  };

  const handleRemove = (wordToRemove) => {
    onChange(words.filter(w => w !== wordToRemove));
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      handleAdd();
    }
  };

  const handleImport = () => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.txt,.json';
    input.onchange = (e) => {
      const file = e.target.files[0];
      if (file) {
        const reader = new FileReader();
        reader.onload = (event) => {
          try {
            let importedWords = [];
            const content = event.target.result;

            // Try JSON first
            try {
              const json = JSON.parse(content);
              importedWords = Array.isArray(json) ? json : json.words || [];
            } catch {
              // Fallback to plain text (one word per line)
              importedWords = content.split(/\r?\n/).filter(w => w.trim());
            }

            // Filter and add new words
            const newWords = importedWords
              .map(w => w.trim().toLowerCase())
              .filter(w => w.length >= 2)
              .filter(w => !words.includes(w))
              .filter(w => !inheritedWords.includes(w));

            if (newWords.length > 0) {
              onChange([...words, ...newWords]);
              setError('');
            } else {
              setError('No new words to import');
            }
          } catch (err) {
            setError('Failed to import file');
          }
        };
        reader.readAsText(file);
      }
    };
    input.click();
  };

  const handleExport = () => {
    const data = JSON.stringify(words, null, 2);
    const blob = new Blob([data], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'blocked-words.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  const allWords = [...inheritedWords, ...words];

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">
            Custom Blocked Words
          </h3>
          <p className="text-sm text-gray-600">
            Add specific words to block in addition to the pre-filter patterns
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={handleImport}
            disabled={disabled}
            className="flex items-center gap-1 px-3 py-1.5 text-sm bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Upload className="w-4 h-4" />
            Import
          </button>
          <button
            type="button"
            onClick={handleExport}
            disabled={disabled || words.length === 0}
            className="flex items-center gap-1 px-3 py-1.5 text-sm bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Download className="w-4 h-4" />
            Export
          </button>
        </div>
      </div>

      {/* Input */}
      <div className="flex gap-2">
        <div className="flex-1">
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Enter a word to block..."
            disabled={disabled}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed"
          />
          {error && (
            <p className="mt-1 text-sm text-red-600 flex items-center gap-1">
              <AlertCircle className="w-4 h-4" />
              {error}
            </p>
          )}
        </div>
        <button
          type="button"
          onClick={handleAdd}
          disabled={disabled}
          className="flex items-center gap-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Plus className="w-4 h-4" />
          Add
        </button>
      </div>

      {/* Words Display */}
      <div className="space-y-3">
        {/* Server-Specific Words */}
        {words.length > 0 && (
          <div>
            <p className="text-sm font-semibold text-gray-700 mb-2">
              Server-Specific Words ({words.length})
            </p>
            <div className="flex flex-wrap gap-2">
              {words.map((word, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center gap-1 px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm"
                >
                  {word}
                  {!disabled && (
                    <button
                      type="button"
                      onClick={() => handleRemove(word)}
                      className="ml-1 hover:bg-blue-200 rounded-full p-0.5 transition-colors"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  )}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Inherited Words */}
        {inheritedWords.length > 0 && (
          <div>
            <p className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-1">
              Inherited from Global Config ({inheritedWords.length})
              <span className="text-xs font-normal text-gray-500">(read-only)</span>
            </p>
            <div className="flex flex-wrap gap-2">
              {inheritedWords.slice(0, 20).map((word, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center gap-1 px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-sm"
                >
                  {word}
                </span>
              ))}
              {inheritedWords.length > 20 && (
                <span className="inline-flex items-center px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-sm">
                  +{inheritedWords.length - 20} more
                </span>
              )}
            </div>
          </div>
        )}

        {/* Empty State */}
        {words.length === 0 && inheritedWords.length === 0 && (
          <div className="text-center py-8 text-gray-500 border-2 border-dashed border-gray-300 rounded-lg">
            <p className="text-sm">No custom blocked words configured</p>
            <p className="text-xs mt-1">Add words above to create a custom blocked word list</p>
          </div>
        )}
      </div>

      {/* Stats */}
      <div className="bg-gray-50 rounded-lg p-3 text-sm text-gray-700">
        <div className="flex justify-between">
          <span>Total Blocked Words:</span>
          <span className="font-semibold">{allWords.length}</span>
        </div>
        <div className="flex justify-between mt-1">
          <span>Server-Specific:</span>
          <span className="font-semibold text-blue-600">{words.length}</span>
        </div>
        <div className="flex justify-between mt-1">
          <span>Inherited:</span>
          <span className="font-semibold text-gray-600">{inheritedWords.length}</span>
        </div>
      </div>

      {/* Help Text */}
      <div className="text-xs text-gray-600 space-y-1">
        <p>• Words are case-insensitive and will match partial words</p>
        <p>• Import/Export supports JSON or plain text (one word per line)</p>
        <p>• Server-specific words are combined with inherited words</p>
      </div>
    </div>
  );
};

export default BlockedWordsManager;
