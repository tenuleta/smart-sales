import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import CustomerBehaviorAnalytics from './CustomerBehaviorAnalytics';
import './CustomerDetails.css';
import { formatEthiopianPhone } from '../utils/phoneUtils';

const CustomerDetails = ({ customer, onEdit }) => {
  const [activeTab, setActiveTab] = useState('overview');
  const [sales, setSales] = useState([]);
  const [filteredSales, setFilteredSales] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchFilters, setSearchFilters] = useState({
    saleId: '',
    dateFrom: '',
    dateTo: ''
  });
  const [stats, setStats] = useState({
    totalSpent: 0,
    totalOrders: 0,
    averageOrderValue: 0,
    lastOrderDate: null,
  });
  const { api } = useAuth();

  useEffect(() => {
    if (customer) {
      fetchCustomerSales();
    }
  }, [customer]);

  const fetchCustomerSales = async () => {
    try {
      setLoading(true);
      const response = await api.get(`/api/sales/?customer=${customer.id}`);
      const customerSales = response.data.filter(sale => sale.customer === customer.id);
      setSales(customerSales);
      setFilteredSales(customerSales);
      calculateStats(customerSales);
      setError(null);
    } catch (err) {
      setError('Failed to fetch sales history');
      console.error('Error fetching sales:', err);
    } finally {
      setLoading(false);
    }
  };

  const calculateStats = (salesData) => {
    const totalSpent = salesData.reduce((sum, sale) => sum + parseFloat(sale.total), 0);
    const totalOrders = salesData.length;
    const averageOrderValue = totalOrders > 0 ? totalSpent / totalOrders : 0;
    const lastOrderDate = salesData.length > 0 
      ? new Date(Math.max(...salesData.map(sale => new Date(sale.date))))
      : null;

    setStats({
      totalSpent,
      totalOrders,
      averageOrderValue,
      lastOrderDate,
    });
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  const formatCurrency = (amount) => {
    return `ETB ${parseFloat(amount).toFixed(2)}`;
  };

  const handleFilterChange = (filterType, value) => {
    const newFilters = { ...searchFilters, [filterType]: value };
    setSearchFilters(newFilters);
    applyFilters(newFilters);
  };

  const applyFilters = (filters) => {
    let filtered = [...sales];

    // Filter by Sale ID
    if (filters.saleId.trim()) {
      filtered = filtered.filter(sale =>
        sale.id.toString().includes(filters.saleId.trim())
      );
    }

    // Filter by Date Range
    if (filters.dateFrom) {
      const fromDate = new Date(filters.dateFrom);
      filtered = filtered.filter(sale =>
        new Date(sale.date) >= fromDate
      );
    }

    if (filters.dateTo) {
      const toDate = new Date(filters.dateTo);
      toDate.setHours(23, 59, 59, 999); // Include the entire day
      filtered = filtered.filter(sale =>
        new Date(sale.date) <= toDate
      );
    }

    setFilteredSales(filtered);
  };

  const clearFilters = () => {
    setSearchFilters({
      saleId: '',
      dateFrom: '',
      dateTo: ''
    });
    setFilteredSales(sales);
  };

  const getActiveFiltersCount = () => {
    let count = 0;
    if (searchFilters.saleId.trim()) count++;
    if (searchFilters.dateFrom) count++;
    if (searchFilters.dateTo) count++;
    return count;
  };

  const renderTabContent = () => {
    switch (activeTab) {
      case 'overview':
        return (
          <div className="tab-content">
            {/* Customer Stats */}
            <div className="customer-stats">
              <div className="stat-card">
                <div className="stat-icon">💰</div>
                <div className="stat-content">
                  <h4>Total Spent</h4>
                  <p className="stat-value">{formatCurrency(stats.totalSpent)}</p>
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-icon">📦</div>
                <div className="stat-content">
                  <h4>Total Orders</h4>
                  <p className="stat-value">{stats.totalOrders}</p>
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-icon">📊</div>
                <div className="stat-content">
                  <h4>Average Order</h4>
                  <p className="stat-value">{formatCurrency(stats.averageOrderValue)}</p>
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-icon">📅</div>
                <div className="stat-content">
                  <h4>Last Order</h4>
                  <p className="stat-value">
                    {stats.lastOrderDate ? formatDate(stats.lastOrderDate) : 'No orders yet'}
                  </p>
                </div>
              </div>
            </div>

            {/* Sales History */}
            <div className="sales-history">
              <div className="sales-history-header">
                <h3>Sales History</h3>
                <span className="sales-count">
                  ({filteredSales.length} of {sales.length} orders)
                </span>
              </div>

              {/* Search Filters */}
              <div className="sales-filters">
                <div className="filter-row">
                  <div className="filter-group">
                    <label htmlFor="saleId">Search by Order ID:</label>
                    <div className="search-input-wrapper">
                      <span className="search-icon">🔍</span>
                      <input
                        type="text"
                        id="saleId"
                        placeholder="Enter order ID..."
                        value={searchFilters.saleId}
                        onChange={(e) => handleFilterChange('saleId', e.target.value)}
                        className="filter-input search-input"
                      />
                    </div>
                  </div>

                  <div className="filter-group">
                    <label htmlFor="dateFrom">From Date:</label>
                    <input
                      type="date"
                      id="dateFrom"
                      value={searchFilters.dateFrom}
                      onChange={(e) => handleFilterChange('dateFrom', e.target.value)}
                      className="filter-input"
                    />
                  </div>

                  <div className="filter-group">
                    <label htmlFor="dateTo">To Date:</label>
                    <input
                      type="date"
                      id="dateTo"
                      value={searchFilters.dateTo}
                      onChange={(e) => handleFilterChange('dateTo', e.target.value)}
                      className="filter-input"
                    />
                  </div>

                  <div className="filter-actions">
                    <button
                      onClick={clearFilters}
                      className={`clear-filters-btn ${getActiveFiltersCount() > 0 ? 'has-filters' : ''}`}
                      title="Clear all filters"
                      disabled={getActiveFiltersCount() === 0}
                    >
                      <span className="clear-icon">✕</span>
                      Clear {getActiveFiltersCount() > 0 && `(${getActiveFiltersCount()})`}
                    </button>
                  </div>
                </div>
              </div>

              {loading ? (
                <div className="sales-loading">
                  <div className="loading-spinner"></div>
                  <p>Loading sales history...</p>
                </div>
              ) : error ? (
                <div className="sales-error">
                  <span className="error-icon">⚠</span>
                  {error}
                  <button onClick={fetchCustomerSales} className="retry-btn">Retry</button>
                </div>
              ) : sales.length === 0 ? (
                <div className="no-sales">
                  <div className="no-sales-icon">📦</div>
                  <h4>No sales history</h4>
                  <p>This customer hasn't made any purchases yet.</p>
                </div>
              ) : filteredSales.length === 0 ? (
                <div className="no-sales">
                  <div className="no-sales-icon">🔍</div>
                  <h4>No matching orders found</h4>
                  <p>Try adjusting your search filters to find orders.</p>
                </div>
              ) : (
                <div className="sales-list">
                  {filteredSales.map(sale => (
                    <div key={sale.id} className="sale-item">
                      <div className="sale-header">
                        <div className="sale-id">Order #{sale.id}</div>
                        <div className="sale-date">{formatDate(sale.date)}</div>
                      </div>
                      <div className="sale-details">
                        <div className="sale-amount">{formatCurrency(sale.total)}</div>
                        <div className="sale-status">
                          <span className={`status-badge ${sale.status.toLowerCase()}`}>
                            {sale.status}
                          </span>
                        </div>
                        <div className="sale-payment">{sale.payment_method}</div>
                      </div>
                      {sale.notes && (
                        <div className="sale-notes">
                          <strong>Notes:</strong> {sale.notes}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        );
      case 'behavior':
        return <CustomerBehaviorAnalytics customer={customer} />;
      default:
        return null;
    }
  };

  return (
    <div className="customer-details">
      <div className="customer-details-header">
        <div className="customer-avatar-large">
          {customer.name.charAt(0).toUpperCase()}
        </div>
        <div className="customer-info-header">
          <h2>{customer.name}</h2>
          <p className="customer-email">{customer.email}</p>
          <p className="customer-joined">
            Customer since {formatDate(customer.created_at)}
          </p>
        </div>
        <button className="edit-customer-btn" onClick={onEdit}>
          <span className="btn-icon">✏️</span>
          Edit Customer
        </button>
      </div>

      <div className="customer-contact-info">
        <div className="contact-item">
          <span className="contact-label">Email:</span>
          <span className="contact-value">{customer.email}</span>
        </div>
        {customer.phone && (
          <div className="contact-item">
            <span className="contact-label">Phone:</span>
            <span className="contact-value">{formatEthiopianPhone(customer.phone)}</span>
          </div>
        )}
        {customer.address && (
          <div className="contact-item">
            <span className="contact-label">Address:</span>
            <span className="contact-value">{customer.address}</span>
          </div>
        )}
      </div>

      {/* Tab Navigation */}
      <div className="customer-tabs">
        <div className="tab-nav">
          <button
            className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
            onClick={() => setActiveTab('overview')}
          >
            <span className="tab-icon">📊</span>
            Overview
          </button>
          <button
            className={`tab-btn ${activeTab === 'behavior' ? 'active' : ''}`}
            onClick={() => setActiveTab('behavior')}
          >
            <span className="tab-icon">📈</span>
            Behavior Analytics
          </button>
        </div>

        {/* Tab Content */}
        <div className="tab-content-wrapper">
          {renderTabContent()}
        </div>
      </div>
    </div>
  );
};

export default CustomerDetails;
