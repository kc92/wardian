/**
 * Multi-Game Plugin Download Page
 * Provides downloads and setup instructions for all supported games
 */

import { useState, useEffect } from 'react';
import { useAuth } from '../store/AuthContext';
import { accountAPI } from '../api/client';

const Download = () => {
  const { user } = useAuth();
  const [selectedGame, setSelectedGame] = useState('minecraft');
  const [copiedKey, setCopiedKey] = useState(false);
  const [apiKey, setApiKey] = useState('');
  const [loadingKey, setLoadingKey] = useState(true);

  // Fetch user's first API key on mount
  useEffect(() => {
    fetchApiKey();
  }, []);

  const fetchApiKey = async () => {
    try {
      setLoadingKey(true);
      const response = await accountAPI.listApiKeys();
      const keys = response.data.keys || response.data;
      if (keys && keys.length > 0) {
        // Show the first key (or most recent)
        setApiKey(keys[0].key_prefix + '...' || 'Key hidden - view in API Keys page');
      } else {
        setApiKey('No API key found - create one in API Keys page');
      }
    } catch (error) {
      console.error('Failed to fetch API key:', error);
      setApiKey('Could not load API key - check API Keys page');
    } finally {
      setLoadingKey(false);
    }
  };

  const copyApiKey = () => {
    navigator.clipboard.writeText(apiKey);
    setCopiedKey(true);
    setTimeout(() => setCopiedKey(false), 2000);
  };

  const games = [
    {
      id: 'minecraft',
      name: 'Minecraft',
      icon: '⛏️',
      color: 'green',
      version: 'v1.0.3',
      size: '3.4 MB',
      compatibility: 'Spigot/Paper 1.16 - 1.21+',
      downloadUrl: '/downloads/wardian-plugin-latest.jar',
      setupCommand: '/wardian setup [api-key]',
      configPath: 'plugins/AIModerator/config.yml',
      available: true
    },
    {
      id: 'rust',
      name: 'Rust',
      icon: '🦀',
      color: 'orange',
      version: 'Coming Soon',
      size: '-',
      compatibility: 'Oxide/uMod',
      setupCommand: 'Edit oxide/config/Wardian.json',
      configPath: 'oxide/config/Wardian.json',
      pluginPath: 'oxide/plugins/Wardian.cs',
      available: false,
      comingSoon: true
    },
    {
      id: 'gmod',
      name: "Garry's Mod",
      icon: '🔧',
      color: 'blue',
      version: 'Coming Soon',
      size: '-',
      compatibility: 'GMod (all game modes)',
      setupCommand: 'wardian_setkey [api-key]',
      configPath: 'garrysmod/data/wardian_config.txt',
      available: false,
      comingSoon: true
    },
    {
      id: 'fivem',
      name: 'FiveM',
      icon: '🚗',
      color: 'purple',
      version: 'Coming Soon',
      size: '-',
      compatibility: 'FiveM (ESX/QBCore/Standalone)',
      setupCommand: 'Edit wardian/config.lua',
      configPath: 'resources/wardian/config.lua',
      available: false,
      comingSoon: true
    },
    {
      id: 'discord',
      name: 'Discord',
      icon: '💬',
      color: 'indigo',
      version: 'Coming Soon',
      size: '-',
      compatibility: 'Discord.js v14+',
      setupCommand: 'Edit .env file',
      configPath: '.env',
      available: false,
      comingSoon: true
    },
    {
      id: 'zomboid',
      name: 'Project Zomboid',
      icon: '🧟',
      color: 'red',
      version: 'Coming Soon',
      size: '-',
      compatibility: 'Build 41+',
      setupCommand: 'Edit media/lua/server/Wardian.lua',
      configPath: 'mods/WardianMod/media/lua/server/Wardian.lua',
      available: false,
      comingSoon: true
    },
  ];

  const selectedGameData = games.find(g => g.id === selectedGame) || games[0];

  const getColorClasses = (color) => {
    const colors = {
      green: 'bg-green-100 text-green-800 border-green-500 hover:bg-green-600',
      orange: 'bg-orange-100 text-orange-800 border-orange-500 hover:bg-orange-600',
      blue: 'bg-blue-100 text-blue-800 border-blue-500 hover:bg-blue-600',
      purple: 'bg-purple-100 text-purple-800 border-purple-500 hover:bg-purple-600',
      indigo: 'bg-indigo-100 text-indigo-800 border-indigo-500 hover:bg-indigo-600',
      red: 'bg-red-100 text-red-800 border-red-500 hover:bg-red-600',
    };
    return colors[color] || colors.green;
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow p-6">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Download Wardian</h1>
        <p className="text-gray-600">
          AI-powered moderation for your gaming community. Choose your platform below.
        </p>
      </div>

      {/* Game Selection */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Select Your Game</h2>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          {games.map((game) => (
            <button
              key={game.id}
              onClick={() => setSelectedGame(game.id)}
              className={`
                p-4 rounded-lg border-2 transition-all text-center
                ${selectedGame === game.id
                  ? `border-${game.color}-500 bg-${game.color}-50 shadow-md`
                  : 'border-gray-200 hover:border-gray-300 hover:shadow'
                }
              `}
            >
              <div className="text-3xl mb-2">{game.icon}</div>
              <div className="text-sm font-medium text-gray-900">{game.name}</div>
              <div className="text-xs text-gray-500 mt-1">{game.version}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Download Section */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-start gap-4">
          <div className="flex-shrink-0">
            <div className={`w-12 h-12 ${getColorClasses(selectedGameData.color).split(' ')[0]} rounded-lg flex items-center justify-center`}>
              <span className="text-2xl">{selectedGameData.icon}</span>
            </div>
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-semibold text-gray-900 mb-2">
              Step 1: Download Wardian for {selectedGameData.name}
            </h2>
            <p className="text-gray-600 mb-4">
              {selectedGameData.compatibility}
            </p>

            {/* Coming Soon Badge */}
            {selectedGameData.comingSoon && (
              <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-4">
                <div className="flex items-center gap-2 text-yellow-800">
                  <span className="text-xl">🚧</span>
                  <span className="font-medium">Coming Soon</span>
                </div>
                <p className="text-yellow-700 text-sm mt-1">
                  We're working on {selectedGameData.name} support. Join our waitlist to be notified when it's ready!
                </p>
              </div>
            )}

            {selectedGameData.available && selectedGameData.downloadUrl && (
              <a
                href={`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}${selectedGameData.downloadUrl}`}
                download
                className={`inline-flex items-center gap-2 text-white px-6 py-3 rounded-lg transition font-medium shadow-lg ${getColorClasses(selectedGameData.color).split(' ').pop()}`}
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M9 19l3 3m0 0l3-3m-3 3V10" />
                </svg>
                Download {selectedGameData.name} Plugin {selectedGameData.version}
              </a>
            )}

            {selectedGameData.available && selectedGameData.workshopUrl && (
              <a
                href={selectedGameData.workshopUrl}
                target="_blank"
                rel="noopener noreferrer"
                className={`inline-flex items-center gap-2 text-white px-6 py-3 rounded-lg transition font-medium shadow-lg ${getColorClasses(selectedGameData.color).split(' ').pop()}`}
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                Subscribe on Steam Workshop
              </a>
            )}

            {selectedGameData.available && selectedGameData.inviteUrl && (
              <a
                href={selectedGameData.inviteUrl}
                target="_blank"
                rel="noopener noreferrer"
                className={`inline-flex items-center gap-2 text-white px-6 py-3 rounded-lg transition font-medium shadow-lg ${getColorClasses(selectedGameData.color).split(' ').pop()}`}
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
                Invite Bot to Discord Server
              </a>
            )}

            {selectedGameData.available && (
              <p className="text-sm text-gray-500 mt-2">
                File size: {selectedGameData.size}
                {selectedGameData.downloadUrl && ` | ${selectedGameData.compatibility}`}
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Installation Instructions */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-start gap-4 mb-6">
          <div className="flex-shrink-0">
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
              <span className="text-2xl">⚙️</span>
            </div>
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-semibold text-gray-900 mb-2">Step 2: Install on Your Server</h2>
            <p className="text-gray-600 mb-4">
              Follow the instructions for {selectedGameData.name}
            </p>
          </div>
        </div>

        <div className="space-y-4 ml-16">
          {selectedGame === 'minecraft' && (
            <>
              <div className="border-l-4 border-blue-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">1. Upload the Plugin</h3>
                <p className="text-gray-600 text-sm">
                  Place <code className="bg-gray-100 px-2 py-1 rounded">wardian-plugin-latest.jar</code> in your server's <code className="bg-gray-100 px-2 py-1 rounded">plugins/</code> folder
                </p>
              </div>
              <div className="border-l-4 border-blue-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">2. Restart Your Server</h3>
                <p className="text-gray-600 text-sm">
                  Restart your Minecraft server. Wardian will automatically install.
                </p>
              </div>
            </>
          )}

          {selectedGame === 'rust' && (
            <>
              <div className="border-l-4 border-orange-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">1. Install Oxide/uMod</h3>
                <p className="text-gray-600 text-sm">
                  Download Oxide from <a href="https://umod.org/games/rust" target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">umod.org</a> and extract to your Rust server
                </p>
              </div>
              <div className="border-l-4 border-orange-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">2. Upload Plugin</h3>
                <p className="text-gray-600 text-sm">
                  Copy <code className="bg-gray-100 px-2 py-1 rounded">Wardian.cs</code> to <code className="bg-gray-100 px-2 py-1 rounded">{selectedGameData.pluginPath}</code>
                </p>
              </div>
              <div className="border-l-4 border-orange-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">3. Restart Server</h3>
                <p className="text-gray-600 text-sm">
                  Plugin will auto-load. Configuration file created at <code className="bg-gray-100 px-2 py-1 rounded">{selectedGameData.configPath}</code>
                </p>
              </div>
            </>
          )}

          {selectedGame === 'gmod' && (
            <>
              <div className="border-l-4 border-blue-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">1. Subscribe on Workshop</h3>
                <p className="text-gray-600 text-sm">
                  Subscribe to Wardian on Steam Workshop, or manually place addon in <code className="bg-gray-100 px-2 py-1 rounded">garrysmod/addons/wardian/</code>
                </p>
              </div>
              <div className="border-l-4 border-blue-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">2. Restart Server</h3>
                <p className="text-gray-600 text-sm">
                  Addon will auto-load. Configuration saved to <code className="bg-gray-100 px-2 py-1 rounded">{selectedGameData.configPath}</code>
                </p>
              </div>
            </>
          )}

          {selectedGame === 'fivem' && (
            <>
              <div className="border-l-4 border-purple-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">1. Extract Resource</h3>
                <p className="text-gray-600 text-sm">
                  Extract the zip file to <code className="bg-gray-100 px-2 py-1 rounded">resources/wardian/</code>
                </p>
              </div>
              <div className="border-l-4 border-purple-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">2. Add to server.cfg</h3>
                <p className="text-gray-600 text-sm">
                  Add <code className="bg-gray-100 px-2 py-1 rounded">ensure wardian</code> to your server.cfg
                </p>
              </div>
              <div className="border-l-4 border-purple-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">3. Restart Server</h3>
                <p className="text-gray-600 text-sm">
                  Resource will load automatically
                </p>
              </div>
            </>
          )}

          {selectedGame === 'discord' && (
            <>
              <div className="border-l-4 border-indigo-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">1. Create Discord Application</h3>
                <p className="text-gray-600 text-sm">
                  Go to <a href="https://discord.com/developers/applications" target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">Discord Developer Portal</a> and create a new application
                </p>
              </div>
              <div className="border-l-4 border-indigo-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">2. Extract and Configure</h3>
                <p className="text-gray-600 text-sm">
                  Extract the bot files, run <code className="bg-gray-100 px-2 py-1 rounded">npm install</code>, and configure your <code className="bg-gray-100 px-2 py-1 rounded">.env</code> file
                </p>
              </div>
              <div className="border-l-4 border-indigo-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">3. Run Bot</h3>
                <p className="text-gray-600 text-sm">
                  Start with <code className="bg-gray-100 px-2 py-1 rounded">npm start</code> or deploy to Heroku/Railway
                </p>
              </div>
            </>
          )}

          {selectedGame === 'zomboid' && (
            <>
              <div className="border-l-4 border-red-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">1. Subscribe on Workshop or Manual Install</h3>
                <p className="text-gray-600 text-sm">
                  Subscribe on Steam Workshop, or place mod in <code className="bg-gray-100 px-2 py-1 rounded">mods/WardianMod/</code>
                </p>
              </div>
              <div className="border-l-4 border-red-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">2. Enable in ServerOptions.ini</h3>
                <p className="text-gray-600 text-sm">
                  Add <code className="bg-gray-100 px-2 py-1 rounded">Mods=WardianMod</code> to your ServerOptions.ini
                </p>
              </div>
              <div className="border-l-4 border-red-500 pl-4">
                <h3 className="font-medium text-gray-900 mb-2">3. Restart Server</h3>
                <p className="text-gray-600 text-sm">
                  Mod will load automatically on server start
                </p>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Configuration */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-start gap-4 mb-6">
          <div className="flex-shrink-0">
            <div className="w-12 h-12 bg-yellow-100 rounded-lg flex items-center justify-center">
              <span className="text-2xl">🔑</span>
            </div>
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-semibold text-gray-900 mb-2">Step 3: Configure with API Key</h2>
            <p className="text-gray-600 mb-4">
              Connect to your Wardian account
            </p>
          </div>
        </div>

        <div className="ml-16 space-y-4">
          {/* API Key Display */}
          <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Your API Key
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={loadingKey ? 'Loading...' : apiKey}
                readOnly
                className="flex-1 px-3 py-2 border border-gray-300 rounded bg-white font-mono text-sm"
              />
              <button
                onClick={copyApiKey}
                disabled={loadingKey || !apiKey.startsWith('wdn_')}
                className="px-4 py-2 bg-gray-200 hover:bg-gray-300 rounded text-sm font-medium transition disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {copiedKey ? '✓ Copied!' : 'Copy'}
              </button>
            </div>
            <p className="text-xs text-gray-500 mt-2">
              {apiKey.includes('No API key') || apiKey.includes('create one') ? (
                <span className="text-yellow-600">
                  ⚠️ <a href="/api-keys" className="text-blue-600 hover:underline font-medium">Create an API key</a> to get started
                </span>
              ) : (
                <>
                  For security, only the key prefix is shown. <a href="/api-keys" className="text-blue-600 hover:underline font-medium">View full key</a>
                </>
              )}
            </p>
          </div>

          {/* Setup Instructions */}
          <div className="border-l-4 border-yellow-500 pl-4">
            <h3 className="font-medium text-gray-900 mb-2">Setup Command / Configuration</h3>
            <p className="text-gray-600 text-sm mb-2">
              {selectedGame === 'minecraft' && 'Run this command in-game (requires admin/op):'}
              {selectedGame === 'rust' && 'Edit the configuration file:'}
              {selectedGame === 'gmod' && 'Run this console command (requires superadmin):'}
              {selectedGame === 'fivem' && 'Edit the configuration file:'}
              {selectedGame === 'discord' && 'Set in your .env file:'}
              {selectedGame === 'zomboid' && 'Edit the configuration file:'}
            </p>
            <div className="bg-gray-900 text-green-400 px-4 py-3 rounded font-mono text-sm">
              {selectedGame === 'minecraft' && '/wardian setup [your-api-key]'}
              {selectedGame === 'rust' && 'apiKey = "wdn_your_api_key_here"'}
              {selectedGame === 'gmod' && 'wardian_setkey wdn_your_api_key_here'}
              {selectedGame === 'fivem' && 'Config.ApiKey = "wdn_your_api_key_here"'}
              {selectedGame === 'discord' && 'WARDIAN_API_KEY=wdn_your_api_key_here'}
              {selectedGame === 'zomboid' && 'apiKey = "wdn_your_api_key_here"'}
            </div>
            <p className="text-xs text-gray-500 mt-2">
              Or edit <code className="bg-gray-100 px-1 py-0.5 rounded">{selectedGameData.configPath}</code> manually
            </p>
          </div>
        </div>
      </div>

      {/* Test Section */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-start gap-4 mb-6">
          <div className="flex-shrink-0">
            <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
              <span className="text-2xl">✅</span>
            </div>
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-semibold text-gray-900 mb-2">Step 4: Test It Out</h2>
            <p className="text-gray-600 mb-4">
              Verify everything is working correctly
            </p>
          </div>
        </div>

        <div className="ml-16 space-y-3">
          <div className="flex items-start gap-3">
            <span className="text-lg">1️⃣</span>
            <p className="text-gray-700">Send a test toxic message in chat</p>
          </div>
          <div className="flex items-start gap-3">
            <span className="text-lg">2️⃣</span>
            <p className="text-gray-700">You should receive a warning or moderation action</p>
          </div>
          <div className="flex items-start gap-3">
            <span className="text-lg">3️⃣</span>
            <p className="text-gray-700">Check your <a href="/logs" className="text-blue-600 hover:underline font-medium">Logs page</a> to see the moderation event</p>
          </div>
        </div>
      </div>

      {/* Help Section */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
        <h3 className="font-semibold text-blue-900 mb-2">Need Help?</h3>
        <p className="text-blue-800 text-sm mb-3">
          Check out our game-specific guides or contact support
        </p>
        <div className="flex flex-wrap gap-3">
          <a
            href="/documentation"
            className="inline-flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 transition text-sm font-medium shadow"
          >
            📚 View Documentation
          </a>
          <a
            href="/support"
            className="inline-flex items-center gap-2 bg-white text-blue-600 border-2 border-blue-600 px-4 py-2 rounded hover:bg-blue-50 transition text-sm font-medium"
          >
            💬 Contact Support
          </a>
        </div>
      </div>
    </div>
  );
};

export default Download;
