import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { Users, X, MoreHorizontal } from 'lucide-react';
import './CustomersModal.css';

const CustomersModal = ({ isOpen, onClose }) => {
  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showAll, setShowAll] = useState(false);
  const { api } = useAuth();

  const fetchCustomers = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await api.get('/api/customers/');
      
      // Sort customers by total spent (calculated from sales)
      const customersWithStats = await Promise.all(
        response.data.map(async (customer) => {
          try {
            const salesResponse = await api.get(`/api/customers/${customer.id}/analytics/`);
            return {
              ...customer,
              totalSpent: salesResponse.data.total_spent || 0,
              totalOrders: salesResponse.data.total_orders || 0,
              lastOrderDate: salesResponse.data.last_order_date
            };
          } catch (err) {
            return {
              ...customer,
              totalSpent: 0,
              totalOrders: 0,
              lastOrderDate: null
            };
          }
        })
      );

      // Sort by total spent (descending)
      customersWithStats.sort((a, b) => b.totalSpent - a.totalSpent);
      setCustomers(customersWithStats);
    } catch (err) {
      console.error('Error fetching customers:', err);
      if (err.response?.status === 403) {
        setError('You don\'t have permission to view this data.');
      } else {
        setError('Failed to fetch customers.');
      }
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    if (isOpen) {
      fetchCustomers();
      setShowAll(false);
    }
  }, [isOpen, fetchCustomers]);

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat('en-US', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(amount);
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'Never';
    return new Date(dateString).toLocaleDateString();
  };

  const displayedCustomers = showAll ? customers : customers.slice(0, 10);

  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="customers-modal">
        <div className="modal-header">
          <div className="header-content">
            <Users className="header-icon" size={24} />
            <div>
              <h3>Customer Overview</h3>
              <p>Top customers by total spending</p>
            </div>
          </div>
          <button className="close-btn" onClick={onClose}>
            <X size={20} />
          </button>
        </div>

        <div className="modal-body">
          {loading && (
            <div className="loading-state">
              <div className="loading-spinner"></div>
              <p>Loading customers...</p>
            </div>
          )}

          {error && (
            <div className="error-state">
              <Users size={48} />
              <h4>Error</h4>
              <p>{error}</p>
              <button onClick={fetchCustomers} className="retry-btn">
                Try Again
              </button>
            </div>
          )}

          {!loading && !error && (
            <>
              <div className="customers-summary">
                <div className="summary-stat">
                  <span className="stat-label">Total Customers</span>
                  <span className="stat-value">{customers.length}</span>
                </div>
                <div className="summary-stat">
                  <span className="stat-label">Showing</span>
                  <span className="stat-value">{displayedCustomers.length}</span>
                </div>
              </div>

              <div className="customers-table-container">
                <table className="customers-table">
                  <thead>
                    <tr>
                      <th>Customer</th>
                      <th>Email</th>
                      <th>Total Spent</th>
                      <th>Orders</th>
                      <th>Last Order</th>
                    </tr>
                  </thead>
                  <tbody>
                    {displayedCustomers.map((customer, index) => (
                      <tr key={customer.id} className="customer-row">
                        <td className="customer-name-cell">
                          <div className="customer-avatar">
                            {customer.name.charAt(0).toUpperCase()}
                          </div>
                          <span className="customer-name">{customer.name}</span>
                        </td>
                        <td className="customer-email" title={customer.email}>
                          {customer.email}
                        </td>
                        <td className="total-spent">
                          ETB {formatCurrency(customer.totalSpent)}
                        </td>
                        <td className="total-orders">{customer.totalOrders}</td>
                        <td className="last-order">{formatDate(customer.lastOrderDate)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {!showAll && customers.length > 10 && (
                <div className="modal-footer">
                  <button 
                    className="more-btn"
                    onClick={() => setShowAll(true)}
                  >
                    <MoreHorizontal size={16} />
                    Show All Customers ({customers.length})
                  </button>
                </div>
              )}

              {showAll && (
                <div className="modal-footer">
                  <button 
                    className="less-btn"
                    onClick={() => setShowAll(false)}
                  >
                    Show Top 10 Only
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default CustomersModal;
