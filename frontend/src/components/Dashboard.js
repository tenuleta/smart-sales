import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useDashboard } from '../contexts/DashboardContext';
import { formatNumber, formatCurrency } from '../utils/formatters';
import Analytics from './Analytics';
import OutOfStockModal from './OutOfStockModal';
import LowStockModal from './LowStockModal';
import CustomersModal from './CustomersModal';
import ActiveUsersModal from './ActiveUsersModal';
import { Users, Package, TrendingUp, AlertTriangle, XCircle } from 'lucide-react';
import './Dashboard.css';

const Dashboard = () => {
  const navigate = useNavigate();
  const [dashboardStats, setDashboardStats] = useState({
    total_customers: 0,
    total_products: 0,
    total_sales: 0,
    total_revenue: 0,
    total_inventory_value: 0,
    low_stock_count: 0,
    out_of_stock_count: 0,
    recent_sales_30_days: 0,
    recent_revenue_30_days: 0,
    user_role: 'salesperson'
  });
  const [activeUsersData, setActiveUsersData] = useState({
    total_users: 0,
    active_last_30_days: 0,
    active_last_7_days: 0,
    active_last_24_hours: 0,
    activity_percentage: 0,
    users_by_role: {},
    recent_active_users: []
  });
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showOutOfStockModal, setShowOutOfStockModal] = useState(false);
  const [showLowStockModal, setShowLowStockModal] = useState(false);
  const [showCustomersModal, setShowCustomersModal] = useState(false);
  const [showActiveUsersModal, setShowActiveUsersModal] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState('All Categories');
  const { api, isAuthenticated, user } = useAuth();
  const { refreshTrigger } = useDashboard();

  // Function to get stock status for products
  const getStockStatus = (product) => {
    const stock = product.inventory_stock || 0;
    if (stock === 0) return 'out-of-stock';
    if (stock <= 10) return 'low-stock';
    return 'in-stock';
  };

  // Function to get stock status class for table rows
  const getStockStatusClass = (product) => {
    const status = getStockStatus(product);
    if (status === 'out-of-stock') return 'stock-critical';
    if (status === 'low-stock') return 'stock-warning';
    return 'stock-normal';
  };

  // Function to navigate to Products page
  const handleViewAllProducts = () => {
    navigate('/products');
  };

  // Available categories
  const categories = ['All Categories', 'detergent', 'oil', 'cosmetics', 'Food'];

  const fetchData = useCallback(async () => {
    if (!isAuthenticated) {
      setError('Please log in to view dashboard data.');
      setLoading(false);
      return;
    }

    try {
      setLoading(true);

      // Build API URLs with category filter
      const categoryParam = selectedCategory !== 'All Categories' ? `?category=${encodeURIComponent(selectedCategory)}` : '';
      const apiCalls = [
        api.get(`/api/dashboard/${categoryParam}`),
        api.get(`/api/products/${categoryParam}`)
      ];

      // Add active users data call for admin users
      const [statsResponse, productsResponse, ...otherResponses] = await Promise.all(apiCalls);

      setDashboardStats(statsResponse.data);

      // If user is admin, also fetch active users data
      if (statsResponse.data.user_role === 'admin') {
        try {
          const activeUsersResponse = await api.get('/api/active-users/');
          setActiveUsersData(activeUsersResponse.data);
        } catch (activeUsersError) {
          console.error('Failed to fetch active users data:', activeUsersError);
        }
      }

      // Products are already filtered by the backend API
      setProducts(productsResponse.data.slice(0, 6)); // Show only first 6 products
      setError(null);
    } catch (err) {
      console.error('API Error:', err);

      if (err.response?.status === 401) {
        setError('Authentication failed. Please log in again.');
        // Clear local storage and redirect to login after a delay
        setTimeout(() => {
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          window.location.reload();
        }, 2000);
      } else if (err.response?.status === 403) {
        setError('Access denied. You do not have permission to view this data.');
      } else if (err.code === 'NETWORK_ERROR' || !err.response) {
        setError('Failed to connect to server. Make sure Django backend is running on port 8000.');
      } else {
        setError(`Failed to fetch data. Server error: ${err.response?.status || 'Unknown'}`);
      }
    } finally {
      setLoading(false);
    }
  }, [selectedCategory, api, isAuthenticated]);

  useEffect(() => {
    fetchData();
  }, [fetchData, refreshTrigger]); // Re-fetch when fetchData or refreshTrigger changes



  // Filter stat cards based on user role
  const getStatCards = () => {
    const allCards = [
      {
        title: 'Total Customers',
        value: formatNumber(dashboardStats.total_customers),
        icon: Users,
        roles: ['admin', 'salesperson'],
        color: '#3b82f6',
        onClick: () => setShowCustomersModal(true)
      },
      // Show Active Users for admin, Total Revenue for manager
      ...(dashboardStats.user_role === 'admin' ? [{
        title: 'Active Users',
        value: formatNumber(activeUsersData.active_last_30_days),
        icon: Users,
        roles: ['admin'],
        color: '#10b981',
        onClick: () => setShowActiveUsersModal(true)
      }] : [{
        title: 'Total Revenue',
        value: formatCurrency(dashboardStats.total_revenue),
        icon: TrendingUp,
        roles: ['manager'],
        color: '#f59e0b'
      }]),
      // Out of Stock card for salesperson and manager
      {
        title: 'Out of Stock',
        value: formatNumber(dashboardStats.out_of_stock_count),
        icon: XCircle,
        roles: ['admin', 'manager', 'salesperson'],
        color: '#dc2626',
        onClick: () => setShowOutOfStockModal(true)
      },
      {
        title: 'Low Stock Items',
        value: formatNumber(dashboardStats.low_stock_count),
        icon: AlertTriangle,
        roles: ['admin', 'manager', 'salesperson'],
        color: '#f97316',
        onClick: () => setShowLowStockModal(true)
      },
    ];

    return allCards.filter(card => card.roles.includes(dashboardStats.user_role));
  };

  const statCards = getStatCards();

  if (loading) {
    return (
      <div className="dashboard-loading">
        <div className="loading-spinner"></div>
        <p>Loading Dashboard...</p>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <p>Welcome back! Here's what's happening with your business today.</p>

        {/* Category Filter */}
        <div className="category-filter">
          <label htmlFor="category-select">Filter by Category:</label>
          <select
            id="category-select"
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="category-dropdown"
          >
            {categories.map(category => (
              <option key={category} value={category}>{category}</option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div className="error-card">
          <div className="error-icon">⚠️</div>
          <div className="error-content">
            <h3>Connection Error</h3>
            <p>{error}</p>
            <button onClick={fetchData} className="retry-button">Retry</button>
          </div>
        </div>
      )}

      {!error && (
        <>
          <div className="stats-grid">
            {statCards.map((stat, index) => {
              const IconComponent = stat.icon;
              return (
                <div
                  key={index}
                  className={`stat-card modern ${stat.onClick ? 'clickable' : ''}`}
                  onClick={stat.onClick}
                  style={{ '--card-color': stat.color }}
                >
                  <div className="stat-icon" style={{ backgroundColor: `${stat.color}15`, color: stat.color }}>
                    <IconComponent size={24} />
                  </div>
                  <div className="stat-content">
                    <h3 className="stat-title">{stat.title}</h3>
                    <p className="stat-value">{stat.value}</p>
                  </div>
                  <div className="stat-accent" style={{ backgroundColor: stat.color }}></div>
                </div>
              );
            })}
          </div>

          {/* Analytics Section for Managers and Admins */}
          {(dashboardStats.user_role === 'manager' || dashboardStats.user_role === 'admin') && (
            <div className="analytics-section">
              <Analytics />
            </div>
          )}

          <div className="dashboard-sections">
            <div className="section">
              <div className="section-header">
                <h2>Recent Products</h2>
              </div>
              {products.length === 0 ? (
                <div className="empty-state">
                  <div className="empty-icon">
                    <Package size={48} />
                  </div>
                  <h3>No Products Found</h3>
                  <p>Add some products to get started!</p>
                </div>
              ) : (
                <>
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
                        </tr>
                      </thead>
                      <tbody>
                        {products.map(product => (
                          <tr key={product.id} className={`product-row ${getStockStatusClass(product)}`}>
                            <td className="product-name">{product.name}</td>
                            <td>
                              <span className="category-badge">{product.category}</span>
                            </td>
                            <td className="product-price">{formatCurrency(product.price)}</td>
                            <td className="stock-quantity">{formatNumber(product.inventory_stock || 0)}</td>
                            <td>{product.unit}</td>
                            <td>
                              <span className={`stock-badge ${getStockStatus(product)}`}>
                                {getStockStatus(product).replace('-', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <div className="table-footer">
                    <button className="view-all-btn" onClick={handleViewAllProducts}>
                      View All Products
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </>
      )}

      {/* Out of Stock Modal */}
      <OutOfStockModal
        isOpen={showOutOfStockModal}
        onClose={() => setShowOutOfStockModal(false)}
        selectedCategory={selectedCategory}
      />

      {/* Low Stock Modal */}
      <LowStockModal
        isOpen={showLowStockModal}
        onClose={() => setShowLowStockModal(false)}
        selectedCategory={selectedCategory}
      />

      {/* Customers Modal */}
      <CustomersModal
        isOpen={showCustomersModal}
        onClose={() => setShowCustomersModal(false)}
      />

      {/* Active Users Modal */}
      <ActiveUsersModal
        isOpen={showActiveUsersModal}
        onClose={() => setShowActiveUsersModal(false)}
        activeUsersData={activeUsersData}
      />
    </div>
  );
};

export default Dashboard;
