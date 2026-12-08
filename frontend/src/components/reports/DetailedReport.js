import React, { useState, useEffect } from 'react';
import { formatNumber, formatCurrency, formatPercentage } from '../../utils/formatters';
import { Download, Calendar, Filter, FileText } from 'lucide-react';
import './DetailedReport.css';

const DetailedReport = ({ dateRange, period, userRole, loading, setLoading, api }) => {
  const [reportData, setReportData] = useState(null);
  const [error, setError] = useState(null);
  const [exportLoading, setExportLoading] = useState(false);
  const [customDateRange, setCustomDateRange] = useState({
    start_date: dateRange.start_date || '',
    end_date: dateRange.end_date || ''
  });

  useEffect(() => {
    fetchDetailedReportData();
  }, [dateRange]);

  const fetchDetailedReportData = async () => {
    try {
      setLoading(true);
      setError(null);

      const params = new URLSearchParams({
        ...(dateRange.start_date && { start_date: dateRange.start_date }),
        ...(dateRange.end_date && { end_date: dateRange.end_date })
      }).toString();

      const response = await api.get(`/api/reports/detailed/?${params}`);
      setReportData(response.data);
    } catch (err) {
      console.error('Error fetching detailed report data:', err);
      if (err.response?.status === 403) {
        setError('Limited Access\n\nAs a Salesperson, you do not have the necessary permissions to access detailed financial reports. This section is only available to Managers and Administrators.');
      } else {
        setError('Failed to fetch detailed report data. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleDateRangeChange = (field, value) => {
    setCustomDateRange(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const applyDateRange = () => {
    if (customDateRange.start_date && customDateRange.end_date) {
      // Update parent date range
      const updatedRange = {
        start_date: customDateRange.start_date,
        end_date: customDateRange.end_date
      };
      // Trigger refetch with new dates
      fetchDetailedReportDataWithDates(updatedRange);
    }
  };

  const fetchDetailedReportDataWithDates = async (dateRangeOverride) => {
    try {
      setLoading(true);
      setError(null);

      const params = new URLSearchParams({
        ...(dateRangeOverride.start_date && { start_date: dateRangeOverride.start_date }),
        ...(dateRangeOverride.end_date && { end_date: dateRangeOverride.end_date })
      }).toString();

      const response = await api.get(`/api/reports/detailed/?${params}`);
      setReportData(response.data);
    } catch (err) {
      console.error('Error fetching detailed report data:', err);
      setError('Failed to fetch detailed report data. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (format) => {
    try {
      setExportLoading(true);
      
      const exportData = {
        format: format,
        start_date: reportData?.date_range?.start_date || customDateRange.start_date,
        end_date: reportData?.date_range?.end_date || customDateRange.end_date
      };

      const response = await api.post('/api/reports/detailed/export/', exportData, {
        responseType: 'blob'
      });

      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      
      const extension = format === 'excel' ? 'xlsx' : 'csv';
      const dateStr = `${exportData.start_date}_to_${exportData.end_date}`;
      link.setAttribute('download', `detailed_report_${dateStr}.${extension}`);
      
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



  if (error) {
    return (
      <div className="detailed-report-error">
        <div className="error-content">
          <h3>Error Loading Report</h3>
          <p>{error}</p>
          <button onClick={fetchDetailedReportData} className="retry-button">
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="detailed-report-loading">
        <div className="loading-spinner"></div>
        <p>Loading detailed report data...</p>
      </div>
    );
  }

  if (!reportData) {
    return (
      <div className="detailed-report-placeholder">
        <FileText size={48} />
        <h3>No Data Available</h3>
        <p>Please select a date range to view the detailed report.</p>
      </div>
    );
  }

  return (
    <div className="detailed-report">
      {/* Header with Export Options */}
      <div className="report-header">
        <div className="header-content">
          <h2>Detailed Sales Report</h2>
          <p>Period: {reportData.date_range.start_date} to {reportData.date_range.end_date}</p>
        </div>
        <div className="export-controls">
          <button
            onClick={() => handleExport('excel')}
            disabled={exportLoading}
            className="export-btn excel-btn"
          >
            <Download size={14} />
            Export Excel
          </button>
          <button
            onClick={() => handleExport('csv')}
            disabled={exportLoading}
            className="export-btn csv-btn"
          >
            <Download size={14} />
            Export CSV
          </button>
        </div>
      </div>

      {/* Compact Date Controls */}
      <div className="compact-date-controls">
        <div className="compact-control-group">
          <label>
            <Calendar size={12} />
            Start Date
          </label>
          <input
            type="date"
            value={customDateRange.start_date}
            onChange={(e) => handleDateRangeChange('start_date', e.target.value)}
            className="compact-control-input"
          />
        </div>

        <div className="compact-control-group">
          <label>
            <Calendar size={12} />
            End Date
          </label>
          <input
            type="date"
            value={customDateRange.end_date}
            onChange={(e) => handleDateRangeChange('end_date', e.target.value)}
            className="compact-control-input"
          />
        </div>

        <button
          onClick={applyDateRange}
          disabled={!customDateRange.start_date || !customDateRange.end_date}
          className="apply-dates-btn"
        >
          Apply Dates
        </button>
      </div>

      {/* Summary Cards */}
      <div className="summary-cards">
        <div className="summary-card">
          <h4>Total Products</h4>
          <div className="summary-value">{formatNumber(reportData.summary.total_products)}</div>
        </div>
        <div className="summary-card">
          <h4>Total Revenue</h4>
          <div className="summary-value">{formatCurrency(reportData.summary.total_revenue)}</div>
        </div>
        <div className="summary-card">
          <h4>Total Profit</h4>
          <div className="summary-value">{formatCurrency(reportData.summary.total_profit)}</div>
        </div>
        <div className="summary-card">
          <h4>Overall Margin</h4>
          <div className="summary-value">{formatPercentage(reportData.summary.overall_profit_margin)}</div>
        </div>
      </div>

      {/* Detailed Data Table */}
      <div className="detailed-table-container">
        <h3>Product Performance Details</h3>
        <div className="table-wrapper">
          <table className="detailed-report-table">
            <thead>
              <tr>
                <th>Product Name</th>
                <th>Units Sold</th>
                <th>Selling Price (per unit)</th>
                <th>Cost (per unit)</th>
                <th>Revenue</th>
                <th>Cost of Goods Sold</th>
                <th>Profit</th>
                <th>Profit Margin (%)</th>
              </tr>
            </thead>
            <tbody>
              {reportData.detailed_data?.map((item, index) => (
                <tr key={index}>
                  <td className="product-name">{item.product_name}</td>
                  <td className="units-sold">{formatNumber(item.units_sold)}</td>
                  <td className="selling-price">{formatCurrency(item.selling_price_per_unit)}</td>
                  <td className="cost-price">{formatCurrency(item.cost_per_unit)}</td>
                  <td className="revenue">{formatCurrency(item.revenue)}</td>
                  <td className="cogs">{formatCurrency(item.cost_of_goods_sold)}</td>
                  <td className={`profit ${item.profit >= 0 ? 'positive' : 'negative'}`}>
                    {formatCurrency(item.profit)}
                  </td>
                  <td className={`margin ${item.profit_margin_percent >= 20 ? 'high' : item.profit_margin_percent >= 10 ? 'medium' : 'low'}`}>
                    {formatPercentage(item.profit_margin_percent)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default DetailedReport;
