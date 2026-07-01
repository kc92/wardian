/**
 * Dashboard Page
 * Main overview with statistics and charts
 */

import { useEffect } from 'react';
import { Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, LineChart } from 'recharts';
import { dashboardAPI } from '../api/client';
import useStore from '../store/useStore';
import StatCard from '../components/shared/StatCard';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';
import ServerSelector from '../components/servers/ServerSelector';

const Dashboard = () => {
  const {
    overviewData,
    analyticsData,
    loading,
    selectedServerId,
    servers,
    setOverviewData,
    setAnalyticsData,
    setLoading,
    setError
  } = useStore();

  useEffect(() => {
    fetchDashboardData();
  }, [selectedServerId]);

  const fetchDashboardData = async () => {
    try {
      // Fetch overview stats
      setLoading('overview', true);
      const overviewParams = { period: '24h' };
      if (selectedServerId) {
        overviewParams.server_id = selectedServerId;
      }
      const overviewRes = await dashboardAPI.getOverview(overviewParams.period, overviewParams.server_id);
      setOverviewData(overviewRes.data);

      // Fetch analytics for chart
      setLoading('analytics', true);
      const analyticsParams = { period: '7d', granularity: 'day' };
      if (selectedServerId) {
        analyticsParams.server_id = selectedServerId;
      }
      const analyticsRes = await dashboardAPI.getAnalytics(analyticsParams.period, analyticsParams.granularity, analyticsParams.server_id);
      setAnalyticsData(analyticsRes.data);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
      setError('overview', error.message);
    } finally {
      setLoading('overview', false);
      setLoading('analytics', false);
    }
  };

  if (loading.overview) {
    return <LoadingSpinner fullScreen />;
  }

  const stats = overviewData?.stats || {};
  const trend = overviewData?.trend || {};
  const actionBreakdown = overviewData?.action_breakdown || {};

  // Get selected server for display
  const selectedServer = selectedServerId
    ? servers.find(s => s.id === selectedServerId)
    : null;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Dashboard Overview</h1>
          <p className="mt-2 text-gray-600">
            Monitor your AI moderation system performance
            {selectedServer && (
              <span className="ml-2 text-blue-600 font-medium">
                • Viewing: {selectedServer.name}
              </span>
            )}
            {!selectedServerId && servers.length > 0 && (
              <span className="ml-2 text-blue-600 font-medium">
                • Viewing: All Servers
              </span>
            )}
          </p>
        </div>
        <ServerSelector />
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          label="Total Messages"
          value={stats.total_messages?.toLocaleString() || '0'}
          trend={trend.messages}
          icon={<span className="text-2xl">💬</span>}
          color="blue"
        />
        <StatCard
          label="Filtered Messages"
          value={stats.filtered_messages?.toLocaleString() || '0'}
          trend={`${((stats.pre_filter_rate || 0) * 100).toFixed(1)}% filtered`}
          icon={<span className="text-2xl">🔍</span>}
          color="green"
        />
        <StatCard
          label="Actions Taken"
          value={stats.actions_taken?.toLocaleString() || '0'}
          trend={trend.violations}
          icon={<span className="text-2xl">⚠️</span>}
          color="yellow"
        />
        <StatCard
          label="Unique Players"
          value={stats.unique_players?.toLocaleString() || '0'}
          icon={<span className="text-2xl">👥</span>}
          color="purple"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Message Volume Chart */}
        <Card title="Message Volume (7 Days)">
          {analyticsData?.data ? (
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={analyticsData.data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="messages" stroke="#3b82f6" strokeWidth={2} name="Messages" />
                <Line type="monotone" dataKey="violations" stroke="#f59e0b" strokeWidth={2} name="Violations" />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[300px] flex items-center justify-center text-gray-400">
              No data available
            </div>
          )}
        </Card>

        {/* Action Breakdown Chart */}
        <Card title="Action Distribution">
          {Object.keys(actionBreakdown).length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={Object.entries(actionBreakdown).map(([action, count]) => ({ action, count }))}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="action" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Bar dataKey="count" fill="#3b82f6" name="Count" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[300px] flex items-center justify-center text-gray-400">
              No actions taken yet
            </div>
          )}
        </Card>
      </div>

      {/* Performance Metrics */}
      <Card title="Performance Metrics">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div>
            <p className="text-sm text-gray-600 mb-1">Average Response Time</p>
            <p className="text-2xl font-bold text-gray-900">{stats.avg_response_time_ms || 0} ms</p>
          </div>
          <div>
            <p className="text-sm text-gray-600 mb-1">Pre-filter Rate</p>
            <p className="text-2xl font-bold text-gray-900">{((stats.pre_filter_rate || 0) * 100).toFixed(1)}%</p>
          </div>
          <div>
            <p className="text-sm text-gray-600 mb-1">Total Processed Today</p>
            <p className="text-2xl font-bold text-gray-900">{stats.total_messages?.toLocaleString() || '0'}</p>
          </div>
        </div>
      </Card>
    </div>
  );
};

export default Dashboard;
