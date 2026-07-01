/**
 * Documentation Page
 * API documentation and guides
 */

import Card from '../components/shared/Card';

const Documentation = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Documentation</h1>
        <p className="mt-2 text-gray-600">API guides and integration help</p>
      </div>

      <Card title="Getting Started">
        <div className="prose max-w-none">
          <h3>Quick Start Guide</h3>
          <p>Welcome to Wardian! Follow these steps to integrate the moderation API with your Minecraft server:</p>

          <ol className="list-decimal ml-6 space-y-2">
            <li>Install the Spigot plugin on your server</li>
            <li>Configure your API key in the plugin config</li>
            <li>Customize your server rules and moderation settings</li>
            <li>Monitor activity through this dashboard</li>
          </ol>
        </div>
      </Card>

      <Card title="API Reference">
        <div className="space-y-4">
          <div>
            <h3 className="text-lg font-semibold mb-2">Moderation Endpoint</h3>
            <div className="bg-gray-50 p-4 rounded-lg">
              <code className="text-sm">POST /v1/moderate</code>
              <p className="text-sm text-gray-600 mt-2">Submit a message for moderation</p>
            </div>
          </div>

          <div>
            <h3 className="text-lg font-semibold mb-2">Dashboard Endpoints</h3>
            <ul className="space-y-2">
              <li className="bg-gray-50 p-3 rounded">
                <code className="text-sm">GET /api/dashboard/overview</code>
                <p className="text-sm text-gray-600 mt-1">Get overview statistics</p>
              </li>
              <li className="bg-gray-50 p-3 rounded">
                <code className="text-sm">GET /api/dashboard/logs</code>
                <p className="text-sm text-gray-600 mt-1">Fetch recent moderation logs</p>
              </li>
              <li className="bg-gray-50 p-3 rounded">
                <code className="text-sm">GET /api/dashboard/analytics</code>
                <p className="text-sm text-gray-600 mt-1">Get time-series analytics</p>
              </li>
            </ul>
          </div>
        </div>
      </Card>

      <Card title="Need Help?">
        <p className="text-gray-600">
          For additional help, visit the Support page or open an issue on GitHub.
        </p>
      </Card>
    </div>
  );
};

export default Documentation;
