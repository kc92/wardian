/**
 * Sidebar Component
 * Navigation sidebar with menu items
 */

import { Link, useLocation } from 'react-router-dom';
import useStore from '../../store/useStore';

const Sidebar = () => {
  const location = useLocation();
  const { sidebarOpen } = useStore();

  const menuItems = [
    { path: '/dashboard', label: 'Dashboard', icon: '📊' },
    { path: '/download', label: 'Download Plugin', icon: '📦' },
    { path: '/api-keys', label: 'API Keys', icon: '🔑' },
    { path: '/servers', label: 'Manage Servers', icon: '🎮' },
    { path: '/logs', label: 'Logs', icon: '📝' },
    { path: '/review', label: 'Review Queue', icon: '🔍' },
    { path: '/analytics', label: 'Analytics', icon: '📈' },
    { path: '/players', label: 'Players', icon: '👥' },
    { path: '/mutes', label: 'Mutes', icon: '🔇' },
    { path: '/actions', label: 'Action Queue', icon: '📋' },
    { path: '/audit', label: 'Audit Log', icon: '📜' },
    { path: '/config', label: 'Configuration', icon: '⚙️' },
    { path: '/documentation', label: 'Documentation', icon: '📚' },
    { path: '/support', label: 'Support', icon: '🆘' },
  ];

  const isActive = (path) => {
    if (path === '/dashboard') {
      return location.pathname === '/dashboard';
    }
    return location.pathname.startsWith(path);
  };

  if (!sidebarOpen) {
    return null;
  }

  return (
    <aside className="fixed left-0 top-16 bottom-0 w-64 bg-white border-r border-gray-200 overflow-y-auto z-30">
      <nav className="p-4">
        <ul className="space-y-1">
          {menuItems.map((item) => (
            <li key={item.path}>
              <Link
                to={item.path}
                className={`flex items-center gap-3 px-4 py-3 rounded-lg transition-colors ${
                  isActive(item.path)
                    ? 'bg-primary-50 text-primary-700 font-medium'
                    : 'text-gray-700 hover:bg-gray-50'
                }`}
              >
                <span className="text-xl">{item.icon}</span>
                <span>{item.label}</span>
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      {/* Footer */}
      <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-gray-200 bg-gray-50">
        <div className="text-xs text-gray-500">
          <p className="font-medium">Wardian Dashboard</p>
          <p className="mt-1">Version 1.0.0</p>
          <p className="mt-1 text-gray-400">The Wardians Protecting Your Community</p>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
