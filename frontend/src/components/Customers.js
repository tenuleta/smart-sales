import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { formatNumber, formatCurrency, formatDate } from '../utils/formatters';
import CustomerDetails from './CustomerDetails';
import ConfirmationModal from './ConfirmationModal';
import { Edit, Eye, Trash2 } from 'lucide-react';
import './Customers.css';
import {
  autoFormatEthiopianPhone,
  validateEthiopianPhone,
  getCleanEthiopianPhone,
  formatEthiopianPhone,
  getEthiopianPhoneExample
} from '../utils/phoneUtils';

const Customers = () => {
  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingCustomer, setEditingCustomer] = useState(null);
  const [selectedCustomer, setSelectedCustomer] = useState(null);
  const [showCustomerDetails, setShowCustomerDetails] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    phone: '',
    address: ''
  });
  const [formLoading, setFormLoading] = useState(false);
  const [formError, setFormError] = useState('');
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [customerToDelete, setCustomerToDelete] = useState(null);
  const [showAllCustomers, setShowAllCustomers] = useState(false);
  const { api } = useAuth();

  const fetchCustomers = useCallback(async () => {
    try {
      setLoading(true);
      const response = await api.get('/api/customers/');

      // Fetch sales analytics for each customer to calculate total spent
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

      // Sort by total spent (descending) for ranking
      customersWithStats.sort((a, b) => b.totalSpent - a.totalSpent);
      setCustomers(customersWithStats);
      setError(null);
    } catch (err) {
      setError('Failed to fetch customers');
      console.error('Error fetching customers:', err);
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchCustomers();
  }, [fetchCustomers]);



  const resetForm = () => {
    setFormData({
      name: '',
      email: '',
      phone: '',
      address: ''
    });
    setFormError('');
    setEditingCustomer(null);
  };

  const openAddModal = () => {
    resetForm();
    setShowModal(true);
  };

  const openEditModal = (customer) => {
    setFormData({
      name: customer.name,
      email: customer.email,
      phone: customer.phone ? formatEthiopianPhone(customer.phone) : '',
      address: customer.address || ''
    });
    setEditingCustomer(customer);
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
    resetForm();
  };

  const handleCustomerClick = (customer) => {
    setSelectedCustomer(customer);
    setShowCustomerDetails(true);
  };

  const handleBackToList = () => {
    setShowCustomerDetails(false);
    setSelectedCustomer(null);
  };

  const handleEditFromDetails = () => {
    setShowCustomerDetails(false);
    openEditModal(selectedCustomer);
  };

  const handleFormChange = (e) => {
    const { name, value } = e.target;

    if (name === 'phone') {
      // Auto-format Ethiopian phone number as user types
      const formattedPhone = autoFormatEthiopianPhone(value, formData.phone);
      setFormData({
        ...formData,
        [name]: formattedPhone,
      });
    } else {
      setFormData({
        ...formData,
        [name]: value,
      });
    }

    if (formError) setFormError('');
  };

  const handleFormSubmit = async (e) => {
    e.preventDefault();
    setFormLoading(true);
    setFormError('');

    // Basic validation
    if (!formData.name.trim()) {
      setFormError('Customer name is required');
      setFormLoading(false);
      return;
    }

    if (!formData.email.trim()) {
      setFormError('Email address is required');
      setFormLoading(false);
      return;
    }

    // Email validation
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(formData.email)) {
      setFormError('Please enter a valid email address');
      setFormLoading(false);
      return;
    }

    // Phone validation (if provided)
    if (formData.phone && formData.phone.trim()) {
      const phoneValidation = validateEthiopianPhone(formData.phone);
      if (!phoneValidation.isValid) {
        setFormError(phoneValidation.message);
        setFormLoading(false);
        return;
      }
    }

    // Clean phone number for submission
    const submissionData = {
      ...formData,
      phone: formData.phone ? getCleanEthiopianPhone(formData.phone) : ''
    };

    try {
      if (editingCustomer) {
        // Update existing customer
        const response = await api.put(`/api/customers/${editingCustomer.id}/`, submissionData);
        setCustomers(customers.map(c => c.id === editingCustomer.id ? response.data : c));
        // Update selected customer if it's the same one being edited
        if (selectedCustomer && selectedCustomer.id === editingCustomer.id) {
          setSelectedCustomer(response.data);
        }
      } else {
        // Add new customer
        const response = await api.post('/api/customers/', submissionData);
        setCustomers([response.data, ...customers]);
      }
      closeModal();
    } catch (err) {
      const errorMessage = err.response?.data?.error || 'Failed to save customer';
      setFormError(errorMessage);
    } finally {
      setFormLoading(false);
    }
  };

  const handleDeleteCustomer = (customer) => {
    setCustomerToDelete(customer);
    setShowDeleteConfirm(true);
  };

  const confirmDeleteCustomer = async () => {
    if (!customerToDelete) return;

    try {
      await api.delete(`/api/customers/${customerToDelete.id}/`);
      setCustomers(customers.filter(c => c.id !== customerToDelete.id));
      setCustomerToDelete(null);
    } catch (err) {
      setError('Failed to delete customer');
      console.error('Error deleting customer:', err);
    }
  };

  const cancelDeleteCustomer = () => {
    setShowDeleteConfirm(false);
    setCustomerToDelete(null);
  };

  const filteredCustomers = customers.filter(customer =>
    customer.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    customer.email.toLowerCase().includes(searchTerm.toLowerCase()) ||
    (customer.phone && customer.phone.includes(searchTerm)) ||
    customer.id.toString().includes(searchTerm.toLowerCase()) ||
    `CUS-${customer.id}`.toLowerCase().includes(searchTerm.toLowerCase())
  );

  // Customers are already sorted by totalSpent (descending) from fetchCustomers
  // Show top 10 customers by default, or all if showAllCustomers is true
  const displayedCustomers = showAllCustomers ? filteredCustomers : filteredCustomers.slice(0, 10);
  const hasMoreCustomers = filteredCustomers.length > 10;

  if (loading) {
    return (
      <div className="customers-loading">
        <div className="loading-spinner"></div>
        <p>Loading customers...</p>
      </div>
    );
  }

  // Show customer details if a customer is selected
  if (showCustomerDetails && selectedCustomer) {
    return (
      <div className="customers-container">
        <div className="customer-details-header">
          <button className="back-btn" onClick={handleBackToList}>
            <span className="back-icon">←</span>
            Back to Customers
          </button>
        </div>
        <CustomerDetails
          customer={selectedCustomer}
          onEdit={handleEditFromDetails}
        />
      </div>
    );
  }

  return (
    <div className="customers-container">
      <div className="customers-header">
        <div className="header-left">
          <h2>Customer Management</h2>
          <p>Here are your registered Customers</p>
        </div>
      </div>

      {error && (
        <div className="error-message">
          <span className="error-icon">⚠</span>
          {error}
          <button onClick={fetchCustomers} className="retry-btn">Retry</button>
        </div>
      )}

      <div className="customers-content">
        <div className="search-filter-section">
          <div className="search-box">
            <span className="search-icon">🔍</span>
            <input
              type="text"
              placeholder="Search customers by ID, name, email, or phone..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
          <button
            className="add-customer-btn compact"
            onClick={openAddModal}
          >
            <span className="btn-icon">+</span>
            Add Customer
          </button>
          <div className="results-count">
            Showing top {displayedCustomers.length} of {filteredCustomers.length} customer{filteredCustomers.length !== 1 ? 's' : ''} (ranked by total spent)
          </div>
        </div>

        {displayedCustomers.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">👥</div>
              <h3>No customers found</h3>
              <p>
                {searchTerm
                  ? 'Try adjusting your search terms or add a new customer'
                  : 'Add your first customer to get started'
                }
              </p>
              <button className="add-first-btn" onClick={openAddModal}>
                Add Customer
              </button>
            </div>
          ) : (
            <>
              <div className="customers-table-container">
                <table className="customers-table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Customer</th>
                      <th>Email</th>
                      <th>Phone</th>
                      <th>Total Spent</th>
                      <th>Orders</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {displayedCustomers.map((customer, index) => (
                      <tr key={customer.id} className="customer-row">
                        <td>
                          <span className="customer-id">CUS-{customer.id}</span>
                        </td>
                        <td>
                          <div
                            className="customer-name clickable"
                            onClick={() => handleCustomerClick(customer)}
                            title="Click to view customer details"
                          >
                            <div className="customer-avatar">
                              {customer.name.charAt(0).toUpperCase()}
                            </div>
                            <span>{customer.name}</span>
                          </div>
                        </td>
                        <td className="email-cell" title={customer.email}>{customer.email}</td>
                        <td>{customer.phone ? formatEthiopianPhone(customer.phone) : '-'}</td>
                        <td className="total-spent">
                          {formatCurrency(customer.totalSpent || 0)}
                        </td>
                        <td className="total-orders">
                          {formatNumber(customer.totalOrders || 0)}
                        </td>
                        <td>
                          <div className="action-buttons">
                            <button
                              className="view-btn"
                              onClick={() => handleCustomerClick(customer)}
                              title="View customer details"
                            >
                              <Eye size={14} />
                            </button>
                            <button
                              className="edit-btn"
                              onClick={() => openEditModal(customer)}
                              title="Edit customer"
                            >
                              <Edit size={14} />
                            </button>
                            <button
                              className="delete-btn"
                              onClick={() => handleDeleteCustomer(customer)}
                              title="Delete customer"
                            >
                              <Trash2 size={14} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {hasMoreCustomers && (
                  <div className="more-button-container">
                    <button
                      className="more-btn"
                      onClick={() => setShowAllCustomers(!showAllCustomers)}
                    >
                      {showAllCustomers ? 'Show Less' : 'More'}
                    </button>
                  </div>
                )}
              </div>
            </>
          )}
      </div>

      {/* Customer Modal */}
      {showModal && (
        <div className="modal-overlay">
          <div className="modal">
            <div className="modal-header">
              <h3>{editingCustomer ? 'Edit Customer' : 'Add New Customer'}</h3>
              <button className="close-btn" onClick={closeModal}>×</button>
            </div>

            <form onSubmit={handleFormSubmit} className="modal-form">
              {formError && (
                <div className="form-error">
                  <span className="error-icon">⚠</span>
                  {formError}
                </div>
              )}

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="name">Name *</label>
                  <input
                    type="text"
                    id="name"
                    name="name"
                    value={formData.name}
                    onChange={handleFormChange}
                    required
                    disabled={formLoading}
                    placeholder="Customer name"
                  />
                </div>
                <div className="form-group">
                  <label htmlFor="email">Email *</label>
                  <input
                    type="email"
                    id="email"
                    name="email"
                    value={formData.email}
                    onChange={handleFormChange}
                    required
                    disabled={formLoading}
                    placeholder="customer@email.com"
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="phone">Phone</label>
                  <input
                    type="tel"
                    id="phone"
                    name="phone"
                    value={formData.phone}
                    onChange={handleFormChange}
                    disabled={formLoading}
                    placeholder={getEthiopianPhoneExample()}
                  />
                </div>
                <div className="form-group">
                  <label htmlFor="address">Address</label>
                  <input
                    type="text"
                    id="address"
                    name="address"
                    value={formData.address}
                    onChange={handleFormChange}
                    disabled={formLoading}
                    placeholder="Customer address"
                  />
                </div>
              </div>

              <div className="modal-actions">
                <button
                  type="button"
                  onClick={closeModal}
                  className="cancel-btn"
                  disabled={formLoading}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="save-btn"
                  disabled={formLoading}
                >
                  {formLoading ? (
                    <>
                      <span className="loading-spinner"></span>
                      {editingCustomer ? 'Updating...' : 'Adding...'}
                    </>
                  ) : (
                    editingCustomer ? 'Update Customer' : 'Add Customer'
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      <ConfirmationModal
        isOpen={showDeleteConfirm}
        onClose={cancelDeleteCustomer}
        onConfirm={confirmDeleteCustomer}
        title="Are you sure?"
        message={`Do you want to delete "${customerToDelete?.name}"? This action cannot be undone.`}
        confirmText="Yes"
        cancelText="Cancel"
        type="danger"
      />
    </div>
  );
};

export default Customers;
