import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useDashboard } from '../contexts/DashboardContext';
import ProductForm from './ProductForm';
import ProductDetails from './ProductDetails';
import ConfirmationModal from './ConfirmationModal';

import { ToastContainer, useToast } from './Toast';
import { Search, Plus, Edit, Trash2, Eye } from 'lucide-react';
import './Products.css';

const Products = () => {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [editingProduct, setEditingProduct] = useState(null);

  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [productToDelete, setProductToDelete] = useState(null);
  const [validationErrors, setValidationErrors] = useState({});
  const { api } = useAuth();
  const { triggerRefresh } = useDashboard();
  const { toasts, removeToast } = useToast();

  useEffect(() => {
    fetchProducts();
    fetchCategories();
  }, []);

  const fetchProducts = async () => {
    try {
      setLoading(true);
      const response = await api.get('/api/products/');
      setProducts(response.data);
      setError(null);
    } catch (err) {
      setError('Failed to fetch products');
      console.error('Error fetching products:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchCategories = async () => {
    try {
      const response = await api.get('/api/categories/with_counts/');
      setCategories(response.data);
    } catch (err) {
      console.error('Error fetching categories:', err);
    }
  };

  const handleAddProduct = async (productData) => {
    try {
      setValidationErrors({});
      const response = await api.post('/api/products/', productData);
      setProducts([response.data, ...products]);
      triggerRefresh(); // Trigger dashboard refresh
      setShowForm(false);
      return { success: true };
    } catch (err) {
      console.error('Error adding product:', err);

      // Handle validation errors
      if (err.response?.status === 400 && err.response?.data) {
        const responseData = err.response.data;

        // Check for field-specific errors
        if (responseData.name || responseData.description || responseData.price || responseData.cost || responseData.category || responseData.unit) {
          const fieldErrors = {};
          Object.keys(responseData).forEach(field => {
            if (Array.isArray(responseData[field])) {
              fieldErrors[field] = responseData[field];
            } else if (typeof responseData[field] === 'string') {
              fieldErrors[field] = [responseData[field]];
            }
          });
          setValidationErrors(fieldErrors);
          return { success: false, fieldErrors };
        }
      }

      const errorMessage = err.response?.data?.error || err.response?.data?.detail || 'Failed to add product';
      return { success: false, error: errorMessage };
    }
  };

  const handleUpdateProduct = async (productId, productData) => {
    try {
      setValidationErrors({});
      const response = await api.put(`/api/products/${productId}/`, productData);
      setProducts(products.map(p => p.id === productId ? response.data : p));
      triggerRefresh(); // Trigger dashboard refresh
      setEditingProduct(null);
      if (selectedProduct && selectedProduct.id === productId) {
        setSelectedProduct(response.data);
      }
      return { success: true };
    } catch (err) {
      console.error('Error updating product:', err);

      // Handle validation errors
      if (err.response?.status === 400 && err.response?.data) {
        const responseData = err.response.data;

        // Check for field-specific errors
        if (responseData.name || responseData.description || responseData.price || responseData.cost || responseData.category || responseData.unit) {
          const fieldErrors = {};
          Object.keys(responseData).forEach(field => {
            if (Array.isArray(responseData[field])) {
              fieldErrors[field] = responseData[field];
            } else if (typeof responseData[field] === 'string') {
              fieldErrors[field] = [responseData[field]];
            }
          });
          setValidationErrors(fieldErrors);
          return { success: false, fieldErrors };
        }
      }

      const errorMessage = err.response?.data?.error || err.response?.data?.detail || 'Failed to update product';
      return { success: false, error: errorMessage };
    }
  };

  const handleDeleteProduct = (product) => {
    setProductToDelete(product);
    setShowDeleteConfirm(true);
  };

  const confirmDeleteProduct = async () => {
    if (!productToDelete) return;

    try {
      await api.delete(`/api/products/${productToDelete.id}/`);
      setProducts(products.filter(p => p.id !== productToDelete.id));
      triggerRefresh(); // Trigger dashboard refresh
      if (selectedProduct && selectedProduct.id === productToDelete.id) {
        setSelectedProduct(null);
      }
      setProductToDelete(null);
      setShowDeleteConfirm(false);
    } catch (err) {
      const errorMessage = err.response?.data?.message || err.response?.data?.error || 'Failed to delete product';
      setError(errorMessage);
      console.error('Error deleting product:', err);
      setShowDeleteConfirm(false);
      setProductToDelete(null);
    }
  };

  const cancelDeleteProduct = () => {
    setShowDeleteConfirm(false);
    setProductToDelete(null);
  };

  // Filter products based on search and category
  const filteredProducts = products.filter(product => {
    const matchesSearch =
      product.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      product.description?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (product.category_name && product.category_name.toLowerCase().includes(searchTerm.toLowerCase()));

    const matchesCategory = !selectedCategory || product.category === parseInt(selectedCategory);

    return matchesSearch && matchesCategory;
  });

  const handleProductSelect = (product) => {
    setSelectedProduct(product);
    setEditingProduct(null);
  };

  const handleEditProduct = (product) => {
    setEditingProduct(product);
    setSelectedProduct(null);
  };

  const handleBackToProducts = () => {
    setSelectedProduct(null);
    setEditingProduct(null);
  };

  const getStockStatus = (product) => {
    const stock = product.inventory_stock || 0;
    const reorderLevel = product.inventory_reorder_level || 10;

    if (stock === 0) return 'out-of-stock';
    if (stock <= reorderLevel) return 'low-stock';
    return 'in-stock';
  };

  // Helper function to get stock status class for styling
  const getStockStatusClass = (product) => {
    const status = getStockStatus(product);
    switch (status) {
      case 'out-of-stock':
        return 'stock-critical';
      case 'low-stock':
        return 'stock-warning';
      default:
        return 'stock-normal';
    }
  };

  if (loading) {
    return (
      <div className="products-loading">
        <div className="loading-spinner"></div>
        <p>Loading products...</p>
      </div>
    );
  }

  return (
    <div className="products-container">
      {error && (
        <div className="error-message">
          <span className="error-icon">⚠</span>
          {error}
          <button onClick={fetchProducts} className="retry-btn">Retry</button>
        </div>
      )}

      {/* Search and Filters Section - Redesigned */}
      <div className="filters-top-section">
        <div className="search-filter-row">
          <div className="search-box">
            <span className="search-icon"><Search size={16} /></span>
            <input
              type="text"
              placeholder="Search products..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          <div className="filter-section">
            <div className="filter-group">
              <select
                id="category-select"
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                className="category-dropdown"
              >
                <option value="">All Categories</option>
                {categories.map(category => (
                  <option key={category.id} value={category.id}>
                    {category.name} ({category.products_count || 0})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="add-product-section">
            <button
              className="add-product-btn-inline"
              onClick={() => setShowForm(true)}
            >
              <span className="btn-icon"><Plus size={18} /></span>
              Add New Product
            </button>
          </div>
        </div>
      </div>

      <div className="products-main-content">
        {selectedProduct && !editingProduct && !showForm && (
          <ProductDetails
            product={selectedProduct}
            onEdit={() => handleEditProduct(selectedProduct)}
            onBack={handleBackToProducts}
          />
        )}

        {!showForm && !editingProduct && !selectedProduct && (
          <div className="products-list-container">
            <div className="list-header">
              <h3>Products</h3>
              <div className="list-controls">
                <span className="results-count">
                  Showing {filteredProducts.length} of {products.length} products
                </span>
              </div>
            </div>

            {filteredProducts.length === 0 ? (
              <div className="empty-state">
                <div className="empty-icon">📦</div>
                <h4>No products found</h4>
                <p>
                  {searchTerm || selectedCategory
                    ? 'Try adjusting your search or filters'
                    : 'Add your first product to get started'
                  }
                </p>
                {!searchTerm && !selectedCategory && (
                  <button
                    className="empty-btn"
                    onClick={() => setShowForm(true)}
                  >
                    Add Your First Product
                  </button>
                )}
              </div>
            ) : (
              <div className="products-table-container">
                <table className="products-table">
                  <thead>
                    <tr>
                      <th>Product Name</th>
                      <th>Category</th>
                      <th>Price</th>
                      <th>Stock</th>
                      <th>Unit</th>
                      <th>Status</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredProducts.map(product => (
                      <tr key={product.id} className={`product-row ${getStockStatusClass(product)}`}>
                        <td className="product-name">{product.name}</td>
                        <td>
                          <span className="category-badge">{product.category_name || 'No Category'}</span>
                        </td>
                        <td className="product-price">ETB {product.price}</td>
                        <td className="stock-quantity">{product.inventory_stock || 0}</td>
                        <td>{product.unit}</td>
                        <td>
                          <span className={`stock-badge ${getStockStatus(product)}`}>
                            {getStockStatus(product).replace('-', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                          </span>
                        </td>
                        <td className="product-actions">
                          <button
                            className="action-btn view-btn"
                            onClick={() => handleProductSelect(product)}
                            title="View Details"
                          >
                            <Eye size={16} />
                          </button>
                          <button
                            className="action-btn edit-btn"
                            onClick={() => setEditingProduct(product)}
                            title="Edit Product"
                          >
                            <Edit size={16} />
                          </button>
                          <button
                            className="action-btn delete-btn"
                            onClick={() => handleDeleteProduct(product)}
                            title="Delete Product"
                          >
                            <Trash2 size={16} />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Add Product Modal */}
      {showForm && (
        <div className="modal-overlay">
          <div className="modal">
            <div className="modal-header">
              <h3>Add New Product</h3>
              <button className="close-btn" onClick={() => setShowForm(false)}>×</button>
            </div>
            <ProductForm
              onSubmit={handleAddProduct}
              onCancel={() => {
                setShowForm(false);
                setValidationErrors({});
              }}
              title="Add New Product"
              isModal={true}
              validationErrors={validationErrors}
            />
          </div>
        </div>
      )}

      {/* Edit Product Modal */}
      {editingProduct && (
        <div className="modal-overlay">
          <div className="modal">
            <div className="modal-header">
              <h3>Edit Product - {editingProduct.name}</h3>
              <button className="close-btn" onClick={() => setEditingProduct(null)}>×</button>
            </div>
            <ProductForm
              product={editingProduct}
              onSubmit={(data) => handleUpdateProduct(editingProduct.id, data)}
              onCancel={() => {
                setEditingProduct(null);
                setValidationErrors({});
              }}
              title="Edit Product"
              isModal={true}
              validationErrors={validationErrors}
            />
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      <ConfirmationModal
        isOpen={showDeleteConfirm}
        onClose={cancelDeleteProduct}
        onConfirm={confirmDeleteProduct}
        title="Are you sure?"
        message={`Do you want to delete "${productToDelete?.name}"? This action cannot be undone.`}
        confirmText="Yes"
        cancelText="Cancel"
        type="danger"
      />

      {/* Toast Container */}
      <ToastContainer toasts={toasts} removeToast={removeToast} />
    </div>
  );
};

export default Products;
