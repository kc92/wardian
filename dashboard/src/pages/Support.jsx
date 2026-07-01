/**
 * Support Page
 * Help and contact information
 */

import Card from '../components/shared/Card';

const Support = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Support</h1>
        <p className="mt-2 text-gray-600">Get help with Wardian</p>
      </div>

      <Card title="Contact Support">
        <div className="space-y-4">
          <p className="text-gray-600">Need assistance? We're here to help!</p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <a href="https://github.com/kc92/wardian/issues" target="_blank" rel="noopener noreferrer" className="p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition">
              <h3 className="font-semibold text-gray-900 mb-2">🐛 Issues</h3>
              <p className="text-sm text-gray-600">Report bugs and request features on GitHub</p>
            </a>
            <a href="https://github.com/kc92/wardian/discussions" target="_blank" rel="noopener noreferrer" className="p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition">
              <h3 className="font-semibold text-gray-900 mb-2">💬 Discussions</h3>
              <p className="text-sm text-gray-600">Ask questions and share setups</p>
            </a>
          </div>
        </div>
      </Card>

      <Card title="Frequently Asked Questions">
        <div className="space-y-4">
          <div>
            <h3 className="font-semibold text-gray-900 mb-2">How do I change my API key?</h3>
            <p className="text-sm text-gray-600">Go to the API Keys page to revoke an existing key and generate a new one.</p>
          </div>
          <div>
            <h3 className="font-semibold text-gray-900 mb-2">Are there request limits?</h3>
            <p className="text-sm text-gray-600">Self-hosted instances have no usage limits. You can tune rate limits in your configuration.</p>
          </div>
          <div>
            <h3 className="font-semibold text-gray-900 mb-2">Can I customize the moderation rules?</h3>
            <p className="text-sm text-gray-600">Yes! Go to Configuration to set your server rules and thresholds.</p>
          </div>
        </div>
      </Card>

      <Card title="System Status">
        <div className="flex items-center gap-3">
          <div className="w-3 h-3 bg-green-500 rounded-full"></div>
          <span className="text-gray-900 font-medium">All systems operational</span>
        </div>
      </Card>
    </div>
  );
};

export default Support;
