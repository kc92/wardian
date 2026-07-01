import React, { useState } from 'react';
import { Send, CheckCircle, XCircle, AlertTriangle, Info, Loader } from 'lucide-react';

/**
 * Live Preview Panel Component
 *
 * Allows testing messages against pre-filter rules in real-time.
 * Shows detailed results including action, category, severity, and reasoning.
 */
const LivePreviewPanel = ({
  serverId,
  gameType = 'minecraft',
  toleranceLevel,
  apiClient,
  disabled = false
}) => {
  const [testMessage, setTestMessage] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleTest = async () => {
    if (!testMessage.trim()) {
      setError('Please enter a message to test');
      return;
    }

    if (!apiClient) {
      setError('API client not available');
      return;
    }

    setLoading(true);
    setError('');
    setResult(null);

    try {
      const response = await apiClient.post('/api/prefilter/test', {
        message: testMessage,
        server_id: serverId || null,
        game_type: gameType,
        tolerance_level: toleranceLevel || null
      });

      setResult(response.data);
    } catch (err) {
      console.error('Test failed:', err);
      setError(err.response?.data?.detail || 'Failed to test message');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleTest();
    }
  };

  const getSeverityColor = (severity) => {
    if (severity >= 8) return 'text-red-600';
    if (severity >= 5) return 'text-orange-600';
    return 'text-yellow-600';
  };

  const getSeverityLabel = (severity) => {
    if (severity >= 8) return 'Severe';
    if (severity >= 5) return 'Moderate';
    return 'Low';
  };

  const getActionColor = (action) => {
    const colors = {
      'block': 'bg-red-100 text-red-800',
      'warn': 'bg-yellow-100 text-yellow-800',
      'flag': 'bg-orange-100 text-orange-800',
      'allow': 'bg-green-100 text-green-800'
    };
    return colors[action?.toLowerCase()] || 'bg-gray-100 text-gray-800';
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div>
        <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
          <AlertTriangle className="w-5 h-5" />
          Test Pre-Filter
        </h3>
        <p className="text-sm text-gray-600 mt-1">
          Test how messages will be filtered with the current configuration
        </p>
      </div>

      {/* Test Input */}
      <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-3">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Test Message
          </label>
          <textarea
            value={testMessage}
            onChange={(e) => setTestMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Enter a message to test against the pre-filter rules..."
            disabled={disabled || loading}
            rows={3}
            maxLength={500}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed resize-none"
          />
          <div className="flex justify-between items-center mt-1">
            <p className="text-xs text-gray-500">
              Press Enter to test, Shift+Enter for new line
            </p>
            <p className="text-xs text-gray-500">
              {testMessage.length}/500
            </p>
          </div>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-md p-3 flex items-start gap-2">
            <XCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}

        <button
          type="button"
          onClick={handleTest}
          disabled={disabled || loading || !testMessage.trim()}
          className="flex items-center justify-center gap-2 w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? (
            <>
              <Loader className="w-4 h-4 animate-spin" />
              Testing...
            </>
          ) : (
            <>
              <Send className="w-4 h-4" />
              Test Message
            </>
          )}
        </button>
      </div>

      {/* Results */}
      {result && (
        <div className="bg-white border-2 rounded-lg overflow-hidden">
          {/* Result Header */}
          <div
            className={`p-4 ${
              result.would_be_filtered
                ? 'bg-red-50 border-b-2 border-red-200'
                : 'bg-green-50 border-b-2 border-green-200'
            }`}
          >
            <div className="flex items-center gap-3">
              {result.would_be_filtered ? (
                <XCircle className="w-8 h-8 text-red-600" />
              ) : (
                <CheckCircle className="w-8 h-8 text-green-600" />
              )}
              <div className="flex-1">
                <h4
                  className={`font-semibold ${
                    result.would_be_filtered ? 'text-red-900' : 'text-green-900'
                  }`}
                >
                  {result.would_be_filtered ? 'Message Blocked' : 'Message Passed'}
                </h4>
                <p
                  className={`text-sm ${
                    result.would_be_filtered ? 'text-red-700' : 'text-green-700'
                  }`}
                >
                  {result.would_be_filtered
                    ? 'This message would be blocked by the pre-filter'
                    : 'This message passed pre-filter and would be sent to AI for analysis'}
                </p>
              </div>
            </div>
          </div>

          {/* Result Details */}
          <div className="p-4 space-y-4">
            {/* Message */}
            <div>
              <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">
                Tested Message
              </label>
              <div className="bg-gray-50 rounded-md p-3 text-sm text-gray-900 font-mono">
                {result.message}
              </div>
            </div>

            {/* Action and Category */}
            {result.would_be_filtered && (
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">
                    Action
                  </label>
                  <span
                    className={`inline-flex px-3 py-1 rounded-full text-sm font-medium ${getActionColor(
                      result.action
                    )}`}
                  >
                    {result.action || 'N/A'}
                  </span>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">
                    Category
                  </label>
                  <span className="inline-flex px-3 py-1 rounded-full text-sm font-medium bg-blue-100 text-blue-800">
                    {result.category || 'N/A'}
                  </span>
                </div>
              </div>
            )}

            {/* Severity and Confidence */}
            {result.would_be_filtered && (
              <div className="grid grid-cols-2 gap-4">
                {result.severity !== null && result.severity !== undefined && (
                  <div>
                    <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">
                      Severity
                    </label>
                    <div className="flex items-center gap-2">
                      <div className="flex-1 bg-gray-200 rounded-full h-2">
                        <div
                          className={`h-2 rounded-full ${
                            result.severity >= 8
                              ? 'bg-red-600'
                              : result.severity >= 5
                              ? 'bg-orange-500'
                              : 'bg-yellow-500'
                          }`}
                          style={{ width: `${(result.severity / 10) * 100}%` }}
                        />
                      </div>
                      <span className={`text-sm font-semibold ${getSeverityColor(result.severity)}`}>
                        {result.severity}/10 ({getSeverityLabel(result.severity)})
                      </span>
                    </div>
                  </div>
                )}

                {result.confidence !== null && result.confidence !== undefined && (
                  <div>
                    <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">
                      Confidence
                    </label>
                    <div className="flex items-center gap-2">
                      <div className="flex-1 bg-gray-200 rounded-full h-2">
                        <div
                          className="h-2 rounded-full bg-blue-600"
                          style={{ width: `${result.confidence * 100}%` }}
                        />
                      </div>
                      <span className="text-sm font-semibold text-blue-600">
                        {Math.round(result.confidence * 100)}%
                      </span>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Matched Pattern */}
            {result.matched_pattern && (
              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">
                  Matched Pattern
                </label>
                <div className="bg-orange-50 border border-orange-200 rounded-md p-3">
                  <p className="text-sm text-orange-900 font-mono break-all">
                    {result.matched_pattern}
                  </p>
                </div>
              </div>
            )}

            {/* Reasoning */}
            {result.reasoning && (
              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">
                  Reasoning
                </label>
                <div className="bg-gray-50 border border-gray-200 rounded-md p-3">
                  <p className="text-sm text-gray-700">{result.reasoning}</p>
                </div>
              </div>
            )}

            {/* Filter Type */}
            <div className="pt-3 border-t border-gray-200">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Filtered Pre-LLM:</span>
                <span
                  className={`text-sm font-semibold ${
                    result.filtered_pre_llm ? 'text-blue-600' : 'text-gray-600'
                  }`}
                >
                  {result.filtered_pre_llm ? 'Yes (Pre-Filter)' : 'No (Would go to AI)'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Help Info */}
      {!result && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-start gap-2">
            <Info className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
            <div className="text-sm text-blue-800 space-y-1">
              <p className="font-semibold">Testing Tips:</p>
              <ul className="list-disc list-inside space-y-1 ml-2">
                <li>Test with different types of messages to see how they're filtered</li>
                <li>Try profanity, URLs, spam patterns, and normal messages</li>
                <li>Tests do not affect statistics or logs</li>
                <li>Results reflect your current configuration settings</li>
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Example Messages */}
      <div className="bg-gray-50 rounded-lg p-4">
        <h4 className="text-sm font-semibold text-gray-700 mb-2">Quick Test Examples:</h4>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
          <button
            type="button"
            onClick={() => setTestMessage('Check out my website at example.com')}
            disabled={disabled || loading}
            className="text-left px-3 py-2 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors text-sm disabled:opacity-50"
          >
            URL in message
          </button>
          <button
            type="button"
            onClick={() => setTestMessage('This is a normal message')}
            disabled={disabled || loading}
            className="text-left px-3 py-2 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors text-sm disabled:opacity-50"
          >
            Normal message
          </button>
          <button
            type="button"
            onClick={() => setTestMessage('CAPS SPAM MESSAGE!!!!')}
            disabled={disabled || loading}
            className="text-left px-3 py-2 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors text-sm disabled:opacity-50"
          >
            Excessive caps
          </button>
          <button
            type="button"
            onClick={() => setTestMessage('Join my discord: discord.gg/example')}
            disabled={disabled || loading}
            className="text-left px-3 py-2 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors text-sm disabled:opacity-50"
          >
            Discord invite
          </button>
        </div>
      </div>
    </div>
  );
};

export default LivePreviewPanel;
