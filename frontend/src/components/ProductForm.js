import React, { useState, useEffect } from 'react';
import CategoryDropdown from './CategoryDropdown';
import { useToast } from './Toast';
import './ProductForm.css';

const ProductForm = ({ product, onSubmit, onCancel, title, isModal = false, validationErrors = {} }) => {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    price: '',
    cost: '',
    category: '',
    unit: '',
    inventory_stock: '',
    reorder_level: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const { showSuccess, showError } = useToast();

  // Common units
  const commonUnits = [
    'CTN', 'PCS'
  ];

  useEffect(() => {
    if (product) {
      setFormData({
        name: product.name || '',
        description: product.description || '',
        price: product.price || '',
        cost: product.cost || '',
        category: product.category || '',
        unit: product.unit || '',
        inventory_stock: product.inventory_stock || '',
        reorder_level: product.inventory_reorder_level || '',
      });
    }
  }, [product]);

  // Update field errors when validation errors change
  useEffect(() => {
    setFieldErrors(validationErrors || {});
  }, [validationErrors]);

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
    if (error) setError('');
  };

  const handleCategoryChange = (categoryId) => {
    setFormData({
      ...formData,
      category: categoryId,
    });
    if (error) setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setFieldErrors({});

    // Validation
    if (!formData.name.trim()) {
      setError('Product name is required');
      setLoading(false);
      return;
    }

    if (!formData.price || parseFloat(formData.price) <= 0) {
      setError('Valid price is required');
      setLoading(false);
      return;
    }

    if (!formData.cost || parseFloat(formData.cost) <= 0) {
      setError('Valid cost is required');
      setLoading(false);
      return;
    }

    if (parseFloat(formData.cost) >= parseFloat(formData.price)) {
      setError('Cost should be less than price');
      setLoading(false);
      return;
    }

    if (!formData.category.trim()) {
      setError('Category is required');
      setLoading(false);
      return;
    }

    if (!formData.unit.trim()) {
      setError('Unit is required');
      setLoading(false);
      return;
    }

    // Prepare data for submission
    const submitData = {
      name: formData.name.trim(),
      description: formData.description.trim(),
      price: parseFloat(formData.price),
      cost: parseFloat(formData.cost),
      category: formData.category.trim(),
      unit: formData.unit.trim(),
    };

    // Add inventory data if provided
    if (formData.inventory_stock) {
      submitData.inventory_stock = parseInt(formData.inventory_stock);
    }
    if (formData.reorder_level) {
      submitData.reorder_level = parseInt(formData.reorder_level);
    }

    const result = await onSubmit(submitData);

    if (result.success) {
      // Show success toast
      showSuccess(
        product ? 'Product updated successfully!' : 'Product added successfully!',
        3000
      );
      // Form will be closed by parent component
    } else {
      // Handle field-specific errors
      if (result.fieldErrors) {
        setFieldErrors(result.fieldErrors);
        // Show field-specific error toast for name field
        if (result.fieldErrors.name) {
          showError(result.fieldErrors.name[0], 5000);
        }
      } else {
        setError(result.error);
        showError(result.error, 5000);
      }
    }

    setLoading(false);
  };



  // Modal version
  if (isModal) {
    return (
      <form onSubmit={handleSubmit} className="modal-form">
        {error && (
          <div className="form-error">
            <span className="error-icon">⚠</span>
            {error}
          </div>
        )}

        <div className="form-row two-col">
          <div className="form-group">
            <label htmlFor="name">
              Product Name <span className="required">*</span>
            </label>
            <input
              type="text"
              id="name"
              name="name"
              value={formData.name}
              onChange={handleChange}
              placeholder="Enter product name"
              required
              disabled={loading}
              className={fieldErrors.name ? 'error' : ''}
            />
            {fieldErrors.name && (
              <div className="field-error">
                {Array.isArray(fieldErrors.name) ? fieldErrors.name[0] : fieldErrors.name}
              </div>
            )}
          </div>

          <div className="form-group">
            <label htmlFor="category">
              Category <span className="required">*</span>
            </label>
            <CategoryDropdown
              value={formData.category}
              onChange={handleCategoryChange}
              required={true}
              disabled={loading}
              placeholder="Select Category"
            />
          </div>
        </div>

        <div className="form-group">
          <label htmlFor="description">Description</label>
          <textarea
            id="description"
            name="description"
            value={formData.description}
            onChange={handleChange}
            placeholder="Enter product description"
            rows="3"
            disabled={loading}
          />
        </div>

        <div className="form-row two-col">
          <div className="form-group">
            <label htmlFor="price">
              Selling Price <span className="required">*</span>
            </label>
            <div className="input-with-prefix">
              <span className="prefix">ETB</span>
              <input
                type="number"
                id="price"
                name="price"
                value={formData.price}
                onChange={handleChange}
                placeholder="0.00"
                step="0.01"
                min="0"
                required
                disabled={loading}
              />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="cost">
              Cost Price <span className="required">*</span>
            </label>
            <div className="input-with-prefix">
              <span className="prefix">ETB</span>
              <input
                type="number"
                id="cost"
                name="cost"
                value={formData.cost}
                onChange={handleChange}
                placeholder="0.00"
                step="0.01"
                min="0"
                required
                disabled={loading}
              />
            </div>
          </div>
        </div>

        <div className="form-row three-col">
          <div className="form-group">
            <label htmlFor="unit">
              Unit of Measure <span className="required">*</span>
            </label>
            <select
              id="unit"
              name="unit"
              value={formData.unit}
              onChange={handleChange}
              required
              disabled={loading}
            >
              <option value="">Select unit of measure</option>
              {commonUnits.map(unit => (
                <option key={unit} value={unit}>{unit}</option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="inventory_stock">Initial Stock</label>
            <input
              type="number"
              id="inventory_stock"
              name="inventory_stock"
              value={formData.inventory_stock}
              onChange={handleChange}
              placeholder="0"
              min="0"
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="reorder_level">Reorder Level</label>
            <input
              type="number"
              id="reorder_level"
              name="reorder_level"
              value={formData.reorder_level}
              onChange={handleChange}
              placeholder="10"
              min="0"
              disabled={loading}
            />
          </div>
        </div>

        <div className="modal-actions">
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
            className="save-btn"
            disabled={loading}
          >
            {loading ? (
              <>
                <span className="loading-spinner"></span>
                {product ? 'Updating...' : 'Adding...'}
              </>
            ) : (
              product ? 'Update Product' : 'Add Product'
            )}
          </button>
        </div>
      </form>
    );
  }

  // Full page version (fallback)
  return (
    <div className="product-form-container">
      <div className="product-form-header">
        <h3>{title}</h3>
        <button className="close-btn" onClick={onCancel}>×</button>
      </div>

      <form onSubmit={handleSubmit} className="product-form">
        {error && (
          <div className="form-error">
            <span className="error-icon">⚠</span>
            {error}
          </div>
        )}

        <div className="form-row two-col">
          <div className="form-group">
            <label htmlFor="name">
              Product Name <span className="required">*</span>
            </label>
            <input
              type="text"
              id="name"
              name="name"
              value={formData.name}
              onChange={handleChange}
              placeholder="Enter product name"
              required
              disabled={loading}
              className={fieldErrors.name ? 'error' : ''}
            />
            {fieldErrors.name && (
              <div className="field-error">
                {Array.isArray(fieldErrors.name) ? fieldErrors.name[0] : fieldErrors.name}
              </div>
            )}
          </div>

          <div className="form-group">
            <label htmlFor="category">
              Category <span className="required">*</span>
            </label>
            <CategoryDropdown
              value={formData.category}
              onChange={handleCategoryChange}
              required={true}
              disabled={loading}
              placeholder="Select Category"
            />
          </div>
        </div>

        <div className="form-group">
          <label htmlFor="description">Description</label>
          <textarea
            id="description"
            name="description"
            value={formData.description}
            onChange={handleChange}
            placeholder="Enter product description"
            rows="3"
            disabled={loading}
          />
        </div>

        <div className="form-row two-col">
          <div className="form-group">
            <label htmlFor="price">
              Selling Price <span className="required">*</span>
            </label>
            <div className="input-with-prefix">
              <span className="prefix">ETB</span>
              <input
                type="number"
                id="price"
                name="price"
                value={formData.price}
                onChange={handleChange}
                placeholder="0.00"
                step="0.01"
                min="0"
                required
                disabled={loading}
              />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="cost">
              Cost Price <span className="required">*</span>
            </label>
            <div className="input-with-prefix">
              <span className="prefix">ETB</span>
              <input
                type="number"
                id="cost"
                name="cost"
                value={formData.cost}
                onChange={handleChange}
                placeholder="0.00"
                step="0.01"
                min="0"
                required
                disabled={loading}
              />
            </div>
          </div>
        </div>

        <div className="form-row three-col">
          <div className="form-group">
            <label htmlFor="unit">
              Unit of Measure <span className="required">*</span>
            </label>
            <select
              id="unit"
              name="unit"
              value={formData.unit}
              onChange={handleChange}
              required
              disabled={loading}
            >
              <option value="">Select unit of measure</option>
              {commonUnits.map(unit => (
                <option key={unit} value={unit}>{unit}</option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="inventory_stock">Initial Stock</label>
            <input
              type="number"
              id="inventory_stock"
              name="inventory_stock"
              value={formData.inventory_stock}
              onChange={handleChange}
              placeholder="0"
              min="0"
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="reorder_level">Reorder Level</label>
            <input
              type="number"
              id="reorder_level"
              name="reorder_level"
              value={formData.reorder_level}
              onChange={handleChange}
              placeholder="10"
              min="0"
              disabled={loading}
            />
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
            disabled={loading}
          >
            {loading ? (
              <>
                <span className="loading-spinner"></span>
                {product ? 'Updating...' : 'Adding...'}
              </>
            ) : (
              product ? 'Update Product' : 'Add Product'
            )}
          </button>
        </div>
      </form>
    </div>
  );
};

export default ProductForm;
