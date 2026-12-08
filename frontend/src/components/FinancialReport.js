import React, { useState, useEffect } from 'react';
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
import { Bar, Line, Pie } from 'react-chartjs-2';
import { Calendar, Filter } from 'lucide-react';
import ProfitLossReport from './reports/ProfitLossReport';
import CashFlowReport from './reports/CashFlowReport';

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

const FinancialReport = ({ dateRange, period, userRole, loading, setLoading, api, handleDateRangeChange, setPeriod }) => {
  const [reportData, setReportData] = useState(null);
  const [reportType, setReportType] = useState('profit_margin');
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  const [chartKey, setChartKey] = useState(0);

  useEffect(() => {
    fetchFinancialData();
  }, [dateRange, period, reportType]);

  const handleSearch = async () => {
    if (reportType === 'profit_margin') {
      setIsSearching(true);
      await fetchFinancialData(searchQuery);
      setIsSearching(false);
    }
  };

  const handleClearSearch = async () => {
    setSearchQuery('');
    if (reportType === 'profit_margin') {
      setIsSearching(true);
      await fetchFinancialData(null);
      setIsSearching(false);
    }
  };

  const handleSearchKeyPress = (e) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  const fetchFinancialData = async (customSearchQuery = null) => {
    try {
      setLoading(true);
      setError(null);

      const params = new URLSearchParams({
        type: reportType,
        ...(dateRange.start_date && { start_date: dateRange.start_date }),
        ...(dateRange.end_date && { end_date: dateRange.end_date }),
        ...(customSearchQuery && { search: customSearchQuery }),
        limit: customSearchQuery ? 100 : 10 // Show more results when searching
      }).toString();

      const response = await api.get(`/api/reports/financial/?${params}`);
      setReportData(response.data);
      setChartKey(prev => prev + 1); // Force chart re-render
    } catch (err) {
      console.error('Error fetching financial data:', err);
      if (err.response?.status === 403) {
        setError('Limited Access\n\nAs a Salesperson, you do not have the necessary permissions to access user management data. This section is only available to Managers and Administrators.');
      } else {
        setError('Failed to fetch financial data. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'ETB',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0
    }).format(amount || 0);
  };

  const formatPercentage = (percent) => {
    return `${(percent || 0).toFixed(1)}%`;
  };

  const formatNumber = (num) => {
    return new Intl.NumberFormat('en-US').format(num || 0);
  };

  // Chart configurations for profit margin analysis
  const productMarginChartData = {
    labels: reportData?.product_margins?.slice(0, 10).map(item => item.product__name || 'Unknown') || [],
    datasets: [
      {
        label: 'Revenue',
        data: reportData?.product_margins?.slice(0, 10).map(item => item.total_revenue || 0) || [],
        backgroundColor: '#3b82f6',
        borderColor: '#1e40af',
        borderWidth: 1
      },
      {
        label: 'Cost',
        data: reportData?.product_margins?.slice(0, 10).map(item => item.total_cost || 0) || [],
        backgroundColor: '#ef4444',
        borderColor: '#dc2626',
        borderWidth: 1
      }
    ]
  };

  const categoryMarginChartData = {
    labels: reportData?.category_margins?.map(item => item.category || 'Unknown') || [],
    datasets: [{
      data: reportData?.category_margins?.map(item => item.net_margin_percent || 0) || [],
      backgroundColor: [
        '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4'
      ],
      borderWidth: 2,
      borderColor: '#ffffff'
    }]
  };



  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      intersect: false,
    },
    plugins: {
      legend: {
        position: 'top',
        labels: {
          usePointStyle: true,
          padding: 20,
          generateLabels: function(chart) {
            const original = ChartJS.defaults.plugins.legend.labels.generateLabels;
            const labels = original.call(this, chart);
            return labels.filter(label => label.text && label.text.trim() !== '');
          }
        }
      },
      tooltip: {
        mode: 'index',
        intersect: false,
      }
    },
    scales: {
      y: {
        beginAtZero: true,
        ticks: {
          callback: function(value) {
            return formatCurrency(value);
          }
        }
      }
    }
  };

  const lineChartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      intersect: false,
    },
    plugins: {
      legend: {
        position: 'top',
        labels: {
          usePointStyle: true,
          padding: 20,
          generateLabels: function(chart) {
            const original = ChartJS.defaults.plugins.legend.labels.generateLabels;
            const labels = original.call(this, chart);
            return labels.filter(label => label.text && label.text.trim() !== '');
          }
        }
      },
      tooltip: {
        mode: 'index',
        intersect: false,
      }
    },
    scales: {
      y: {
        beginAtZero: true,
        ticks: {
          callback: function(value) {
            return formatCurrency(value);
          }
        }
      }
    }
  };

  if (error) {
    return (
      <div className="report-error">
        <p>{error}</p>
        <button onClick={fetchFinancialData} className="retry-button">
          Try Again
        </button>
      </div>
    );
  }

  const renderProfitMarginReport = () => (
    <div className="report-grid">

      {/* Category Margin Summary */}
      <div className="report-card full-width">
        <h3>Category Profit Margins</h3>
        <div className="metrics-grid">
          {reportData?.category_margins?.map((category, index) => (
            <div key={index} className="metric-card">
              <h4>{category.category}</h4>
              <div className="metric-value">
                {formatPercentage(category.net_margin_percent)}
              </div>
              <div className="metric-details">
                <div>Revenue: {formatCurrency(category.total_revenue)}</div>
                <div>Net Profit: {formatCurrency(category.net_profit)}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Product Revenue vs Cost Chart */}
      <div className="report-card">
        <h3>Top Products: Revenue vs Cost</h3>
        <div className="chart-container" style={{ height: '300px' }}>
          <Bar key={`bar-chart-${chartKey}`} data={productMarginChartData} options={chartOptions} />
        </div>
      </div>

      {/* Category Margin Distribution */}
      <div className="report-card">
        <h3>Margin Distribution by Category</h3>
        <div className="chart-container" style={{ height: '300px' }}>
          <Pie
            key={`pie-chart-${chartKey}`}
            data={categoryMarginChartData}
            options={{
              responsive: true,
              maintainAspectRatio: false,
              plugins: {
                legend: {
                  position: 'right',
                  labels: {
                    usePointStyle: true,
                    padding: 20,
                    generateLabels: function(chart) {
                      const original = ChartJS.defaults.plugins.legend.labels.generateLabels;
                      const labels = original.call(this, chart);
                      return labels.filter(label => label.text && label.text.trim() !== '');
                    }
                  }
                },
                tooltip: {
                  callbacks: {
                    label: function(context) {
                      return `${context.label}: ${formatPercentage(context.parsed)}`;
                    }
                  }
                }
              }
            }}
          />
        </div>
      </div>

      {/* Detailed Product Margins Table */}
      <div className="report-card full-width">
        <div className="table-header-with-search">
          <h3>
            {reportData?.search_metadata?.is_search_result
              ? `Product Search Results (${reportData.search_metadata.total_results} found)`
              : `Top ${reportData?.search_metadata?.limit_applied || 10} Products by Revenue`
            }
          </h3>

          {/* Product Search Controls */}
          <div className="table-search-controls">
            <div className="table-search-input-group">
              <input
                type="text"
                placeholder="Search for specific products..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyPress={handleSearchKeyPress}
                className="table-search-input"
              />
              <button
                onClick={handleSearch}
                disabled={isSearching}
                className="search-btn"
              >
                {isSearching ? 'Searching...' : 'Search'}
              </button>
              {searchQuery && (
                <button
                  onClick={handleClearSearch}
                  disabled={isSearching}
                  className="clear-search-btn"
                >
                  Clear
                </button>
              )}
            </div>
            <div className="search-info">
              {reportData?.search_metadata?.is_search_result ? (
                <p>
                  Found {reportData.search_metadata.total_results} products matching "{reportData.search_metadata.search_query}"
                </p>
              ) : (
                <p>
                  Showing top {reportData?.search_metadata?.limit_applied || 10} products by revenue. Use search to find specific products.
                </p>
              )}
            </div>
          </div>
        </div>

        <table className="report-table enhanced-table">
          <thead>
            <tr>
              <th>Product</th>
              <th>Category</th>
              <th>Revenue</th>
              <th>Cost</th>
              <th>Net Profit</th>
              <th>Margin %</th>
              <th>Quantity</th>
            </tr>
          </thead>
          <tbody>
            {reportData?.product_margins?.map((product, index) => (
              <tr key={index}>
                <td>{product.product__name}</td>
                <td>{product.product__category__name}</td>
                <td>{formatCurrency(product.total_revenue)}</td>
                <td>{formatCurrency(product.total_cost)}</td>
                <td className={product.net_profit > 0 ? 'positive' : 'negative'}>
                  {formatCurrency(product.net_profit)}
                </td>
                <td className={product.net_margin_percent > 20 ? 'positive' : product.net_margin_percent > 10 ? 'neutral' : 'negative'}>
                  {formatPercentage(product.net_margin_percent)}
                </td>
                <td>{formatNumber(product.total_quantity)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );



  return (
    <div className="financial-report">
      {/* Compact Date Controls */}
      <div className="compact-date-controls">
        <div className="compact-control-group">
          <label>
            <Calendar size={14} />
            Period
          </label>
          <select
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            className="compact-control-select"
          >
            <option value="daily">Daily</option>
            <option value="monthly">Monthly</option>
            <option value="quarterly">Quarterly</option>
            <option value="yearly">Yearly</option>
          </select>
        </div>

        <div className="compact-control-group">
          <label>
            <Filter size={14} />
            Start Date
          </label>
          <input
            type="date"
            value={dateRange.start_date}
            onChange={(e) => handleDateRangeChange('start_date', e.target.value)}
            className="compact-control-input"
          />
        </div>

        <div className="compact-control-group">
          <label>End Date</label>
          <input
            type="date"
            value={dateRange.end_date}
            onChange={(e) => handleDateRangeChange('end_date', e.target.value)}
            className="compact-control-input"
          />
        </div>
      </div>

      {/* Compact Report Type Selector */}
      <div className="compact-report-controls">
        <div className="compact-control-group">
          <label>
            <Filter size={14} />
            Report Type
          </label>
          <select
            value={reportType}
            onChange={(e) => setReportType(e.target.value)}
            className="compact-control-select compact-report-type-select"
          >
            <option value="profit_margin">Profit Margin Analysis</option>
            <option value="profit_loss">Comprehensive P&L Statement</option>
          </select>
        </div>
      </div>

      {/* Report Content */}
      {reportData && reportType === 'profit_margin' && renderProfitMarginReport()}

      {/* Comprehensive Reports */}
      {reportType === 'profit_loss' && (
        <ProfitLossReport
          dateRange={dateRange}
          period={period}
          userRole={userRole}
          loading={loading}
          setLoading={setLoading}
          api={api}
        />
      )}

      {!reportData && !loading && !['profit_loss'].includes(reportType) && (
        <div className="report-placeholder">
          <p>Select a report type and date range to view financial data.</p>
        </div>
      )}
    </div>
  );
};

export default FinancialReport;
