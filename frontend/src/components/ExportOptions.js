import React, { useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { Download, FileText, Table, Code, Mail, Calendar, Settings } from 'lucide-react';

const ExportOptions = ({ dateRange, period, userRole, loading, setLoading, api }) => {
  const [exportConfig, setExportConfig] = useState({
    report_type: 'sales_performance',
    format: 'csv',
    period: period,
    start_date: dateRange.start_date,
    end_date: dateRange.end_date,
    financial_type: 'profit_margin'
  });
  const [exportStatus, setExportStatus] = useState(null);
  const [error, setError] = useState(null);

  const exportFormats = [
    {
      id: 'csv',
      label: 'CSV',
      icon: Table,
      description: 'Comma-separated values for spreadsheet applications',
      extension: '.csv'
    },
    {
      id: 'json',
      label: 'JSON',
      icon: Code,
      description: 'JavaScript Object Notation for API integration',
      extension: '.json'
    }
  ];

  const reportTypes = [
    {
      id: 'sales_performance',
      label: 'Sales Performance',
      description: 'Revenue trends, transactions, and category breakdowns'
    },
    {
      id: 'sales_rep_performance',
      label: 'Sales Rep Performance',
      description: 'Individual sales metrics and rankings'
    },
    {
      id: 'financial',
      label: 'Financial Report',
      description: 'Profit margins and cash flow analysis'
    }
  ];

  const financialTypes = [
    {
      id: 'profit_margin',
      label: 'Profit Margin Analysis',
      description: 'Product and category profit margins'
    }
  ];

  const handleConfigChange = (field, value) => {
    setExportConfig(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleExport = async () => {
    try {
      setLoading(true);
      setError(null);
      setExportStatus('Generating report...');

      const exportData = {
        ...exportConfig,
        start_date: dateRange.start_date || exportConfig.start_date,
        end_date: dateRange.end_date || exportConfig.end_date,
        period: period || exportConfig.period
      };

      const response = await api.post('/api/reports/export/', exportData, {
        responseType: 'blob' // For file downloads
      });
      
      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      
      const format = exportFormats.find(f => f.id === exportConfig.format);
      const timestamp = new Date().toISOString().split('T')[0];
      link.setAttribute('download', `${exportConfig.report_type}_${timestamp}${format.extension}`);
      
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);

      setExportStatus('Export completed successfully!');
      setTimeout(() => setExportStatus(null), 3000);
    } catch (err) {
      console.error('Error exporting report:', err);
      if (err.response?.status === 403) {
        setError('You don\'t have the necessary permissions to export reports.');
      } else {
        setError('Failed to export report. Please try again.');
      }
      setExportStatus(null);
    } finally {
      setLoading(false);
    }
  };

  const isExportDisabled = () => {
    return loading || !exportConfig.report_type || !exportConfig.format;
  };

  return (
    <div className="export-options">
      <div className="export-container">
        <div className="export-header">
          <h2>Export Reports</h2>
          <p>Download reports in various formats for external analysis and sharing</p>
        </div>

        <div className="export-grid">
          {/* Report Type Selection */}
          <div className="export-section">
            <h3>
              <FileText size={20} />
              Select Report Type
            </h3>
            <div className="option-grid">
              {reportTypes.map(type => (
                <div
                  key={type.id}
                  className={`option-card ${exportConfig.report_type === type.id ? 'selected' : ''}`}
                  onClick={() => handleConfigChange('report_type', type.id)}
                >
                  <div className="option-header">
                    <h4>{type.label}</h4>
                  </div>
                  <p>{type.description}</p>
                </div>
              ))}
            </div>

            {/* Financial Report Sub-type */}
            {exportConfig.report_type === 'financial' && (
              <div className="sub-options">
                <h4>Financial Report Type</h4>
                <div className="sub-option-grid">
                  {financialTypes.map(type => (
                    <div
                      key={type.id}
                      className={`sub-option-card ${exportConfig.financial_type === type.id ? 'selected' : ''}`}
                      onClick={() => handleConfigChange('financial_type', type.id)}
                    >
                      <h5>{type.label}</h5>
                      <p>{type.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Export Format Selection */}
          <div className="export-section">
            <h3>
              <Download size={20} />
              Select Export Format
            </h3>
            <div className="format-grid">
              {exportFormats.map(format => {
                const IconComponent = format.icon;
                return (
                  <div
                    key={format.id}
                    className={`format-card ${exportConfig.format === format.id ? 'selected' : ''}`}
                    onClick={() => handleConfigChange('format', format.id)}
                  >
                    <div className="format-icon">
                      <IconComponent size={24} />
                    </div>
                    <div className="format-info">
                      <h4>{format.label}</h4>
                      <p>{format.description}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Export Configuration */}
          <div className="export-section">
            <h3>
              <Settings size={20} />
              Export Configuration
            </h3>
            <div className="config-form">
              <div className="form-group">
                <label>Period</label>
                <select
                  value={exportConfig.period}
                  onChange={(e) => handleConfigChange('period', e.target.value)}
                  className="form-select"
                >
                  <option value="daily">Daily</option>
                  <option value="monthly">Monthly</option>
                  <option value="quarterly">Quarterly</option>
                  <option value="yearly">Yearly</option>
                </select>
              </div>

              <div className="form-group">
                <label>Start Date</label>
                <input
                  type="date"
                  value={exportConfig.start_date}
                  onChange={(e) => handleConfigChange('start_date', e.target.value)}
                  className="form-input"
                />
              </div>

              <div className="form-group">
                <label>End Date</label>
                <input
                  type="date"
                  value={exportConfig.end_date}
                  onChange={(e) => handleConfigChange('end_date', e.target.value)}
                  className="form-input"
                />
              </div>
            </div>
          </div>

          {/* Export Actions */}
          <div className="export-section">
            <h3>
              <Download size={20} />
              Export Actions
            </h3>
            <div className="export-actions">
              <button
                onClick={handleExport}
                disabled={isExportDisabled()}
                className={`export-button primary ${isExportDisabled() ? 'disabled' : ''}`}
              >
                <Download size={20} />
                {loading ? 'Exporting...' : 'Export Report'}
              </button>

              {exportStatus && (
                <div className="export-status success">
                  {exportStatus}
                </div>
              )}

              {error && (
                <div className="export-status error">
                  {error}
                </div>
              )}
            </div>

            {/* Export Preview */}
            <div className="export-preview">
              <h4>Export Preview</h4>
              <div className="preview-details">
                <div className="preview-item">
                  <span className="preview-label">Report Type:</span>
                  <span className="preview-value">
                    {reportTypes.find(t => t.id === exportConfig.report_type)?.label}
                    {exportConfig.report_type === 'financial' && 
                      ` (${financialTypes.find(t => t.id === exportConfig.financial_type)?.label})`
                    }
                  </span>
                </div>
                <div className="preview-item">
                  <span className="preview-label">Format:</span>
                  <span className="preview-value">
                    {exportFormats.find(f => f.id === exportConfig.format)?.label}
                  </span>
                </div>
                <div className="preview-item">
                  <span className="preview-label">Period:</span>
                  <span className="preview-value">{exportConfig.period}</span>
                </div>
                {exportConfig.start_date && (
                  <div className="preview-item">
                    <span className="preview-label">Date Range:</span>
                    <span className="preview-value">
                      {exportConfig.start_date} to {exportConfig.end_date || 'Present'}
                    </span>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ExportOptions;
