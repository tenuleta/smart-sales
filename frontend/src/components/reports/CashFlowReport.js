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
import { Line, Pie } from 'react-chartjs-2';
import {
  TrendingUp, TrendingDown, Activity,
  Download, BarChart3
} from 'lucide-react';
import '../Reports.css';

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

const CashFlowReport = ({ dateRange, period, userRole, loading, setLoading, api }) => {
  const [reportData, setReportData] = useState(null);
  const [error, setError] = useState(null);
  const [exportLoading, setExportLoading] = useState(false);
  const [chartKey, setChartKey] = useState(0);

  useEffect(() => {
    fetchCashFlowData();
  }, [dateRange, period]);

  const fetchCashFlowData = async () => {
    try {
      setLoading(true);
      setError(null);

      const params = new URLSearchParams({
        type: 'cash_flow_comprehensive',
        period: period,
        ...(dateRange.start_date && { start_date: dateRange.start_date }),
        ...(dateRange.end_date && { end_date: dateRange.end_date })
      }).toString();

      const response = await api.get(`/api/reports/financial/?${params}`);
      setReportData(response.data);
      setChartKey(prev => prev + 1); // Force chart re-render
    } catch (err) {
      console.error('Error fetching cash flow data:', err);
      if (err.response?.status === 403) {
        setError('Limited Access\n\nAs a Salesperson, you do not have the necessary permissions to access user management data. This section is only available to Managers and Administrators.');
      } else {
        setError('Failed to fetch cash flow data. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (format) => {
    try {
      setExportLoading(true);
      
      const exportData = {
        report_type: 'cash_flow_comprehensive',
        format: format,
        period: period,
        ...(dateRange.start_date && { start_date: dateRange.start_date }),
        ...(dateRange.end_date && { end_date: dateRange.end_date })
      };

      const response = await api.post('/api/reports/financial/export/', exportData, {
        responseType: 'blob'
      });

      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `cash_flow_report.${format === 'excel' ? 'xlsx' : 'csv'}`);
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
  const cashFlowTimelineData = {
    labels: reportData?.cash_flow_timeline?.map(item => {
      const date = new Date(item.period);
      return date.toLocaleDateString();
    }) || [],
    datasets: [
      {
        label: 'Cash Inflow',
        data: reportData?.cash_flow_timeline?.map(item => item.cash_inflow) || [],
        borderColor: '#10b981',
        backgroundColor: 'rgba(16, 185, 129, 0.1)',
        tension: 0.4,
        fill: false
      },
      {
        label: 'Cash Outflow',
        data: reportData?.cash_flow_timeline?.map(item => item.cash_outflow) || [],
        borderColor: '#ef4444',
        backgroundColor: 'rgba(239, 68, 68, 0.1)',
        tension: 0.4,
        fill: false
      },
      {
        label: 'Net Cash Flow',
        data: reportData?.cash_flow_timeline?.map(item => item.net_cash_flow) || [],
        borderColor: '#3b82f6',
        backgroundColor: 'rgba(59, 130, 246, 0.1)',
        tension: 0.4,
        fill: true
      }
    ]
  };

  const paymentMethodData = {
    labels: reportData?.payment_method_analysis?.map(item => item.payment_method) || [],
    datasets: [{
      data: reportData?.payment_method_analysis?.map(item => item.total_amount) || [],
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
        <button onClick={fetchCashFlowData} className="retry-button">
          Try Again
        </button>
      </div>
    );
  }

  if (!reportData) {
    return (
      <div className="report-placeholder">
        <p>Loading Cash Flow data...</p>
      </div>
    );
  }

  const summary = reportData.summary_metrics;

  return (
    <div className="cash-flow-report">
      {/* Header with Export Options */}
      <div className="report-header">
        <div className="header-content">
          <h2>Cash Flow Statement</h2>
          <p>Period: {reportData.date_range.start_date} to {reportData.date_range.end_date}</p>
        </div>
        <div className="export-controls">
          <button 
            onClick={() => handleExport('excel')} 
            disabled={exportLoading}
            className="export-btn excel-btn"
          >
            <Download size={16} />
            Export Excel
          </button>
          <button 
            onClick={() => handleExport('csv')} 
            disabled={exportLoading}
            className="export-btn csv-btn"
          >
            <Download size={16} />
            Export CSV
          </button>
        </div>
      </div>

      {/* Key Metrics Cards */}
      <div className="metrics-grid">
        <div className="metric-card inflows">
          <div className="metric-header">
            <TrendingUp size={24} />
            <span>Total Cash Inflows</span>
          </div>
          <div className="metric-value">{formatCurrency(summary.total_cash_inflows)}</div>
          <div className="metric-details">
            Avg Daily: {formatCurrency(summary.average_daily_inflow)}
          </div>
        </div>

        <div className="metric-card outflows">
          <div className="metric-header">
            <TrendingDown size={24} />
            <span>Total Cash Outflows</span>
          </div>
          <div className="metric-value">{formatCurrency(summary.total_cash_outflows)}</div>
          <div className="metric-details">
            Avg Daily: {formatCurrency(summary.average_daily_outflow)}
          </div>
        </div>

        <div className="metric-card net-flow">
          <div className="metric-header">
            <Activity size={24} />
            <span>Net Cash Flow</span>
          </div>
          <div className={`metric-value ${summary.net_cash_flow >= 0 ? 'positive' : 'negative'}`}>
            {formatCurrency(summary.net_cash_flow)}
          </div>
          <div className="metric-details">
            {summary.net_cash_flow >= 0 ? 'Positive' : 'Negative'} cash flow
          </div>
        </div>

        <div className="metric-card ratio">
          <div className="metric-header">
            <BarChart3 size={24} />
            <span>Operating Cash Flow Ratio</span>
          </div>
          <div className="metric-value">{formatPercentage(summary.operating_cash_flow_ratio)}</div>
          <div className="metric-details">
            Cash efficiency metric
          </div>
        </div>
      </div>

      {/* Cash Flow Timeline Chart */}
      <div className="chart-card full-width">
        <h3>Cash Flow Timeline</h3>
        <div className="chart-container" style={{ height: '400px' }}>
          <Line key={`line-chart-${chartKey}`} data={cashFlowTimelineData} options={chartOptions} />
        </div>
      </div>

      {/* Charts Section */}
      <div className="charts-grid">
        <div className="chart-card">
          <h3>Payment Method Distribution</h3>
          <div className="chart-container" style={{ height: '300px' }}>
            <Pie key={`pie-chart-${chartKey}`} data={paymentMethodData} options={pieChartOptions} />
          </div>
        </div>

        <div className="chart-card">
          <h3>Cash Flow Summary</h3>
          <div className="summary-stats">
            <div className="stat-item">
              <span className="stat-label">Cash Conversion Efficiency</span>
              <span className="stat-value">
                {formatPercentage((summary.net_cash_flow / summary.total_cash_inflows) * 100)}
              </span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Outflow Ratio</span>
              <span className="stat-value">
                {formatPercentage((summary.total_cash_outflows / summary.total_cash_inflows) * 100)}
              </span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Daily Net Flow</span>
              <span className="stat-value">
                {formatCurrency((summary.net_cash_flow / ((new Date(reportData.date_range.end_date) - new Date(reportData.date_range.start_date)) / (1000 * 60 * 60 * 24) + 1)))}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Payment Method Analysis Table */}
      <div className="table-card">
        <h3>Payment Method Analysis</h3>
        <table className="report-table">
          <thead>
            <tr>
              <th>Payment Method</th>
              <th>Total Amount</th>
              <th>Transaction Count</th>
              <th>Average Transaction</th>
              <th>% of Total</th>
            </tr>
          </thead>
          <tbody>
            {reportData.payment_method_analysis?.map((payment, index) => (
              <tr key={index}>
                <td>{payment.payment_method}</td>
                <td>{formatCurrency(payment.total_amount)}</td>
                <td>{formatNumber(payment.transaction_count)}</td>
                <td>{formatCurrency(payment.average_transaction)}</td>
                <td>{formatPercentage(payment.percentage_of_total)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Cash Flow Timeline Table */}
      <div className="table-card">
        <h3>Cash Flow Timeline Details</h3>
        <table className="report-table">
          <thead>
            <tr>
              <th>Period</th>
              <th>Cash Inflow</th>
              <th>Cash Outflow</th>
              <th>Net Cash Flow</th>
              <th>Transactions</th>
            </tr>
          </thead>
          <tbody>
            {reportData.cash_flow_timeline?.map((flow, index) => (
              <tr key={index}>
                <td>{new Date(flow.period).toLocaleDateString()}</td>
                <td className="positive">{formatCurrency(flow.cash_inflow)}</td>
                <td className="negative">{formatCurrency(flow.cash_outflow)}</td>
                <td className={flow.net_cash_flow >= 0 ? 'positive' : 'negative'}>
                  {formatCurrency(flow.net_cash_flow)}
                </td>
                <td>{formatNumber(flow.transaction_count)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default CashFlowReport;
