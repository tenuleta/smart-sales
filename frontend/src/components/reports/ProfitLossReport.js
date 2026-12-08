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
import { Bar, Pie } from 'react-chartjs-2';
import {
  DollarSign, TrendingUp, TrendingDown,
  Download, BarChart3
} from 'lucide-react';
import '../Reports.css';
import './Reports.css';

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

const ProfitLossReport = ({ dateRange, period, userRole, loading, setLoading, api }) => {
  const [reportData, setReportData] = useState(null);
  const [error, setError] = useState(null);
  const [exportLoading, setExportLoading] = useState(false);
  const [customDateRange, setCustomDateRange] = useState({
    start_date: dateRange.start_date || '',
    end_date: dateRange.end_date || ''
  });
  const [chartKey, setChartKey] = useState(0);

  useEffect(() => {
    fetchProfitLossData();
  }, [dateRange, period, customDateRange]);

  const fetchProfitLossData = async () => {
    try {
      setLoading(true);
      setError(null);

      const params = new URLSearchParams({
        type: 'profit_loss',
        period: period,
        ...(customDateRange.start_date && { start_date: customDateRange.start_date }),
        ...(customDateRange.end_date && { end_date: customDateRange.end_date })
      }).toString();

      const response = await api.get(`/api/reports/financial/?${params}`);
      setReportData(response.data);
      setChartKey(prev => prev + 1); // Force chart re-render
    } catch (err) {
      console.error('Error fetching P&L data:', err);
      if (err.response?.status === 403) {
        setError('Limited Access\n\nAs a Salesperson, you do not have the necessary permissions to access user management data. This section is only available to Managers and Administrators.');
      } else {
        setError('Failed to fetch P&L data. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (format) => {
    try {
      setExportLoading(true);
      
      const exportData = {
        report_type: 'profit_loss',
        format: format,
        period: period,
        ...(customDateRange.start_date && { start_date: customDateRange.start_date }),
        ...(customDateRange.end_date && { end_date: customDateRange.end_date })
      };

      const response = await api.post('/api/reports/financial/export/', exportData, {
        responseType: 'blob'
      });

      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `profit_loss_report.${format === 'excel' ? 'xlsx' : 'csv'}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Export error:', err);
      setError('Failed to export report. Please try again.');
    } finally {
      setExportLoading(false);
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

  // Chart configurations
  const productCostBreakdownChartData = {
    labels: reportData?.product_cost_breakdown?.map(item => item.category_display || 'Unknown') || [],
    datasets: [{
      data: reportData?.product_cost_breakdown?.map(item => item.total_cost || 0) || [],
      backgroundColor: [
        '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
        '#06b6d4', '#84cc16', '#f97316', '#ec4899', '#6366f1'
      ],
      borderWidth: 2,
      borderColor: '#ffffff'
    }]
  };

  const profitTrendChartData = {
    labels: ['Previous Period', 'Current Period'],
    datasets: [
      {
        label: 'Revenue',
        data: [
          reportData?.previous_period?.total_revenue || 0,
          reportData?.current_period?.total_revenue || 0
        ],
        backgroundColor: '#3b82f6',
        borderColor: '#1e40af',
        borderWidth: 1
      },
      {
        label: 'Net Profit',
        data: [
          reportData?.previous_period?.net_profit || 0,
          reportData?.current_period?.net_profit || 0
        ],
        backgroundColor: '#10b981',
        borderColor: '#047857',
        borderWidth: 1
      }
    ]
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

  const pieChartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'right'
      },
      tooltip: {
        callbacks: {
          label: function(context) {
            return `${context.label}: ${formatCurrency(context.parsed)}`;
          }
        }
      }
    }
  };

  if (error) {
    return (
      <div className="report-error">
        <p>{error}</p>
        <button onClick={fetchProfitLossData} className="retry-button">
          Try Again
        </button>
      </div>
    );
  }

  if (!reportData) {
    return (
      <div className="report-placeholder">
        <p>Loading Profit & Loss data...</p>
      </div>
    );
  }

  const current = reportData.current_period;
  const growth = reportData.growth_metrics;

  return (
    <div className="profit-loss-report" style={{
      padding: '24px',
      background: '#f8fafc',
      minHeight: '100vh',
      fontFamily: 'system-ui, -apple-system, sans-serif'
    }}>
      {/* Header with Date Controls and Export Options */}
      <div className="report-header" style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '30px',
        padding: '24px',
        background: 'white',
        borderRadius: '12px',
        boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
        border: '1px solid #e2e8f0'
      }}>
        <div className="header-content">
          <h2 style={{
            margin: '0',
            color: '#1e293b',
            fontSize: '28px',
            fontWeight: '700',
            fontFamily: 'system-ui, -apple-system, sans-serif'
          }}>Profit & Loss Statement</h2>
          <p style={{
            margin: '8px 0 0 0',
            color: '#64748b',
            fontSize: '16px',
            fontWeight: '500'
          }}>Period: {reportData.date_range.start_date} to {reportData.date_range.end_date}</p>
        </div>
        <div className="export-controls" style={{
          display: 'flex',
          gap: '12px',
          alignItems: 'center'
        }}>
          <button
            onClick={() => handleExport('excel')}
            disabled={exportLoading}
            className="export-btn excel-btn"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '12px 20px',
              border: 'none',
              borderRadius: '8px',
              fontSize: '14px',
              fontWeight: '600',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              boxShadow: '0 2px 4px rgba(0, 0, 0, 0.1)',
              fontFamily: 'system-ui, -apple-system, sans-serif',
              background: '#10b981',
              color: 'white'
            }}
          >
            <Download size={16} />
            Export Excel
          </button>
          <button
            onClick={() => handleExport('csv')}
            disabled={exportLoading}
            className="export-btn csv-btn"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '12px 20px',
              border: 'none',
              borderRadius: '8px',
              fontSize: '14px',
              fontWeight: '600',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              boxShadow: '0 2px 4px rgba(0, 0, 0, 0.1)',
              fontFamily: 'system-ui, -apple-system, sans-serif',
              background: '#3b82f6',
              color: 'white'
            }}
          >
            <Download size={16} />
            Export CSV
          </button>
        </div>
      </div>

      {/* Compact Date Range Controls */}
      <div className="compact-date-controls-card" style={{
        background: '#f8fafc',
        padding: '12px 16px',
        borderRadius: '8px',
        marginBottom: '20px',
        border: '1px solid #e2e8f0'
      }}>
        <div className="compact-date-inputs" style={{
          display: 'flex',
          alignItems: 'end',
          gap: '12px',
          flexWrap: 'wrap'
        }}>
          <div className="compact-date-input-group" style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '4px'
          }}>
            <label htmlFor="start-date" style={{
              fontSize: '10px',
              fontWeight: '600',
              color: '#64748b',
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
              fontFamily: 'system-ui, -apple-system, sans-serif'
            }}>Start Date</label>
            <input
              id="start-date"
              type="date"
              value={customDateRange.start_date}
              onChange={(e) => setCustomDateRange(prev => ({
                ...prev,
                start_date: e.target.value
              }))}
              className="compact-date-input"
              style={{
                padding: '6px 8px',
                border: '1px solid #d1d5db',
                borderRadius: '4px',
                fontSize: '11px',
                color: '#374151',
                background: 'white',
                minWidth: '120px',
                height: '32px',
                fontFamily: 'system-ui, -apple-system, sans-serif',
                cursor: 'pointer',
                transition: 'all 0.2s ease'
              }}
            />
          </div>
          <div className="compact-date-input-group" style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '4px'
          }}>
            <label htmlFor="end-date" style={{
              fontSize: '10px',
              fontWeight: '600',
              color: '#64748b',
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
              fontFamily: 'system-ui, -apple-system, sans-serif'
            }}>End Date</label>
            <input
              id="end-date"
              type="date"
              value={customDateRange.end_date}
              onChange={(e) => setCustomDateRange(prev => ({
                ...prev,
                end_date: e.target.value
              }))}
              className="compact-date-input"
              style={{
                padding: '6px 8px',
                border: '1px solid #d1d5db',
                borderRadius: '4px',
                fontSize: '11px',
                color: '#374151',
                background: 'white',
                minWidth: '120px',
                height: '32px',
                fontFamily: 'system-ui, -apple-system, sans-serif',
                cursor: 'pointer',
                transition: 'all 0.2s ease'
              }}
            />
          </div>
          <button
            onClick={fetchProfitLossData}
            className="compact-apply-dates-btn"
            disabled={loading}
            style={{
              padding: '6px 12px',
              background: '#3b82f6',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              fontSize: '11px',
              fontWeight: '600',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              height: '32px',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              boxShadow: '0 1px 2px rgba(59, 130, 246, 0.2)',
              fontFamily: 'system-ui, -apple-system, sans-serif'
            }}
          >
            Apply Dates
          </button>
        </div>
      </div>

      {/* Key Metrics Cards */}
      <div className="metrics-grid">
        <div className="metric-card revenue">
          <div className="metric-header">
            <DollarSign size={24} />
            <span>Total Revenue</span>
          </div>
          <div className="metric-value">{formatCurrency(current.total_revenue)}</div>
          <div className={`metric-change ${growth.revenue_growth >= 0 ? 'positive' : 'negative'}`}>
            {growth.revenue_growth >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
            {formatPercentage(Math.abs(growth.revenue_growth))} vs previous period
          </div>
        </div>



        <div className="metric-card expenses">
          <div className="metric-header">
            <BarChart3 size={24} />
            <span>Product Costs</span>
          </div>
          <div className="metric-value">{formatCurrency(current.total_expenses)}</div>
          <div className="metric-details">
            {reportData.product_cost_breakdown?.length || 0} product categories
          </div>
        </div>

        <div className="metric-card net-profit">
          <div className="metric-header">
            <TrendingUp size={24} />
            <span>Net Profit</span>
          </div>
          <div className="metric-value">{formatCurrency(current.net_profit)}</div>
          <div className="metric-details">
            Margin: {formatPercentage(current.net_margin_percent)}
          </div>
          <div className={`metric-change ${growth.net_profit_growth >= 0 ? 'positive' : 'negative'}`}>
            {growth.net_profit_growth >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
            {formatPercentage(Math.abs(growth.net_profit_growth))} vs previous period
          </div>
        </div>
      </div>

      {/* Charts Section */}
      <div className="charts-grid">
        <div className="chart-card">
          <h3>Profit Trend Comparison</h3>
          <div className="chart-container" style={{ height: '300px' }}>
            <Bar key={`bar-chart-${chartKey}`} data={profitTrendChartData} options={chartOptions} />
          </div>
        </div>

        <div className="chart-card">
          <h3>Product Cost Breakdown by Category</h3>
          <div className="chart-container" style={{ height: '300px' }}>
            <Pie key={`pie-chart-${chartKey}`} data={productCostBreakdownChartData} options={pieChartOptions} />
          </div>
        </div>
      </div>

      {/* Detailed Product Cost Table */}
      <div className="table-card">
        <h3>Product Cost by Category Details</h3>
        <table className="report-table">
          <thead>
            <tr>
              <th>Product Category</th>
              <th>Total Cost</th>
              <th>Products</th>
              <th>Quantity Sold</th>
              <th>% of Revenue</th>
            </tr>
          </thead>
          <tbody>
            {reportData.product_cost_breakdown?.map((product, index) => (
              <tr key={index}>
                <td>{product.category_display}</td>
                <td>{formatCurrency(product.total_cost)}</td>
                <td>{formatNumber(product.product_count)}</td>
                <td>{formatNumber(product.total_quantity)}</td>
                <td>{formatPercentage(product.percentage_of_revenue)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default ProfitLossReport;
