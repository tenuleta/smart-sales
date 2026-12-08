import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { Plus, Minus, ShoppingCart } from 'lucide-react';
import './SaleForm.css';

const SaleForm = ({ onSubmit, onCancel, title = "Create Sale" }) => {
  const [customers, setCustomers] = useState([]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { api, user } = useAuth();

  const [saleData, setSaleData] = useState({
    customer: '',
    payment_method: 'Cash',
    notes: '',
    items: []
  });

  const fetchCustomers = async () => {
    try {
      const response = await api.get('/api/customers/');
      setCustomers(response.data);
    } catch (err) {
      console.error('Error fetching customers:', err);
    }
  };

  const fetchProducts = async () => {
    try {
      const response = await api.get('/api/products/');
      setProducts(response.data);
    } catch (err) {
      console.error('Error fetching products:', err);
    }
  };

  useEffect(() => {
    fetchCustomers();
    fetchProducts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const addItem = () => {
    setSaleData(prev => ({
      ...prev,
      items: [...prev.items, { product: '', quantity: 1, price: 0 }]
    }));
  };

  const removeItem = (index) => {
    setSaleData(prev => ({
      ...prev,
      items: prev.items.filter((_, i) => i !== index)
    }));
  };

  const updateItem = (index, field, value) => {
    setSaleData(prev => ({
      ...prev,
      items: prev.items.map((item, i) => 
        i === index ? { ...item, [field]: value } : item
      )
    }));
  };

  const getProductPrice = (productId) => {
    const product = products.find(p => p.id === parseInt(productId));
    return product ? parseFloat(product.price) : 0;
  };

  const getProductStock = (productId) => {
    const product = products.find(p => p.id === parseInt(productId));
    return product ? product.inventory_stock || 0 : 0;
  };

  const calculateSubtotal = () => {
    return saleData.items.reduce((total, item) => {
      return total + (parseFloat(item.price) * parseInt(item.quantity || 0));
    }, 0);
  };

  const calculateVAT = () => {
    const subtotal = calculateSubtotal();
    return subtotal * 0.15; // 15% VAT
  };

  const calculateTotal = () => {
    const subtotal = calculateSubtotal();
    const vat = calculateVAT();
    return subtotal + vat;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    // Validation
    if (!saleData.customer) {
      setError('Please select a customer');
      setLoading(false);
      return;
    }

    if (saleData.items.length === 0) {
      setError('Please add at least one item');
      setLoading(false);
      return;
    }

    // Check stock availability
    for (const item of saleData.items) {
      const availableStock = getProductStock(item.product);
      if (parseInt(item.quantity) > availableStock) {
        const product = products.find(p => p.id === parseInt(item.product));
        setError(`Insufficient stock for ${product?.name}. Available: ${availableStock}, Requested: ${item.quantity}`);
        setLoading(false);
        return;
      }
    }

    const submitData = {
      customer: parseInt(saleData.customer),
      employee: user?.id,
      total: parseFloat(calculateTotal().toFixed(2)),
      payment_method: saleData.payment_method,
      notes: saleData.notes,
      items: saleData.items.map(item => ({
        product: parseInt(item.product),
        quantity: parseInt(item.quantity),
        price: parseFloat(item.price)
      }))
    };

    const result = await onSubmit(submitData);
    
    if (result.success) {
      // Form will be closed by parent component
    } else {
      setError(result.error);
    }

    setLoading(false);
  };

  return (
    <div className="sale-form-modal">
      <div className="sale-form-container">
        {/* Receipt Header */}
        <div className="sale-form-header">
          <div className="company-info">
            <h2>TDC Smart-Sales</h2>
            <p>New Sale Transaction</p>
          </div>
          <button className="close-btn" onClick={onCancel}>×</button>
        </div>

        <form onSubmit={handleSubmit} className="sale-form">
          {error && (
            <div className="form-error">
              <span className="error-icon">⚠</span>
              {error}
            </div>
          )}

          {/* Customer & Payment Section */}
          <div className="form-section">
            <div className="section-header">
              <h3>Transaction Details</h3>
            </div>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="customer">Customer *</label>
                <select
                  id="customer"
                  value={saleData.customer}
                  onChange={(e) => setSaleData(prev => ({ ...prev, customer: e.target.value }))}
                  required
                  disabled={loading}
                >
                  <option value="">Select Customer</option>
                  {customers.map(customer => (
                    <option key={customer.id} value={customer.id}>
                      {customer.name} - {customer.email}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="payment_method">Payment Method</label>
                <select
                  id="payment_method"
                  value={saleData.payment_method}
                  onChange={(e) => setSaleData(prev => ({ ...prev, payment_method: e.target.value }))}
                  disabled={loading}
                >
                  <option value="Cash">Cash</option>
                  <option value="Card">Card</option>
                  <option value="Bank Transfer">Bank Transfer</option>
                  <option value="Check">Check</option>
                </select>
              </div>
            </div>
          </div>

          {/* Items Section */}
          <div className="form-section">
            <div className="section-header">
              <h3>Items to Purchase</h3>
              <button
                type="button"
                onClick={addItem}
                className="add-item-btn"
                disabled={loading}
              >
                <Plus size={16} />
                Add Item
              </button>
            </div>

            <div className="items-container">
              {saleData.items.map((item, index) => (
                <div key={index} className="receipt-item-form">
                  <div className="item-form-header">
                    <span className="item-number">Item #{index + 1}</span>
                    <button
                      type="button"
                      onClick={() => removeItem(index)}
                      className="remove-item-btn"
                      disabled={loading}
                    >
                      <Minus size={16} />
                    </button>
                  </div>

                  <div className="item-form-content">
                    <div className="form-group">
                      <label>Product *</label>
                      <select
                        value={item.product}
                        onChange={(e) => {
                          updateItem(index, 'product', e.target.value);
                          updateItem(index, 'price', getProductPrice(e.target.value));
                        }}
                        required
                        disabled={loading}
                      >
                        <option value="">Select Product</option>
                        {products.map(product => (
                          <option key={product.id} value={product.id}>
                            {product.name} - Stock: {product.inventory_stock || 0}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="item-details-row">
                      <div className="form-group">
                        <label>Quantity *</label>
                        <input
                          type="number"
                          value={item.quantity}
                          onChange={(e) => updateItem(index, 'quantity', e.target.value)}
                          min="1"
                          max={getProductStock(item.product)}
                          required
                          disabled={loading}
                        />
                      </div>

                      <div className="form-group">
                        <label>Unit Price *</label>
                        <input
                          type="number"
                          step="0.01"
                          value={item.price}
                          onChange={(e) => updateItem(index, 'price', e.target.value)}
                          min="0"
                          required
                          disabled={loading}
                        />
                      </div>

                      <div className="form-group">
                        <label>Subtotal</label>
                        <div className="subtotal-display">
                          ETB {(parseFloat(item.price) * parseInt(item.quantity || 0)).toFixed(2)}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              ))}

              {saleData.items.length === 0 && (
                <div className="no-items">
                  <ShoppingCart size={24} />
                  <p>No items added yet. Click "Add Item" to start.</p>
                </div>
              )}
            </div>
          </div>

          {/* Notes Section */}
          <div className="form-section">
            <div className="section-header">
              <h3>Additional Notes</h3>
            </div>
            <div className="form-group">
              <label htmlFor="notes">Notes (Optional)</label>
              <textarea
                id="notes"
                value={saleData.notes}
                onChange={(e) => setSaleData(prev => ({ ...prev, notes: e.target.value }))}
                placeholder="Additional notes about this sale..."
                disabled={loading}
              />
            </div>
          </div>

          {/* Receipt Total with VAT Breakdown */}
          <div className="receipt-total-section">
            <div className="vat-breakdown">
              <div className="breakdown-line">
                <span className="breakdown-label">Subtotal:</span>
                <span className="breakdown-value">ETB {calculateSubtotal().toFixed(2)}</span>
              </div>
              <div className="breakdown-line">
                <span className="breakdown-label">VAT (15%):</span>
                <span className="breakdown-value">ETB {calculateVAT().toFixed(2)}</span>
              </div>
              <div className="total-line">
                <span className="total-label">Total Amount:</span>
                <span className="total-value">ETB {calculateTotal().toFixed(2)}</span>
              </div>
            </div>
          </div>

          <div className="form-actions">
            <button
              type="button"
              className="cancel-btn"
              onClick={onCancel}
              disabled={loading}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="submit-btn"
              disabled={loading || saleData.items.length === 0}
            >
              {loading ? (
                <>
                  <span className="loading-spinner"></span>
                  Creating Sale...
                </>
              ) : (
                'Create Sale'
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default SaleForm;
