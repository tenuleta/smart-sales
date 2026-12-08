import React, { useState, useEffect } from 'react';
import { Bar } from 'react-chartjs-2';
import { formatNumber, formatCurrency } from '../utils/formatters';
import { Trophy, Medal, Award, Calendar, Filter, RotateCcw } from 'lucide-react';

const SalesRepPerformanceReport = ({ dateRange, period, userRole, loading, setLoading, api }) => {
  const [reportData, setReportData] = useState(null);
  const [error, setError] = useState(null);

  // Local date filter state
  const [tempDateRange, setTempDateRange] = useState({
    start_date: '',
    end_date: ''
  });
  const [isApplyingFilter, setIsApplyingFilter] = useState(false);
  const [localDateRange, setLocalDateRange] = useState({
    start_date: '',
    end_date: ''
  });

  // Initialize with default date range (last 90 days)
  useEffect(() => {
    const today = new Date();
    const ninetyDaysAgo = new Date(today);
    ninetyDaysAgo.setDate(today.getDate() - 90);

    if (!localDateRange.start_date && !localDateRange.end_date) {
      const startDateStr = ninetyDaysAgo.toISOString().split('T')[0];
      const endDateStr = today.toISOString().split('T')[0];

      setLocalDateRange({
        start_date: startDateStr,
        end_date: endDateStr
      });
      setTempDateRange({
        start_date: startDateStr,
        end_date: endDateStr
      });
    }
  }, []);

  useEffect(() => {
    fetchSalesRepPerformanceData();
  }, [dateRange, period, localDateRange]);

  const fetchSalesRepPerformanceData = async () => {
    try {
      setLoading(true);
      setError(null);

      // Use local date range if available, otherwise fall back to parent dateRange
      const effectiveDateRange = localDateRange.start_date || localDateRange.end_date
        ? localDateRange
        : dateRange;

      const params = new URLSearchParams({
        ...(effectiveDateRange.start_date && { start_date: effectiveDateRange.start_date }),
        ...(effectiveDateRange.end_date && { end_date: effectiveDateRange.end_date })
      }).toString();

      const response = await api.get(`/api/reports/sales-rep-performance/?${params}`);
      setReportData(response.data);
    } catch (err) {
      console.error('Error fetching sales rep performance data:', err);
      if (err.response?.status === 403) {
        setError('Limited Access\n\nAs a Salesperson, you do not have the necessary permissions to access user management data. This section is only available to Managers and Administrators.');
      } else {
        setError('Failed to fetch sales rep performance data. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  // Date filter handlers
  const handleDateChange = (field, value) => {
    setTempDateRange(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const validateDateRange = () => {
    if (tempDateRange.start_date && tempDateRange.end_date) {
      return new Date(tempDateRange.start_date) <= new Date(tempDateRange.end_date);
    }
    return true;
  };

  const handleApplyFilter = async () => {
    if (!validateDateRange()) {
      setError('Start date cannot be after end date.');
      return;
    }

    setIsApplyingFilter(true);
    setError(null);

    setLocalDateRange({
      start_date: tempDateRange.start_date,
      end_date: tempDateRange.end_date
    });

    setIsApplyingFilter(false);
  };

  const handleResetFilter = () => {
    const today = new Date();
    const ninetyDaysAgo = new Date(today);
    ninetyDaysAgo.setDate(today.getDate() - 90);

    const startDateStr = ninetyDaysAgo.toISOString().split('T')[0];
    const endDateStr = today.toISOString().split('T')[0];

    setTempDateRange({
      start_date: startDateStr,
      end_date: endDateStr
    });

    setLocalDateRange({
      start_date: startDateStr,
      end_date: endDateStr
    });

    setError(null);
  };



  const getRankIcon = (rank) => {
    switch (rank) {
      case 1: return <Trophy size={20} className="rank-icon gold" />;
      case 2: return <Medal size={20} className="rank-icon silver" />;
      case 3: return <Award size={20} className="rank-icon bronze" />;
      default: return <span className="rank-number">#{rank}</span>;
    }
  };

  const getRankClass = (rank) => {
    if (rank <= 3) return `rank-${rank}`;
    return 'rank-other';
  };

  // Chart configurations
  const revenueChartData = {
    labels: reportData?.sales_rep_performance?.slice(0, 10).map(rep => rep.rep_name) || [],
    datasets: [{
      label: 'Total Revenue',
      data: reportData?.sales_rep_performance?.slice(0, 10).map(rep => rep.total_revenue) || [],
      backgroundColor: [
        '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
        '#06b6d4', '#84cc16', '#f97316', '#ec4899', '#6366f1'
      ],
      borderColor: '#ffffff',
      borderWidth: 2
    }]
  };

  const salesCountChartData = {
    labels: reportData?.sales_rep_performance?.slice(0, 10).map(rep => rep.rep_name) || [],
    datasets: [{
      label: 'Total Sales',
      data: reportData?.sales_rep_performance?.slice(0, 10).map(rep => rep.total_sales) || [],
      backgroundColor: '#10b981',
      borderColor: '#059669',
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
      }
    }
  };

  const barChartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
      },
    },
    scales: {
      y: {
        beginAtZero: true
      }
    }
  };

  if (error) {
    return (
      <div className="report-error">
        <p>{error}</p>
        <button onClick={fetchSalesRepPerformanceData} className="retry-button">
          Try Again
        </button>
      </div>
    );
  }

  if (!reportData) {
    return (
      <div className="report-placeholder">
        <p>Loading sales representative performance data...</p>
      </div>
    );
  }

  return (
    <div className="sales-rep-performance-report">
      {/* Date Filter Section */}
      <div className="date-filter-section compact">
        <div className="date-filter-header">
          <Calendar size={16} />
        </div>
        <div className="date-filter-controls">
          <div className="date-picker-group">
            <label>Start Date</label>
            <input
              type="date"
              value={tempDateRange.start_date}
              onChange={(e) => handleDateChange('start_date', e.target.value)}
              max={new Date().toISOString().split('T')[0]}
              className="date-picker-input"
            />
          </div>

          <div className="date-picker-group">
            <label>End Date</label>
            <input
              type="date"
              value={tempDateRange.end_date}
              onChange={(e) => handleDateChange('end_date', e.target.value)}
              min={tempDateRange.start_date}
              max={new Date().toISOString().split('T')[0]}
              className="date-picker-input"
            />
          </div>

          <div className="date-filter-buttons">
            <button
              onClick={handleApplyFilter}
              disabled={isApplyingFilter || (!tempDateRange.start_date && !tempDateRange.end_date)}
              className="apply-filter-btn"
            >
              {isApplyingFilter ? (
                <>
                  <div className="loading-spinner-small"></div>
                  Applying...
                </>
              ) : (
                <>
                  <Filter size={16} />
                  Apply Filter
                </>
              )}
            </button>

            <button
              onClick={handleResetFilter}
              className="reset-filter-btn"
            >
              <RotateCcw size={16} />
              Reset
            </button>
          </div>
        </div>

        {localDateRange.start_date && localDateRange.end_date && (
          <div className="active-filter-info">
            <span>Showing data from {localDateRange.start_date} to {localDateRange.end_date}</span>
          </div>
        )}
      </div>

      <div className="report-grid">
        {/* Summary Metrics */}
        <div className="report-card full-width">
          <h3>Team Performance Summary</h3>
          <div className="metrics-grid">
            <div className="metric-card">
              <h4>Total Sales Reps</h4>
              <div className="metric-value">
                {formatNumber(reportData.summary?.total_reps)}
              </div>
            </div>
            
            <div className="metric-card">
              <h4>Total Team Revenue</h4>
              <div className="metric-value">
                {formatCurrency(reportData.summary?.total_revenue)}
              </div>
            </div>
            
            <div className="metric-card">
              <h4>Total Team Sales</h4>
              <div className="metric-value">
                {formatNumber(reportData.summary?.total_sales)}
              </div>
            </div>

            <div className="metric-card">
              <h4>Average Sale Value</h4>
              <div className="metric-value">
                {formatCurrency(reportData.summary?.average_sale_value)}
              </div>
            </div>
          </div>
        </div>

        {/* Top Performers Leaderboard */}
        <div className="report-card">
          <h3>Top Performers Leaderboard</h3>
          <div className="leaderboard">
            {reportData.sales_rep_performance?.slice(0, 5).map((rep, index) => (
              <div key={rep.rep_id} className={`leaderboard-item ${getRankClass(rep.rank)}`}>
                <div className="rank-section">
                  {getRankIcon(rep.rank)}
                </div>
                <div className="rep-info">
                  <div className="rep-name">{rep.rep_name}</div>
                  <div className="rep-role">{rep.role}</div>
                </div>
                <div className="rep-metrics">
                  <div className="metric">
                    <span className="metric-label">Revenue</span>
                    <span className="metric-value">{formatCurrency(rep.total_revenue)}</span>
                  </div>
                  <div className="metric">
                    <span className="metric-label">Sales</span>
                    <span className="metric-value">{formatNumber(rep.total_sales)}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Revenue by Rep Chart */}
        <div className="report-card">
          <h3>Revenue by Sales Rep</h3>
          <div className="chart-container" style={{ height: '280px' }}>
            <Bar data={revenueChartData} options={chartOptions} />
          </div>
        </div>

        {/* Sales Count Chart */}
        <div className="report-card">
          <h3>Sales Count by Rep</h3>
          <div className="chart-container" style={{ height: '280px' }}>
            <Bar data={salesCountChartData} options={barChartOptions} />
          </div>
        </div>



        {/* Detailed Performance Table */}
        <div className="report-card full-width">
          <h3>Detailed Performance Metrics</h3>
          <table className="report-table">
            <thead>
              <tr>
                <th>Rank</th>
                <th>Sales Rep</th>
                <th>Role</th>
                <th>Total Revenue</th>
                <th>Total Sales</th>
                <th>Avg Sale Value</th>

              </tr>
            </thead>
            <tbody>
              {reportData.sales_rep_performance?.map((rep) => (
                <tr key={rep.rep_id} className={getRankClass(rep.rank)}>
                  <td>
                    <div className="rank-cell">
                      {getRankIcon(rep.rank)}
                    </div>
                  </td>
                  <td className="rep-name-cell">{rep.rep_name}</td>
                  <td>{rep.role}</td>
                  <td>{formatCurrency(rep.total_revenue)}</td>
                  <td>{formatNumber(rep.total_sales)}</td>
                  <td>{formatCurrency(rep.average_sale_value)}</td>

                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default SalesRepPerformanceReport;
