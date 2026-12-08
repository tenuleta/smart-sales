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
import './Analytics.css';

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

const Analytics = () => {
  const [analyticsData, setAnalyticsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const { api } = useAuth();

  useEffect(() => {
    fetchAnalyticsData();
  }, []);

  const fetchAnalyticsData = async () => {
    try {
      setLoading(true);
      // Always fetch all analytics data without category filtering
      const response = await api.get('/api/analytics/');
      setAnalyticsData(response.data);
      setError(null);
    } catch (err) {
      console.error('Error fetching analytics data:', err);
      if (err.response?.status === 403) {
        setError('Access denied. Analytics are only available for managers and admins.');
      } else {
        setError('Failed to load analytics data');
      }
    } finally {
      setLoading(false);
    }
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
        labels: {
          font: {
            size: 12,
            family: 'Inter, sans-serif'
          },
          color: '#374151'
        }
      },
      title: {
        display: false
      },
    },
    scales: {
      x: {
        ticks: {
          font: {
            size: 11
          },
          color: '#64748b'
        },
        grid: {
          color: '#f1f5f9'
        }
      },
      y: {
        ticks: {
          font: {
            size: 11
          },
          color: '#64748b'
        },
        grid: {
          color: '#f1f5f9'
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
          font: {
            size: 11,
            family: 'Inter, sans-serif'
          },
          color: '#374151',
          padding: 15
        }
      },
    },
  };

  if (loading) {
    return (
      <div className="analytics-loading">
        <div className="loading-spinner"></div>
        <p>Loading analytics...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="analytics-error">
        <p>{error}</p>
        <button onClick={fetchAnalyticsData} className="retry-btn">
          Retry
        </button>
      </div>
    );
  }

  if (!analyticsData) {
    return null;
  }

  // Prepare chart data with safety checks
  const monthlySalesData = {
    labels: (analyticsData.monthly_sales_trend || []).map(item => {
      const [year, month] = item.month.split('-');
      return new Date(year, month - 1).toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
    }),
    datasets: [
      {
        label: 'Sales Count',
        data: (analyticsData.monthly_sales_trend || []).map(item => item.total_sales || 0),
        borderColor: '#374151',
        backgroundColor: 'rgba(55, 65, 81, 0.1)',
        tension: 0.4,
      },
      {
        label: 'Revenue (ETB)',
        data: (analyticsData.monthly_sales_trend || []).map(item => item.total_revenue || 0),
        borderColor: '#64748b',
        backgroundColor: 'rgba(100, 116, 139, 0.1)',
        tension: 0.4,
        yAxisID: 'y1',
      }
    ]
  };

  const dailySalesData = {
    labels: (analyticsData.daily_sales_data || []).map(item => {
      return new Date(item.day).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    }),
    datasets: [
      {
        label: 'Daily Sales',
        data: (analyticsData.daily_sales_data || []).map(item => item.total_sales || 0),
        backgroundColor: '#374151',
        borderColor: '#374151',
        borderWidth: 1,
      }
    ]
  };

  const topProductsData = {
    labels: (analyticsData.top_selling_products || []).slice(0, 5).map(item => item.product__name || 'Unknown'),
    datasets: [
      {
        label: 'Quantity Sold',
        data: (analyticsData.top_selling_products || []).slice(0, 5).map(item => item.total_quantity || 0),
        backgroundColor: [
          '#374151',
          '#64748b',
          '#9ca3af',
          '#d1d5db',
          '#f3f4f6'
        ],
        borderWidth: 0,
      }
    ]
  };

  // Removed paymentMethodData and aovTrendData - charts no longer needed

  return (
    <div className="analytics-container">
      <div className="analytics-header">
        <h2>Sales Analytics</h2>
        <p>Comprehensive sales performance insights and trends</p>
      </div>

      <div className="analytics-grid">
        <div className="chart-card">
          <div className="chart-header">
            <h3>Monthly Sales Trend</h3>
            <p>Sales performance over the last 6 months</p>
          </div>
          <div className="chart-container">
            <Line data={monthlySalesData} options={{
              ...chartOptions,
              scales: {
                ...chartOptions.scales,
                y1: {
                  type: 'linear',
                  display: true,
                  position: 'right',
                  ticks: {
                    font: { size: 11 },
                    color: '#64748b'
                  },
                  grid: {
                    drawOnChartArea: false,
                  },
                }
              }
            }} />
          </div>
        </div>

        <div className="chart-card">
          <div className="chart-header">
            <h3>Daily Sales (Last 30 Days)</h3>
            <p>Daily sales volume trends</p>
          </div>
          <div className="chart-container">
            <Bar data={dailySalesData} options={chartOptions} />
          </div>
        </div>

        {/* Top Products and Customers Section - Side by Side Layout */}
        <div className="top-sections-container">
          <div className="chart-card top-products-card">
            <div className="chart-header">
              <h3>Top Selling Products</h3>
              <p>Best performing products by quantity</p>
            </div>
            <div className="chart-container">
              <Pie data={topProductsData} options={pieOptions} />
            </div>
          </div>

          <div className="chart-card top-customers-card">
            <div className="chart-header">
              <h3>Top Customers</h3>
              <p>Highest value customers by total spending</p>
            </div>
            <div className="customer-list">
              {(analyticsData.customer_segment_performance || []).slice(0, 5).map((customer, index) => (
                <div key={index} className="customer-item">
                  <div className="customer-info">
                    <span className="customer-name">{customer.customer__name || 'Unknown Customer'}</span>
                    <span className="customer-purchases">{customer.total_purchases || 0} purchases</span>
                  </div>
                  <span className="customer-value">ETB {parseFloat(customer.total_spent || 0).toFixed(2)}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Analytics;
