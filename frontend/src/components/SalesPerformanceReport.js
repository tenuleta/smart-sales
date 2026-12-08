import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { Line, Bar, Pie } from 'react-chartjs-2';
import { TrendingUp, TrendingDown, DollarSign, ShoppingCart, BarChart3 } from 'lucide-react';

const SalesPerformanceReport = ({ dateRange, period, userRole, loading, setLoading, api }) => {
  const [reportData, setReportData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchSalesPerformanceData();
  }, [dateRange, period]);

  const fetchSalesPerformanceData = async () => {
    try {
      setLoading(true);
      setError(null);

      const params = new URLSearchParams({
        period,
        ...(dateRange.start_date && { start_date: dateRange.start_date }),
        ...(dateRange.end_date && { end_date: dateRange.end_date })
      }).toString();

      console.log('Making API call to:', `/api/reports/sales-performance/?${params}`);
      console.log('API instance:', api);

      const response = await api.get(`/api/reports/sales-performance/?${params}`);
      console.log('API response:', response.data);
      setReportData(response.data);
    } catch (err) {
      console.error('Error fetching sales performance data:', err);
      console.error('Error response:', err.response);
      console.error('Error status:', err.response?.status);
      console.error('Error data:', err.response?.data);

      if (err.response?.status === 403) {
        setError('Limited Access\n\nAs a Salesperson, you do not have the necessary permissions to access user management data. This section is only available to Managers and Administrators.');
      } else if (err.response?.status === 401) {
        setError('Authentication required. Please log in again.');
      } else if (err.response?.status === 404) {
        setError('Reports endpoint not found. Please check the server configuration.');
      } else {
        setError(`Failed to fetch sales performance data: ${err.message}. Please try again.`);
      }
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0
    }).format(amount || 0);
  };

  const formatNumber = (num) => {
    return new Intl.NumberFormat('en-US').format(num || 0);
  };

  const getGrowthIcon = (growth) => {
    if (growth > 0) return <TrendingUp size={16} className="growth-icon positive" />;
    if (growth < 0) return <TrendingDown size={16} className="growth-icon negative" />;
    return <BarChart3 size={16} className="growth-icon neutral" />;
  };

  const getGrowthClass = (growth) => {
    if (growth > 0) return 'positive';
    if (growth < 0) return 'negative';
    return 'neutral';
  };

  // Chart configurations
  const salesTrendChartData = {
    labels: reportData?.sales_trends?.map(item => {
      const date = new Date(item.period);
      if (period === 'daily') return date.toLocaleDateString();
      if (period === 'monthly') return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short' });
      if (period === 'quarterly') return `Q${Math.ceil((date.getMonth() + 1) / 3)} ${date.getFullYear()}`;
      return date.getFullYear().toString();
    }) || [],
    datasets: [
      {
        label: 'Revenue',
        data: reportData?.sales_trends?.map(item => item.total_revenue) || [],
        borderColor: '#3b82f6',
        backgroundColor: 'rgba(59, 130, 246, 0.1)',
        tension: 0.4,
        fill: true
      },
      {
        label: 'Transactions',
        data: reportData?.sales_trends?.map(item => item.transaction_count) || [],
        borderColor: '#10b981',
        backgroundColor: 'rgba(16, 185, 129, 0.1)',
        tension: 0.4,
        yAxisID: 'y1'
      }
    ]
  };

  const categoryChartData = {
    labels: reportData?.category_breakdown?.map(item => item.product__category) || [],
    datasets: [{
      data: reportData?.category_breakdown?.map(item => item.total_revenue) || [],
      backgroundColor: [
        '#3b82f6',
        '#10b981',
        '#f59e0b',
        '#ef4444',
        '#8b5cf6',
        '#06b6d4'
      ],
      borderWidth: 2,
      borderColor: '#ffffff'
    }]
  };

  const paymentMethodChartData = {
    labels: reportData?.payment_breakdown?.map(item => item.payment_method) || [],
    datasets: [{
      label: 'Revenue by Payment Method',
      data: reportData?.payment_breakdown?.map(item => item.total_revenue) || [],
      backgroundColor: '#3b82f6',
      borderColor: '#1e40af',
      borderWidth: 1
    }]
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        ticks: {
          callback: function(value) {
            return formatCurrency(value);
          }
        }
      },
      y1: {
        type: 'linear',
        display: true,
        position: 'right',
        beginAtZero: true,
        grid: {
          drawOnChartArea: false,
        },
      }
    }
  };

  if (error) {
    return (
      <div className="report-error">
        <p>{error}</p>
        <button onClick={fetchSalesPerformanceData} className="retry-button">
          Try Again
        </button>
      </div>
    );
  }

  if (!reportData) {
    return (
      <div className="report-placeholder">
        <p>Loading sales performance data...</p>
      </div>
    );
  }

  return (
    <div className="sales-performance-report">
      <div className="report-grid">
        {/* Key Metrics */}
        <div className="report-card full-width">
          <h3>Key Performance Metrics</h3>
          <div className="metrics-grid">
            <div className="metric-card">
              <h4>Total Revenue</h4>
              <div className="metric-value">
                {formatCurrency(reportData.current_metrics?.total_revenue)}
              </div>
              <div className={`metric-change ${getGrowthClass(reportData.growth_metrics?.revenue_growth)}`}>
                {getGrowthIcon(reportData.growth_metrics?.revenue_growth)}
                {Math.abs(reportData.growth_metrics?.revenue_growth || 0).toFixed(1)}% vs previous period
              </div>
            </div>
            
            <div className="metric-card">
              <h4>Total Transactions</h4>
              <div className="metric-value">
                {formatNumber(reportData.current_metrics?.transaction_count)}
              </div>
              <div className={`metric-change ${getGrowthClass(reportData.growth_metrics?.transaction_growth)}`}>
                {getGrowthIcon(reportData.growth_metrics?.transaction_growth)}
                {Math.abs(reportData.growth_metrics?.transaction_growth || 0).toFixed(1)}% vs previous period
              </div>
            </div>
            
            <div className="metric-card">
              <h4>Average Order Value</h4>
              <div className="metric-value">
                {formatCurrency(reportData.current_metrics?.average_order_value)}
              </div>
              <div className={`metric-change ${getGrowthClass(reportData.growth_metrics?.aov_growth)}`}>
                {getGrowthIcon(reportData.growth_metrics?.aov_growth)}
                {Math.abs(reportData.growth_metrics?.aov_growth || 0).toFixed(1)}% vs previous period
              </div>
            </div>
          </div>
        </div>

        {/* Sales Trend Chart */}
        <div className="report-card">
          <h3>Sales Trends</h3>
          <div className="chart-container" style={{ height: '300px' }}>
            <Line data={salesTrendChartData} options={chartOptions} />
          </div>
        </div>

        {/* Category Breakdown */}
        <div className="report-card">
          <h3>Revenue by Category</h3>
          <div className="chart-container" style={{ height: '300px' }}>
            <Pie data={categoryChartData} options={{ responsive: true, maintainAspectRatio: false }} />
          </div>
        </div>

        {/* Payment Methods */}
        <div className="report-card">
          <h3>Revenue by Payment Method</h3>
          <div className="chart-container" style={{ height: '300px' }}>
            <Bar data={paymentMethodChartData} options={chartOptions} />
          </div>
        </div>

        {/* Top Products Table */}
        <div className="report-card full-width">
          <h3>Top Performing Products</h3>
          <table className="report-table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Category</th>
                <th>Revenue</th>
                <th>Quantity Sold</th>
                <th>Transactions</th>
              </tr>
            </thead>
            <tbody>
              {reportData.top_products?.map((product, index) => (
                <tr key={index}>
                  <td>{product.product__name}</td>
                  <td>{product.product__category}</td>
                  <td>{formatCurrency(product.total_revenue)}</td>
                  <td>{formatNumber(product.total_quantity)}</td>
                  <td>{formatNumber(product.transaction_count)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default SalesPerformanceReport;
