/**
 * ServerSelector Component
 *
 * Dropdown selector for choosing which server to view.
 * Supports "All Servers" aggregate view or individual server selection.
 * Persists selection to localStorage via Zustand store.
 */

import React, { useEffect, useState } from 'react';
import useStore from '../../store/useStore';
import { serverAPI } from '../../api/client';
import GameBadge from './GameBadge';
import GameIcon from './GameIcon';

const ServerSelector = ({ className = '' }) => {
  const {
    selectedServerId,
    setSelectedServer,
    servers,
    setServers,
  } = useStore();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isOpen, setIsOpen] = useState(false);

  // Fetch user's servers on mount
  useEffect(() => {
    const fetchServers = async () => {
      try {
        setLoading(true);
        const response = await serverAPI.listServers();
        setServers(response.data);
        setError(null);
      } catch (err) {
        console.error('Failed to fetch servers:', err);
        setError(err.response?.data?.detail || 'Failed to load servers');
      } finally {
        setLoading(false);
      }
    };

    fetchServers();
  }, [setServers]);

  // Get the currently selected server
  const selectedServer = selectedServerId
    ? servers.find(s => s.id === selectedServerId)
    : null;

  // Handle server selection
  const handleSelect = (serverId) => {
    setSelectedServer(serverId);
    setIsOpen(false);
  };

  // Loading state
  if (loading) {
    return (
      <div className={`flex items-center gap-2 ${className}`}>
        <div className="w-48 h-10 bg-gray-200 animate-pulse rounded-lg" />
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className={`text-sm text-red-600 ${className}`}>
        Error loading servers
      </div>
    );
  }

  // No servers state
  if (servers.length === 0) {
    return (
      <div className={`flex items-center gap-2 ${className}`}>
        <span className="text-sm text-gray-500">No servers configured</span>
        <a
          href="/servers"
          className="text-sm text-blue-600 hover:text-blue-700 underline"
        >
          Add Server
        </a>
      </div>
    );
  }

  return (
    <div className={`relative ${className}`}>
      {/* Selector Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="
          flex items-center gap-3 px-4 py-2 border border-gray-300 rounded-lg
          bg-white hover:bg-gray-50 focus:outline-none focus:ring-2
          focus:ring-blue-500 focus:ring-offset-2 transition-colors
          min-w-[240px] justify-between
        "
      >
        {selectedServer ? (
          <div className="flex items-center gap-2">
            <GameIcon game={selectedServer.game_type} size="sm" showTooltip={false} />
            <span className="text-sm font-medium text-gray-900">
              {selectedServer.name}
            </span>
            <div className={`
              w-2 h-2 rounded-full
              ${selectedServer.status === 'online' ? 'bg-green-500' :
                selectedServer.status === 'offline' ? 'bg-red-500' : 'bg-gray-400'}
            `} title={selectedServer.status} />
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <span className="text-2xl">🌐</span>
            <span className="text-sm font-medium text-gray-900">All Servers</span>
            <span className="text-xs text-gray-500">({servers.length})</span>
          </div>
        )}

        {/* Dropdown arrow */}
        <svg
          className={`w-4 h-4 text-gray-600 transition-transform ${isOpen ? 'rotate-180' : ''}`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {/* Dropdown Menu */}
      {isOpen && (
        <>
          {/* Backdrop */}
          <div
            className="fixed inset-0 z-10"
            onClick={() => setIsOpen(false)}
          />

          {/* Menu */}
          <div className="
            absolute right-0 mt-2 w-80 bg-white border border-gray-200
            rounded-lg shadow-lg z-20 max-h-96 overflow-y-auto
          ">
            {/* "All Servers" option */}
            <button
              onClick={() => handleSelect(null)}
              className={`
                w-full flex items-center justify-between px-4 py-3 text-left
                hover:bg-gray-50 transition-colors border-b border-gray-100
                ${selectedServerId === null ? 'bg-blue-50' : ''}
              `}
            >
              <div className="flex items-center gap-3">
                <span className="text-2xl">🌐</span>
                <div>
                  <div className="text-sm font-medium text-gray-900">All Servers</div>
                  <div className="text-xs text-gray-500">Aggregate view across {servers.length} servers</div>
                </div>
              </div>
              {selectedServerId === null && (
                <svg className="w-5 h-5 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                </svg>
              )}
            </button>

            {/* Individual servers */}
            <div className="py-1">
              {servers.map((server) => (
                <button
                  key={server.id}
                  onClick={() => handleSelect(server.id)}
                  className={`
                    w-full flex items-center justify-between px-4 py-3 text-left
                    hover:bg-gray-50 transition-colors
                    ${selectedServerId === server.id ? 'bg-blue-50' : ''}
                  `}
                >
                  <div className="flex items-center gap-3">
                    <GameIcon game={server.game_type} size="sm" showTooltip={false} />
                    <div>
                      <div className="text-sm font-medium text-gray-900">{server.name}</div>
                      <div className="flex items-center gap-2 mt-1">
                        <GameBadge game={server.game_type} size="sm" showIcon={false} />
                        {server.ip_address && (
                          <span className="text-xs text-gray-500">{server.ip_address}</span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    {/* Status indicator */}
                    <div className={`
                      w-2 h-2 rounded-full
                      ${server.status === 'online' ? 'bg-green-500' :
                        server.status === 'offline' ? 'bg-red-500' : 'bg-gray-400'}
                    `} title={server.status} />

                    {/* Selected checkmark */}
                    {selectedServerId === server.id && (
                      <svg className="w-5 h-5 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                      </svg>
                    )}
                  </div>
                </button>
              ))}
            </div>

            {/* Footer */}
            <div className="border-t border-gray-100 p-2">
              <a
                href="/servers"
                className="
                  flex items-center justify-center gap-2 px-4 py-2 text-sm
                  text-blue-600 hover:bg-blue-50 rounded-lg transition-colors
                "
                onClick={() => setIsOpen(false)}
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
                </svg>
                Manage Servers
              </a>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default ServerSelector;
