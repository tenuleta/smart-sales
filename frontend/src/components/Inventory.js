import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useDashboard } from '../contexts/DashboardContext';
import { formatNumber, formatCurrency } from '../utils/formatters';
import { Package, AlertTriangle, TrendingUp, TrendingDown, RefreshCw, Edit, Search } from 'lucide-react';
import './Inventory.css';

const Inventory = () => {
  const [inventory, setInventory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [filterStatus, setFilterStatus] = useState('all');
  const [editingItem, setEditingItem] = useState(null);
  const [showAllProducts, setShowAllProducts] = useState(false);
  const { api } = useAuth();
  const { refreshTrigger, triggerRefresh } = useDashboard();

  const fetchInventory = async () => {
    try {
      setLoading(true);
      setError('');
      const response = await api.get('/api/products/');
      setInventory(response.data);
    } catch (err) {
      console.error('Error fetching inventory:', err);
      setError('Failed to load inventory data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInventory();
  }, [refreshTrigger]); // Re-fetch when refreshTrigger changes

  const getStockStatus = (item) => {
    const stock = item.inventory_stock || 0;
    const reorderLevel = item.inventory_reorder_level || 10;
    
    if (stock === 0) return 'out-of-stock';
    if (stock <= reorderLevel) return 'low-stock';
    return 'in-stock';
  };

  const getStockStatusText = (item) => {
    const status = getStockStatus(item);
    switch (status) {
      case 'out-of-stock':
        return 'Out of Stock';
      case 'low-stock':
        return 'Low Stock';
      default:
        return 'In Stock';
    }
  };

  const filteredInventory = inventory.filter(item => {
    const matchesSearch = item.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         item.category.toLowerCase().includes(searchTerm.toLowerCase());

    if (filterStatus === 'all') return matchesSearch;

    const status = getStockStatus(item);
    return matchesSearch && status === filterStatus;
  });

  // Get products to display (first 10 or all based on showAllProducts state)
  const displayedInventory = showAllProducts ? filteredInventory : filteredInventory.slice(0, 10);
  const hasMoreProducts = filteredInventory.length > 10;

  const updateInventory = async (productId, newStock, newReorderLevel) => {
    try {
      // Update the inventory record
      const inventoryResponse = await api.get('/api/inventory/');
      const inventoryItem = inventoryResponse.data.find(inv => inv.product === productId);
      
      if (inventoryItem) {
        await api.patch(`/api/inventory/${inventoryItem.id}/`, {
          quantity_in_stock: newStock,
          reorder_level: newReorderLevel
        });
        
        // Refresh the inventory list
        await fetchInventory();
        triggerRefresh(); // Trigger dashboard refresh
        setEditingItem(null);
      }
    } catch (err) {
      console.error('Error updating inventory:', err);
      setError('Failed to update inventory');
    }
  };

  const handleEditSubmit = (e) => {
    e.preventDefault();
    const formData = new FormData(e.target);
    const newStock = parseInt(formData.get('stock'));
    const newReorderLevel = parseInt(formData.get('reorderLevel'));
    
    updateInventory(editingItem.id, newStock, newReorderLevel);
  };

  const getInventoryStats = () => {
    const totalProducts = inventory.length;
    const outOfStock = inventory.filter(item => getStockStatus(item) === 'out-of-stock').length;
    const lowStock = inventory.filter(item => getStockStatus(item) === 'low-stock').length;
    const totalValue = inventory.reduce((sum, item) => {
      return sum + ((item.inventory_stock || 0) * parseFloat(item.cost || 0));
    }, 0);

    return { totalProducts, outOfStock, lowStock, totalValue };
  };

  const stats = getInventoryStats();

  if (loading) {
    return (
      <div className="inventory-loading">
        <div className="loading-spinner"></div>
        <p>Loading inventory...</p>
      </div>
    );
  }

  return (
    <div className="inventory-container">
      <div className="inventory-header">
        <div className="header-left">
          <h2>Inventory Management</h2>
          <p>Monitor stock levels, manage reorder points, and track inventory value</p>
        </div>
        <button className="refresh-btn" onClick={fetchInventory}>
          <RefreshCw size={18} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="error-message">
          <AlertTriangle size={20} />
          {error}
          <button onClick={fetchInventory} className="retry-btn">Retry</button>
        </div>
      )}

      {/* Inventory Stats */}
      <div className="inventory-stats">
        <div className="stat-card critical">
          <div className="stat-icon">
            <TrendingDown size={24} />
          </div>
          <div className="stat-content">
            <h3>Out of Stock</h3>
            <p className="stat-value">{stats.outOfStock}</p>
          </div>
        </div>

        <div className="stat-card warning">
          <div className="stat-icon">
            <AlertTriangle size={24} />
          </div>
          <div className="stat-content">
            <h3>Low Stock</h3>
            <p className="stat-value">{stats.lowStock}</p>
          </div>
        </div>

        <div className="stat-card success">
          <div className="stat-icon">
            <TrendingUp size={24} />
          </div>
          <div className="stat-content">
            <h3>Total Value</h3>
            <p className="stat-value">ETB {stats.totalValue.toFixed(2)}</p>
          </div>
        </div>
      </div>

      {/* Search and Filters */}
      <div className="inventory-controls">
        <div className="search-box">
          <Search size={16} />
          <input
            type="text"
            placeholder="Search products..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <div className="filter-group">
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
          >
            <option value="all">All Items</option>
            <option value="in-stock">In Stock</option>
            <option value="low-stock">Low Stock</option>
            <option value="out-of-stock">Out of Stock</option>
          </select>
        </div>
      </div>

      {/* Inventory Table */}
      <div className="inventory-table-container">
        <table className="inventory-table">
          <thead>
            <tr>
              <th>Product</th>
              <th>Category</th>
              <th>Current Stock</th>
              <th>Reorder Level</th>
              <th>Status</th>
              <th>Unit Cost</th>
              <th>Total Value</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {displayedInventory.map(item => (
              <tr key={item.id} className={`inventory-row ${getStockStatus(item)}`}>
                <td>
                  <div className="product-info">
                    <strong>{item.name}</strong>
                    <small>{item.description}</small>
                  </div>
                </td>
                <td>
                  <span className="category-badge">{item.category}</span>
                </td>
                <td>
                  <span className={`stock-value ${getStockStatus(item)}`}>
                    {formatNumber(item.inventory_stock || 0)} {item.unit}
                  </span>
                </td>
                <td>{formatNumber(item.inventory_reorder_level || 10)} {item.unit}</td>
                <td>
                  <span className={`status-badge ${getStockStatus(item)}`}>
                    {getStockStatusText(item)}
                  </span>
                </td>
                <td>{formatCurrency(item.cost || 0)}</td>
                <td>{formatCurrency((item.inventory_stock || 0) * parseFloat(item.cost || 0))}</td>
                <td>
                  <button
                    className="edit-btn"
                    onClick={() => setEditingItem(item)}
                    title="Edit Stock Levels"
                  >
                    <Edit size={16} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {filteredInventory.length === 0 && (
          <div className="empty-state">
            <Package size={48} />
            <h3>No inventory items found</h3>
            <p>
              {searchTerm || filterStatus !== 'all'
                ? 'Try adjusting your search or filters'
                : 'No products available'
              }
            </p>
          </div>
        )}

        {/* More Button */}
        {hasMoreProducts && !showAllProducts && (
          <div className="more-button-container">
            <button
              className="more-btn"
              onClick={() => setShowAllProducts(true)}
            >
              More ({filteredInventory.length - 10} more products)
            </button>
          </div>
        )}

        {/* Show Less Button */}
        {showAllProducts && hasMoreProducts && (
          <div className="more-button-container">
            <button
              className="more-btn"
              onClick={() => setShowAllProducts(false)}
            >
              Show Less
            </button>
          </div>
        )}
      </div>

      {/* Edit Modal */}
      {editingItem && (
        <div className="modal-overlay">
          <div className="modal">
            <div className="modal-header">
              <h3>Edit Inventory - {editingItem.name}</h3>
              <button className="close-btn" onClick={() => setEditingItem(null)}>×</button>
            </div>
            <form onSubmit={handleEditSubmit} className="modal-form">
              <div className="form-group">
                <label htmlFor="stock">Current Stock</label>
                <input
                  type="number"
                  id="stock"
                  name="stock"
                  defaultValue={editingItem.inventory_stock || 0}
                  min="0"
                  required
                />
                <small>Current: {editingItem.inventory_stock || 0} {editingItem.unit}</small>
              </div>

              <div className="form-group">
                <label htmlFor="reorderLevel">Reorder Level</label>
                <input
                  type="number"
                  id="reorderLevel"
                  name="reorderLevel"
                  defaultValue={editingItem.inventory_reorder_level || 10}
                  min="0"
                  required
                />
                <small>Alert when stock falls below this level</small>
              </div>

              <div className="modal-actions">
                <button type="button" onClick={() => setEditingItem(null)} className="cancel-btn">
                  Cancel
                </button>
                <button type="submit" className="save-btn">
                  Save Changes
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Inventory;
