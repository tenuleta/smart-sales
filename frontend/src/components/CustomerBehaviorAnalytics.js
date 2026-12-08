import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Line, Bar, Pie } from 'react-chartjs-2';
import './CustomerBehaviorAnalytics.css';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend
);

const CustomerBehaviorAnalytics = ({ customer }) => {
  const [analyticsData, setAnalyticsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const { api, user } = useAuth();

  useEffect(() => {
    if (customer) {
      fetchBehaviorAnalytics();
    }
  }, [customer]);

  const fetchBehaviorAnalytics = async () => {
    try {
      setLoading(true);
      const response = await api.get(`/api/customers/${customer.id}/behavior/`);
      setAnalyticsData(response.data);
      setError(null);
    } catch (err) {
      console.error('Error fetching behavior analytics:', err);
      setError(`Failed to fetch behavior analytics: ${err.response?.data?.error || err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (amount) => {
    return `ETB ${parseFloat(amount).toFixed(2)}`;
  };

  const isManagerOrAdmin = () => {
    return user?.role?.name === 'manager' || user?.role?.name === 'admin';
  };

  // Chart options
  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
        labels: {
          font: { size: 11 },
          color: '#64748b'
        }
      },
      tooltip: {
        backgroundColor: 'rgba(0, 0, 0, 0.8)',
        titleColor: '#ffffff',
        bodyColor: '#ffffff',
        borderColor: '#374151',
        borderWidth: 1,
      }
    },
    scales: {
      x: {
        ticks: {
          font: { size: 10 },
          color: '#64748b'
        },
        grid: {
          color: 'rgba(0, 0, 0, 0.1)'
        }
      },
      y: {
        ticks: {
          font: { size: 10 },
          color: '#64748b'
        },
        grid: {
          color: 'rgba(0, 0, 0, 0.1)'
        }
      }
    }
  };

  const pieOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'right',
        labels: {
          font: { size: 10 },
          color: '#64748b',
          padding: 15
        }
      },
      tooltip: {
        backgroundColor: 'rgba(0, 0, 0, 0.8)',
        titleColor: '#ffffff',
        bodyColor: '#ffffff',
      }
    }
  };

  if (loading) {
    return (
      <div className="behavior-analytics-loading">
        <div className="loading-spinner"></div>
        <p>Loading behavior analytics...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="behavior-analytics-error">
        <span className="error-icon">⚠</span>
        {error}
        <button onClick={fetchBehaviorAnalytics} className="retry-btn">Retry</button>
      </div>
    );
  }

  if (!analyticsData) {
    return (
      <div className="no-analytics-data">
        <div className="no-data-icon">📊</div>
        <h4>No analytics data available</h4>
        <p>Unable to generate behavior analytics for this customer.</p>
      </div>
    );
  }

  // Prepare chart data
  const purchaseTimelineData = {
    labels: analyticsData.purchase_timeline.map(item => 
      new Date(item.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
    ),
    datasets: [
      {
        label: 'Purchase Amount (ETB)',
        data: analyticsData.purchase_timeline.map(item => item.amount),
        borderColor: '#3b82f6',
        backgroundColor: 'rgba(59, 130, 246, 0.1)',
        tension: 0.4,
        fill: true,
      }
    ]
  };

  const favoriteProductsData = {
    labels: analyticsData.favorite_products.slice(0, 5).map(item => item.product_name),
    datasets: [
      {
        label: 'Quantity Purchased',
        data: analyticsData.favorite_products.slice(0, 5).map(item => item.total_quantity),
        backgroundColor: [
          '#3b82f6',
          '#10b981',
          '#f59e0b',
          '#ef4444',
          '#8b5cf6'
        ],
        borderWidth: 1,
      }
    ]
  };

  return (
    <div className="behavior-analytics">
      {/* Basic Stats Section */}
      <div className="analytics-stats">
        <div className="stat-card">
          <div className="stat-icon">💰</div>
          <div className="stat-content">
            <h4>Total Spent</h4>
            <p className="stat-value">{formatCurrency(analyticsData.basic_stats.total_spent)}</p>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">📦</div>
          <div className="stat-content">
            <h4>Total Orders</h4>
            <p className="stat-value">{analyticsData.basic_stats.total_orders}</p>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">📊</div>
          <div className="stat-content">
            <h4>Avg Order Value</h4>
            <p className="stat-value">{formatCurrency(analyticsData.basic_stats.avg_order_value)}</p>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">📅</div>
          <div className="stat-content">
            <h4>Purchase Frequency</h4>
            <p className="stat-value">{analyticsData.basic_stats.purchase_frequency_per_month}/month</p>
          </div>
        </div>
      </div>

      {/* Charts Section */}
      <div className="analytics-charts">
        {/* Purchase Timeline Chart */}
        <div className="chart-card">
          <div className="chart-header">
            <h3>Purchase Timeline</h3>
            <p>Customer purchase history over time</p>
          </div>
          <div className="chart-container">
            {analyticsData.purchase_timeline.length > 0 ? (
              <Line data={purchaseTimelineData} options={chartOptions} />
            ) : (
              <div className="no-chart-data">
                <p>No purchase history available</p>
              </div>
            )}
          </div>
        </div>

        {/* Favorite Products Chart */}
        <div className="chart-card">
          <div className="chart-header">
            <h3>Favorite Products</h3>
            <p>Most frequently purchased products</p>
          </div>
          <div className="chart-container">
            {analyticsData.favorite_products.length > 0 ? (
              <Bar data={favoriteProductsData} options={chartOptions} />
            ) : (
              <div className="no-chart-data">
                <p>No product data available</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Advanced Analytics for Managers/Admins */}
      {isManagerOrAdmin() && analyticsData.advanced_analytics && (
        <div className="advanced-analytics">
          <div className="section-divider">
            <h3>Advanced Analytics</h3>
            <span className="role-badge">Manager/Admin Only</span>
          </div>
          
          {/* Customer Segment */}
          <div className="segment-card">
            <div className="segment-header">
              <h4>Customer Segment</h4>
              <div 
                className="segment-badge"
                style={{ backgroundColor: analyticsData.advanced_analytics.customer_segment.color }}
              >
                {analyticsData.advanced_analytics.customer_segment.segment}
              </div>
            </div>
            <p className="segment-description">
              {analyticsData.advanced_analytics.customer_segment.description}
            </p>
          </div>

          {/* Recommended Products Chart */}
          {analyticsData.advanced_analytics.recommended_products.length > 0 && (
            <div className="chart-card">
              <div className="chart-header">
                <h3>Recommended Products</h3>
                <p>Products recommended based on similar customers</p>
              </div>
              <div className="chart-container">
                <Pie
                  data={{
                    labels: analyticsData.advanced_analytics.recommended_products.slice(0, 5).map(item => item.product_name),
                    datasets: [
                      {
                        label: 'Recommendation Score',
                        data: analyticsData.advanced_analytics.recommended_products.slice(0, 5).map(item => item.recommendation_score),
                        backgroundColor: [
                          '#10b981',
                          '#3b82f6',
                          '#f59e0b',
                          '#ef4444',
                          '#8b5cf6'
                        ],
                        borderWidth: 1,
                      }
                    ]
                  }}
                  options={pieOptions}
                />
              </div>
            </div>
          )}

          {/* Seasonal Trends */}
          {analyticsData.advanced_analytics.seasonal_trends.length > 0 && (
            <div className="chart-card">
              <div className="chart-header">
                <h3>Seasonal Purchase Trends</h3>
                <p>Quarterly spending patterns</p>
              </div>
              <div className="chart-container">
                <Bar
                  data={{
                    labels: analyticsData.advanced_analytics.seasonal_trends.map(item => item.season),
                    datasets: [
                      {
                        label: 'Total Spent (ETB)',
                        data: analyticsData.advanced_analytics.seasonal_trends.map(item => item.total_spent),
                        backgroundColor: 'rgba(16, 185, 129, 0.6)',
                        borderColor: '#10b981',
                        borderWidth: 1,
                      }
                    ]
                  }}
                  options={chartOptions}
                />
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default CustomerBehaviorAnalytics;
