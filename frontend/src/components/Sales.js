import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useDashboard } from '../contexts/DashboardContext';
import { formatNumber, formatCurrency, formatDate } from '../utils/formatters';
import SaleForm from './SaleForm';
import { Plus, Search, Filter, Eye, Calendar, DollarSign, User, Package, Download } from 'lucide-react';
import './Sales.css';

const Sales = () => {
  const [sales, setSales] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showSaleForm, setShowSaleForm] = useState(false);
  const [selectedSale, setSelectedSale] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterPayment, setFilterPayment] = useState('');
  const [stats, setStats] = useState({
    totalSales: 0,
    totalRevenue: 0,
    averageOrderValue: 0,
    todaySales: 0
  });

  const { api } = useAuth();
  const { triggerRefresh } = useDashboard();

  const calculateStats = (salesData) => {
    const today = new Date().toDateString();
    const todaySales = salesData.filter(sale =>
      new Date(sale.date).toDateString() === today
    );

    const totalRevenue = salesData.reduce((sum, sale) => sum + parseFloat(sale.total), 0);
    const todayRevenue = todaySales.reduce((sum, sale) => sum + parseFloat(sale.total), 0);

    setStats({
      totalSales: salesData.length,
      totalRevenue: totalRevenue,
      averageOrderValue: salesData.length > 0 ? totalRevenue / salesData.length : 0,
      todaySales: todayRevenue
    });
  };

  const fetchSales = async () => {
    try {
      setLoading(true);
      const response = await api.get('/api/sales/');
      setSales(response.data);
      calculateStats(response.data);
      setError(null);
    } catch (err) {
      setError('Failed to fetch sales data');
      console.error('Error fetching sales:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSales();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCreateSale = async (saleData) => {
    try {
      const response = await api.post('/api/sales/', saleData);
      if (response.status === 201) {
        await fetchSales(); // Refresh sales list
        triggerRefresh(); // Trigger dashboard refresh
        setShowSaleForm(false);
        return { success: true };
      }
    } catch (err) {
      console.error('Error creating sale:', err);
      return {
        success: false,
        error: err.response?.data?.detail || 'Failed to create sale'
      };
    }
  };

  // PDF generation function
  const generateReceiptPDF = (sale) => {
    // Create a new window for printing
    const printWindow = window.open('', '_blank');

    // Generate HTML content for the receipt
    const receiptHTML = `
      <!DOCTYPE html>
      <html>
      <head>
        <title>Receipt #${sale.id}</title>
        <style>
          body {
            font-family: Arial, sans-serif;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
            line-height: 1.6;
          }
          .receipt-header {
            text-align: center;
            border-bottom: 2px solid #333;
            padding-bottom: 20px;
            margin-bottom: 20px;
          }
          .receipt-title {
            font-size: 24px;
            font-weight: bold;
            color: #333;
            margin-bottom: 10px;
          }
          .receipt-info {
            display: flex;
            justify-content: space-between;
            margin-bottom: 20px;
          }
          .info-section {
            flex: 1;
          }
          .info-item {
            margin-bottom: 8px;
          }
          .label {
            font-weight: bold;
            color: #555;
          }
          .value {
            color: #333;
          }
          .items-section {
            margin: 20px 0;
          }
          .items-header {
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 15px;
            color: #333;
          }
          .item {
            display: flex;
            justify-content: space-between;
            padding: 10px 0;
            border-bottom: 1px solid #eee;
          }
          .item-details {
            flex: 1;
          }
          .item-name {
            font-weight: bold;
            margin-bottom: 4px;
          }
          .item-quantity {
            color: #666;
            font-size: 14px;
          }
          .item-total {
            font-weight: bold;
            color: #333;
          }
          .receipt-total {
            border-top: 2px solid #333;
            padding-top: 15px;
            margin-top: 20px;
          }
          .total-line {
            display: flex;
            justify-content: space-between;
            margin-bottom: 8px;
          }
          .final-total {
            font-size: 18px;
            font-weight: bold;
            border-top: 1px solid #333;
            padding-top: 10px;
            margin-top: 10px;
          }
          @media print {
            body { margin: 0; }
          }
        </style>
      </head>
      <body>
        <div class="receipt-header">
          <div class="receipt-title">Smart Sales Receipt</div>
          <div>Receipt #${sale.id}</div>
        </div>

        <div class="receipt-info">
          <div class="info-section">
            <div class="info-item">
              <span class="label">Date:</span>
              <span class="value">${formatDate(sale.date)}</span>
            </div>
            <div class="info-item">
              <span class="label">Customer:</span>
              <span class="value">${sale.customer_name || 'N/A'}</span>
            </div>
            <div class="info-item">
              <span class="label">Employee:</span>
              <span class="value">${sale.employee_name || 'N/A'}</span>
            </div>
          </div>
          <div class="info-section">
            <div class="info-item">
              <span class="label">Payment Method:</span>
              <span class="value">${sale.payment_method}</span>
            </div>
            <div class="info-item">
              <span class="label">Status:</span>
              <span class="value">${sale.status || 'Completed'}</span>
            </div>
          </div>
        </div>

        <div class="items-section">
          <div class="items-header">Items Purchased</div>
          ${sale.items.map(item => `
            <div class="item">
              <div class="item-details">
                <div class="item-name">${item.product_name || `Product #${item.product}`}</div>
                <div class="item-quantity">Qty: ${item.quantity} × ${formatCurrency(item.price)}</div>
              </div>
              <div class="item-total">${formatCurrency(item.quantity * item.price)}</div>
            </div>
          `).join('')}
        </div>

        <div class="receipt-total">
          <div class="total-line">
            <span class="label">Subtotal:</span>
            <span class="value">${formatCurrency(sale.subtotal || sale.total / 1.15)}</span>
          </div>
          <div class="total-line">
            <span class="label">VAT (15%):</span>
            <span class="value">${formatCurrency(sale.vat_amount || (sale.total / 1.15) * 0.15)}</span>
          </div>
          <div class="total-line final-total">
            <span class="label">Total Amount:</span>
            <span class="value">${formatCurrency(sale.total)}</span>
          </div>
        </div>

        ${sale.notes ? `
          <div style="margin-top: 20px; padding: 15px; background: #f9f9f9; border-radius: 5px;">
            <strong>Notes:</strong> ${sale.notes}
          </div>
        ` : ''}
      </body>
      </html>
    `;

    // Write content to the new window
    printWindow.document.write(receiptHTML);
    printWindow.document.close();

    // Wait for content to load, then print
    printWindow.onload = function() {
      printWindow.print();
      printWindow.close();
    };
  };

  const filteredSales = sales.filter(sale => {
    const matchesSearch = sale.customer_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         sale.employee_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         sale.id.toString().includes(searchTerm);
    const matchesPayment = !filterPayment || sale.payment_method === filterPayment;

    return matchesSearch && matchesPayment;
  });

  // Smart sorting function for search results
  const getSortedSales = (sales, searchTerm) => {
    if (!searchTerm) {
      // No search term - sort by date (most recent first)
      return sales.sort((a, b) => new Date(b.date) - new Date(a.date));
    }

    // Check if search term is likely a Sale ID search (contains only digits)
    const isIdSearch = /^\d+$/.test(searchTerm.trim());

    if (isIdSearch) {
      // Sort by Sale ID relevance for ID searches
      return sales.sort((a, b) => {
        const aId = a.id.toString();
        const bId = b.id.toString();
        const searchNum = searchTerm.trim();

        // Exact match gets highest priority
        if (aId === searchNum && bId !== searchNum) return -1;
        if (bId === searchNum && aId !== searchNum) return 1;

        // Both exact matches or both non-exact - sort by ID number
        if ((aId === searchNum && bId === searchNum) || (aId !== searchNum && bId !== searchNum)) {
          return parseInt(aId) - parseInt(bId);
        }

        return 0;
      });
    } else {
      // For non-ID searches (customer/employee names), sort by date
      return sales.sort((a, b) => new Date(b.date) - new Date(a.date));
    }
  };

  // Get sales - show all results when searching, otherwise limit to 10 most recent
  const recentSales = getSortedSales(filteredSales, searchTerm)
    .slice(0, (searchTerm || filterPayment) ? filteredSales.length : 10);



  const getStatusBadge = (status) => {
    const statusClasses = {
      'Completed': 'status-completed',
      'Pending': 'status-pending',
      'Cancelled': 'status-cancelled'
    };
    return statusClasses[status] || 'status-default';
  };

  if (loading) {
    return (
      <div className="sales-loading">
        <div className="loading-spinner"></div>
        <p>Loading sales data...</p>
      </div>
    );
  }

  return (
    <div className="sales-container">
      {/* Header */}
      <div className="sales-header">
        <div className="header-content">
          <h1>Sales Management</h1>
          <p>Track and manage all sales transactions</p>
        </div>
        <button 
          className="create-sale-btn"
          onClick={() => setShowSaleForm(true)}
        >
          <Plus size={20} />
          New Sale
        </button>
      </div>

      {/* Stats Cards */}
      <div className="sales-stats">
        <div className="stat-card">
          <div className="stat-icon">
            <Package size={24} />
          </div>
          <div className="stat-content">
            <h3>{formatNumber(stats.totalSales)}</h3>
            <p>Total Sales</p>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">
            <DollarSign size={24} />
          </div>
          <div className="stat-content">
            <h3>{formatCurrency(stats.totalRevenue)}</h3>
            <p>Total Revenue</p>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">
            <Calendar size={24} />
          </div>
          <div className="stat-content">
            <h3>{formatCurrency(stats.todaySales)}</h3>
            <p>Today's Sales</p>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">
            <User size={24} />
          </div>
          <div className="stat-content">
            <h3>{formatCurrency(stats.averageOrderValue)}</h3>
            <p>Avg Order Value</p>
          </div>
        </div>
      </div>

      {/* Search and Filters */}
      <div className="sales-controls">
        <div className="search-section">
          <div className="search-box">
            <Search size={20} />
            <input
              type="text"
              placeholder="Search by customer, employee, or sale ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
        </div>
        
        <div className="filter-section">
          <div className="filter-group">
            <Filter size={16} />
            <select
              value={filterPayment}
              onChange={(e) => setFilterPayment(e.target.value)}
            >
              <option value="">All Payment Methods</option>
              <option value="Cash">Cash</option>
              <option value="Card">Card</option>
              <option value="Bank Transfer">Bank Transfer</option>
              <option value="Check">Check</option>
            </select>
          </div>
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="error-message">
          <span className="error-icon">⚠</span>
          {error}
          <button onClick={fetchSales} className="retry-btn">Retry</button>
        </div>
      )}

      {/* Sales Table */}
      <div className="sales-table-container">
        <table className="sales-table">
          <thead>
            <tr>
              <th>Sale ID</th>
              <th>Customer</th>
              <th>Employee</th>
              <th>Total</th>
              <th>Date</th>
              <th>Payment</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            {recentSales.length === 0 ? (
              <tr>
                <td colSpan="7" className="no-data">
                  <div className="no-data-content">
                    <Package size={48} />
                    <h3>No sales found</h3>
                    <p>
                      {searchTerm || filterPayment
                        ? 'No sales match your current filters.'
                        : 'Start by creating your first sale.'}
                    </p>
                  </div>
                </td>
              </tr>
            ) : (
              recentSales.map(sale => (
                <tr key={sale.id} className="sales-row">
                  <td>
                    <span className="sale-id">#{sale.id}</span>
                  </td>
                  <td>
                    <div className="customer-info">
                      <strong>{sale.customer_name}</strong>
                    </div>
                  </td>
                  <td>
                    <span className="employee-name">{sale.employee_name || 'N/A'}</span>
                  </td>
                  <td>
                    <span className="sale-total">{formatCurrency(sale.total)}</span>
                  </td>
                  <td>
                    <span className="sale-date">{formatDate(sale.date)}</span>
                  </td>
                  <td>
                    <span className="payment-method">{sale.payment_method}</span>
                  </td>
                  <td>
                    <div className="action-buttons">
                      <button
                        className="sales-view-btn"
                        onClick={() => setSelectedSale(sale)}
                        title="View Details"
                      >
                        <Eye size={12} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Sale Form Modal */}
      {showSaleForm && (
        <div className="sale-modal-overlay">
          <SaleForm
            onSubmit={handleCreateSale}
            onCancel={() => setShowSaleForm(false)}
            title="Create New Sale"
          />
        </div>
      )}

      {/* Sale Details Modal - Receipt Style */}
      {selectedSale && (
        <div className="modal-overlay">
          <div className="receipt-modal">
            <div className="receipt-container">
              {/* Receipt Header */}
              <div className="receipt-header">
                <div className="company-info">
                  <h2>TDC Smart-Sales</h2>
                  <p>Sales Receipt</p>
                </div>
                <button
                  className="close-btn"
                  onClick={() => setSelectedSale(null)}
                >
                  ×
                </button>
              </div>

              {/* Receipt Details */}
              <div className="receipt-details">
                <div className="receipt-info-row">
                  <div className="receipt-left">
                    <div className="info-item">
                      <span className="label">Receipt #:</span>
                      <span className="value">#{selectedSale.id}</span>
                    </div>
                    <div className="info-item">
                      <span className="label">Date:</span>
                      <span className="value">{formatDate(selectedSale.date)}</span>
                    </div>
                    <div className="info-item">
                      <span className="label">Employee:</span>
                      <span className="value">{selectedSale.employee_name || 'N/A'}</span>
                    </div>
                  </div>
                  <div className="receipt-right">
                    <div className="info-item">
                      <span className="label">Customer:</span>
                      <span className="value">{selectedSale.customer_name}</span>
                    </div>
                    <div className="info-item">
                      <span className="label">Payment:</span>
                      <span className="value">{selectedSale.payment_method}</span>
                    </div>
                    <div className="info-item">
                      <span className="label">Status:</span>
                      <span className={`status-badge ${getStatusBadge(selectedSale.status)}`}>
                        {selectedSale.status}
                      </span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Items Section */}
              {selectedSale.items && selectedSale.items.length > 0 && (
                <div className="receipt-items">
                  <div className="items-header">
                    <h3>Items Purchased</h3>
                  </div>
                  <div className="items-list">
                    {selectedSale.items.map((item, index) => (
                      <div key={index} className="receipt-item">
                        <div className="item-details">
                          <div className="item-name">{item.product_name || `Product #${item.product}`}</div>
                          <div className="item-quantity">Qty: {item.quantity} × {formatCurrency(item.price)}</div>
                        </div>
                        <div className="item-total">{formatCurrency(item.quantity * item.price)}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Receipt Total with VAT Breakdown */}
              <div className="receipt-total">
                <div className="vat-breakdown">
                  <div className="breakdown-line">
                    <span className="breakdown-label">Subtotal:</span>
                    <span className="breakdown-value">
                      {formatCurrency(selectedSale.subtotal || selectedSale.total / 1.15)}
                    </span>
                  </div>
                  <div className="breakdown-line">
                    <span className="breakdown-label">VAT (15%):</span>
                    <span className="breakdown-value">
                      {formatCurrency(selectedSale.vat_amount || (selectedSale.total / 1.15) * 0.15)}
                    </span>
                  </div>
                  <div className="total-line">
                    <span className="total-label">Total Amount:</span>
                    <span className="total-value">{formatCurrency(selectedSale.total)}</span>
                  </div>
                </div>
              </div>

              {/* Notes Section */}
              {selectedSale.notes && (
                <div className="receipt-notes">
                  <div className="notes-label">Notes:</div>
                  <div className="notes-content">{selectedSale.notes}</div>
                </div>
              )}

              {/* PDF Export Button */}
              <div className="receipt-actions">
                <button
                  className="pdf-export-btn"
                  onClick={() => generateReceiptPDF(selectedSale)}
                  title="Save as PDF"
                >
                  <Download size={16} />
                  Save PDF
                </button>
              </div>

              {/* Receipt Footer */}
              <div className="receipt-footer">
                <p>Thank you for your business!</p>
                <p>Generated on {new Date().toLocaleDateString()}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Sales;
