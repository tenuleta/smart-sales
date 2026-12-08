import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { AlertTriangle, X, Package } from 'lucide-react';
import './LowStockModal.css';

const LowStockModal = ({ isOpen, onClose, selectedCategory = 'All Categories' }) => {
  const [lowStockProducts, setLowStockProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const { api } = useAuth();

  const fetchLowStockProducts = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const categoryParam = selectedCategory !== 'All Categories' ? `?category=${encodeURIComponent(selectedCategory)}` : '';
      const response = await api.get(`/api/low-stock-alerts/${categoryParam}`);
      setLowStockProducts(response.data.alerts || []);
    } catch (err) {
      console.error('Error fetching low stock products:', err);
      if (err.response?.status === 403) {
        setError('You don\'t have permission to view this data.');
      } else {
        setError('Failed to fetch low stock products.');
      }
    } finally {
      setLoading(false);
    }
  }, [selectedCategory, api]);

  useEffect(() => {
    if (isOpen) {
      fetchLowStockProducts();
    }
  }, [isOpen, fetchLowStockProducts]);

  // Group products by category
  const groupProductsByCategory = () => {
    const grouped = lowStockProducts.reduce((groups, product) => {
      const category = product.category || 'Uncategorized';
      if (!groups[category]) {
        groups[category] = [];
      }
      groups[category].push(product);
      return groups;
    }, {});
    return grouped;
  };

  // Render category tables
  const renderCategoryTables = () => {
    const groupedProducts = groupProductsByCategory();
    const categories = ['detergent', 'cosmetics', 'oil', 'Food'];

    // If a specific category is selected, show only that category
    const categoriesToShow = selectedCategory !== 'All Categories'
      ? [selectedCategory]
      : categories;

    return categoriesToShow.map(category => {
      // Find products for this category (case-insensitive)
      const categoryProducts = Object.entries(groupedProducts).find(([key, products]) =>
        key.toLowerCase() === category.toLowerCase()
      );

      const products = categoryProducts ? categoryProducts[1] : [];

      if (products.length === 0) return null;

      return (
        <div key={category} className="category-table-section">
          <div className="category-table-header">
            <h4>{category} Products</h4>
            <div className="category-stats">
              <span className="total-count">{products.length} items</span>
              <span className="critical-count">
                {products.filter(p => p.status === 'critical').length} critical
              </span>
            </div>
          </div>

          <div className="category-table-container">
            <table className="category-table">
              <thead>
                <tr>
                  <th>Product Name</th>
                  <th>Current Stock</th>
                  <th>Reorder Level</th>
                  <th>Price</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {products.map(product => (
                  <tr key={product.id} className={`table-row ${product.status}`}>
                    <td className="product-name">{product.name}</td>
                    <td className={`current-stock ${product.status}`}>
                      {product.current_stock} {product.unit}
                    </td>
                    <td className="reorder-level">
                      {product.reorder_level} {product.unit}
                    </td>
                    <td className="product-price">ETB {product.price}</td>
                    <td>
                      <span className={`status-badge ${product.status}`}>
                        {product.status === 'critical' ? 'Critical' : 'Low Stock'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      );
    }).filter(Boolean);
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="low-stock-modal">
        <div className="modal-header">
          <div className="header-content">
            <AlertTriangle className="header-icon" size={24} />
            <div>
              <h3>Low Stock Alert</h3>
              <p>Products that need restocking soon</p>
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
              <p>Loading low stock products...</p>
            </div>
          )}

          {error && (
            <div className="error-state">
              <AlertTriangle size={48} />
              <h4>Error</h4>
              <p>{error}</p>
              <button onClick={fetchLowStockProducts} className="retry-btn">
                Try Again
              </button>
            </div>
          )}

          {!loading && !error && (
            <>
              {lowStockProducts.length === 0 ? (
                <div className="empty-state">
                  <Package size={48} />
                  <h4>All Good!</h4>
                  <p>No products are currently low on stock.</p>
                </div>
              ) : (
                <div className="category-tables-container">
                  {renderCategoryTables()}
                </div>
              )}
            </>
          )}
        </div>

        <div className="modal-footer">
          <button className="close-footer-btn" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

export default LowStockModal;
