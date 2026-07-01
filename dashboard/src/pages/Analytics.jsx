/**
 * Analytics Page
 * Charts and detailed analytics
 */

import { useEffect } from 'react';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { dashboardAPI } from '../api/client';
import useStore from '../store/useStore';
import Card from '../components/shared/Card';
import LoadingSpinner from '../components/shared/LoadingSpinner';

const Analytics = () => {
  const { analyticsData, loading, analyticsFilters, setAnalyticsData, setLoading, setAnalyticsFilters } = useStore();

  useEffect(() => {
    fetchAnalytics();
  }, [analyticsFilters]);

  const fetchAnalytics = async () => {
    try {
      setLoading('analytics', true);
      const response = await dashboardAPI.getAnalytics(analyticsFilters.period, analyticsFilters.granularity);
      setAnalyticsData(response.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    } finally {
      setLoading('analytics', false);
    }
  };

  const handlePeriodChange = (period) => {
    const granularity = period === '24h' ? 'hour' : period === '7d' ? 'day' : 'day';
    setAnalyticsFilters({ period, granularity });
  };

  if (loading.analytics) {
    return <LoadingSpinner fullScreen />;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Analytics</h1>
          <p className="mt-2 text-gray-600">Detailed performance metrics and trends</p>
        </div>

        {/* Period selector */}
        <div className="flex gap-2">
          {['24h', '7d', '30d', '90d'].map((period) => (
            <button
              key={period}
              onClick={() => handlePeriodChange(period)}
              className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                analyticsFilters.period === period
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-200 text-gray-800 hover:bg-gray-300'
              }`}
            >
              {period}
            </button>
          ))}
        </div>
      </div>

      {/* Message Volume Over Time */}
      <Card title="Message Volume Over Time">
        {analyticsData?.data ? (
          <ResponsiveContainer width="100%" height={400}>
            <LineChart data={analyticsData.data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="messages" stroke="#3b82f6" strokeWidth={2} name="Total Messages" />
              <Line type="monotone" dataKey="violations" stroke="#f59e0b" strokeWidth={2} name="Violations" />
              <Line type="monotone" dataKey="actions" stroke="#ef4444" strokeWidth={2} name="Actions Taken" />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-[400px] flex items-center justify-center text-gray-400">
            No data available
          </div>
        )}
      </Card>

      {/* Player Activity */}
      <Card title="Unique Player Activity">
        {analyticsData?.data ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={analyticsData.data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="unique_players" fill="#8b5cf6" name="Active Players" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-[300px] flex items-center justify-center text-gray-400">
            No data available
          </div>
        )}
      </Card>

      {/* Response Time Trends */}
      <Card title="Average Response Time">
        {analyticsData?.data ? (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={analyticsData.data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="avg_response_time_ms" stroke="#10b981" strokeWidth={2} name="Response Time (ms)" />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-[300px] flex items-center justify-center text-gray-400">
            No data available
          </div>
        )}
      </Card>

      {/* Summary Stats */}
      {analyticsData?.totals && (
        <Card title="Period Summary">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <p className="text-sm text-gray-600 mb-1">Total Messages</p>
              <p className="text-3xl font-bold text-gray-900">{analyticsData.totals.messages.toLocaleString()}</p>
            </div>
            <div>
              <p className="text-sm text-gray-600 mb-1">Total Violations</p>
              <p className="text-3xl font-bold text-gray-900">{analyticsData.totals.violations.toLocaleString()}</p>
            </div>
            <div>
              <p className="text-sm text-gray-600 mb-1">Total Actions</p>
              <p className="text-3xl font-bold text-gray-900">{analyticsData.totals.actions.toLocaleString()}</p>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
};

export default Analytics;
