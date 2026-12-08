import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import './ProductPerformance.css';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

const ProductPerformance = () => {
  const { user, api } = useAuth();
  const [performanceData, setPerformanceData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedPeriod, setSelectedPeriod] = useState('last_30_days');
  const [activeTab, setActiveTab] = useState('overview');
  const [showAllTopPerformers, setShowAllTopPerformers] = useState(false);
  const [showAllUnderperformers, setShowAllUnderperformers] = useState(false);

  // Check if user is salesperson (restrict access only for salesperson)
  const isSalesperson = user?.profile?.role_name === 'salesperson';

  useEffect(() => {
    if (api && !isSalesperson) {
      fetchData();
    }
  }, [api, selectedPeriod, isSalesperson]);

  // If user is salesperson, show access denied
  if (isSalesperson) {
    return (
      <div className="product-performance-container">
        <div className="performance-header">
          <h1>Access Restricted</h1>
          <p>Product performance analytics are only available to managers and administrators.</p>
        </div>
        <div className="access-denied-message">
          <p>As a {user?.profile?.role_name || 'user'}, you don't have permission to access performance analytics.</p>
          <p>Contact your administrator if you need access to this functionality.</p>
        </div>
      </div>
    );
  }

  const fetchData = async () => {
    setLoading(true);
    setError('');

    try {
      const performanceResponse = await api.get(`/api/products/performance/?period=${selectedPeriod}`);
      setPerformanceData(performanceResponse.data);
    } catch (error) {
      console.error('Error fetching performance data:', error);
      if (error.response?.status === 403) {
        setError('You don\'t have permission to view product performance data.');
      } else {
        setError('Failed to fetch performance data. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };





  const createRevenueChart = () => {
    if (!performanceData) return null;

    const topProducts = performanceData.top_performers.slice(0, 5);

    return {
      labels: topProducts.map(p => p.name),
      datasets: [
        {
          label: 'Revenue (ETB)',
          data: topProducts.map(p => p.total_revenue),
          backgroundColor: 'rgba(34, 139, 34, 0.6)',
          borderColor: 'rgba(34, 139, 34, 1)',
          borderWidth: 2,
        },
      ],
    };
  };

  const formatCurrency = (amount) => {
    return `ETB ${parseFloat(amount).toLocaleString('en-US', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    })}`;
  };

  if (loading) {
    return (
      <div className="performance-container">
        <div className="loading-indicator">
          <div className="loading-spinner"></div>
          <p>Loading performance data...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="performance-container">
      <div className="performance-header">
        <h1>Product Performance Analysis</h1>
        <p>Analyze product performance and track sales metrics</p>
      </div>

      {error && <div className="error-message">{error}</div>}

      <div className="performance-controls">
        <div className="period-selector">
          <label htmlFor="period">Analysis Period:</label>
          <select
            id="period"
            value={selectedPeriod}
            onChange={(e) => setSelectedPeriod(e.target.value)}
          >
            <option value="last_30_days">Last 30 Days</option>
            <option value="last_60_days">Last 60 Days</option>
            <option value="last_90_days">Last 90 Days</option>
            <option value="last_quarter">Last Quarter</option>
            <option value="last_year">Last Year</option>
          </select>
        </div>
      </div>

      <div className="performance-tabs">
        <button
          className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          Overview
        </button>
        <button
          className={`tab-btn ${activeTab === 'details' ? 'active' : ''}`}
          onClick={() => setActiveTab('details')}
        >
          Product Details
        </button>
      </div>

      {activeTab === 'overview' && performanceData && (
        <div className="overview-section">
          <div className="stats-grid">
            <div className="stat-card">
              <h3>Total Products Analyzed</h3>
              <div className="stat-value">{performanceData.total_products_analyzed}</div>
            </div>
            <div className="stat-card top-performers">
              <h3>Top Performers</h3>
              <div className="stat-value">{performanceData.top_performers.length}</div>
            </div>
            <div className="stat-card underperformers">
              <h3>Underperformers</h3>
              <div className="stat-value">{performanceData.underperformers.length}</div>
            </div>

          </div>

          <div className="charts-grid">
            <div className="chart-container">
              <h3>Top 5 Products by Revenue</h3>
              <Bar data={createRevenueChart()} options={{
                responsive: true,
                plugins: {
                  legend: { display: false },
                  title: { display: false }
                },
                scales: {
                  y: {
                    beginAtZero: true,
                    ticks: {
                      callback: function(value) {
                        return 'ETB ' + value.toLocaleString();
                      }
                    }
                  }
                }
              }} />
            </div>
          </div>
        </div>
      )}



      {activeTab === 'details' && performanceData && (
        <div className="details-section">
          <div className="performance-categories">
            {/* Top Performers Table */}
            <div className="category-section">
              <h3 className="category-title top-performers">Top Performers ({performanceData.top_performers.length})</h3>
              <div className="performance-table-container">
                <table className="performance-table">
                  <thead>
                    <tr>
                      <th>Product Name</th>
                      <th>Revenue</th>
                      <th>Units Sold</th>
                      <th>Profit Margin</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(showAllTopPerformers ? performanceData.top_performers : performanceData.top_performers.slice(0, 5)).map(product => (
                      <tr key={product.id} className="performance-row top-performer">
                        <td>
                          <span className="product-name">{product.name}</span>
                        </td>
                        <td>
                          <span className="revenue-value">{formatCurrency(product.total_revenue)}</span>
                        </td>
                        <td>
                          <span className="units-value">{product.total_quantity_sold}</span>
                        </td>
                        <td>
                          <span className="margin-value">{product.profit_margin.toFixed(1)}%</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {performanceData.top_performers.length > 5 && (
                  <div className="more-button-container">
                    <button
                      className="more-btn top-performers"
                      onClick={() => setShowAllTopPerformers(!showAllTopPerformers)}
                    >
                      {showAllTopPerformers ? 'Show Less' : `More (${performanceData.top_performers.length - 5} remaining)`}
                    </button>
                  </div>
                )}
              </div>
            </div>

            {/* Underperformers Table */}
            <div className="category-section">
              <h3 className="category-title underperformers">Underperformers ({performanceData.underperformers.length})</h3>
              <div className="performance-table-container">
                <table className="performance-table">
                  <thead>
                    <tr>
                      <th>Product Name</th>
                      <th>Revenue</th>
                      <th>Units Sold</th>
                      <th>Profit Margin</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(showAllUnderperformers ? performanceData.underperformers : performanceData.underperformers.slice(0, 5)).map(product => (
                      <tr key={product.id} className="performance-row underperformer">
                        <td>
                          <span className="product-name">{product.name}</span>
                        </td>
                        <td>
                          <span className="revenue-value">{formatCurrency(product.total_revenue)}</span>
                        </td>
                        <td>
                          <span className="units-value">{product.total_quantity_sold}</span>
                        </td>
                        <td>
                          <span className="margin-value">{product.profit_margin.toFixed(1)}%</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {performanceData.underperformers.length > 5 && (
                  <div className="more-button-container">
                    <button
                      className="more-btn underperformers"
                      onClick={() => setShowAllUnderperformers(!showAllUnderperformers)}
                    >
                      {showAllUnderperformers ? 'Show Less' : `More (${performanceData.underperformers.length - 5} remaining)`}
                    </button>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProductPerformance;
