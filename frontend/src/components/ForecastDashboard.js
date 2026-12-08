import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Area, AreaChart } from 'recharts';
import { TrendingUp, Package, AlertTriangle, Target, BarChart3, RefreshCw } from 'lucide-react';
import './ForecastDashboard.css';

const ForecastDashboard = () => {
  const { api } = useAuth();
  const [products, setProducts] = useState([]);
  const [selectedProduct, setSelectedProduct] = useState('');
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDashboardData = useCallback(async () => {
    if (!selectedProduct) return;

    setLoading(true);
    setError('');

    try {
      console.log('Loading dashboard data for product:', selectedProduct);
      console.log('API instance:', api);
      const response = await api.get(`/api/forecasts/dashboard/${selectedProduct}/`);
      console.log('Dashboard response:', response.data);
      setDashboardData(response.data);
    } catch (err) {
      console.error('Error loading dashboard data:', err);
      console.error('Error response:', err.response);
      console.error('Error status:', err.response?.status);
      console.error('Error data:', err.response?.data);

      if (err.response?.status === 401) {
        setError('Authentication required. Please login again.');
      } else if (err.response?.status === 403) {
        setError('Access denied. You do not have permission to view forecast data.');
      } else if (err.response?.status === 404) {
        setError('Product not found or no forecast data available.');
      } else {
        setError(`Failed to load forecast data: ${err.response?.data?.error || err.message}`);
      }
    } finally {
      setLoading(false);
    }
  }, [selectedProduct, api]);

  // Load products on component mount
  useEffect(() => {
    const loadProducts = async () => {
      try {
        console.log('Loading products...');
        const response = await api.get('/api/products/');
        console.log('Products response:', response.data);

        const products = response.data.results || response.data;
        setProducts(products);

        if (products?.length > 0) {
          const firstProduct = products[0];
          console.log('Setting first product:', firstProduct);
          setSelectedProduct(firstProduct.id.toString());
        } else {
          console.log('No products found');
          setError('No products available');
        }
      } catch (err) {
        console.error('Error loading products:', err);
        console.error('Products error response:', err.response);
        setError('Failed to load products');
      } finally {
        setInitialLoading(false);
      }
    };

    if (api) {
      loadProducts();
    }
  }, [api]);

  // Load dashboard data when product is selected
  useEffect(() => {
    if (selectedProduct && api) {
      loadDashboardData();
    }
  }, [selectedProduct, api, loadDashboardData]);

  const handleProductChange = (e) => {
    setSelectedProduct(e.target.value);
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
  };



  if (initialLoading) {
    return (
      <div className="forecast-dashboard-container">
        <div className="dashboard-loading">
          <div className="loading-spinner"></div>
          <p>Loading Forecast Dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="forecast-dashboard-container">
      <div className="dashboard-header">
        <div className="header-left">
          <h2>Forecast Dashboard</h2>
          <p>Monitor sales forecasts and inventory alerts</p>
        </div>
        <div className="header-controls">
          <select 
            value={selectedProduct} 
            onChange={handleProductChange}
            className="product-selector"
            disabled={loading}
          >
            <option value="">Select a product...</option>
            {products.map(product => (
              <option key={product.id} value={product.id}>
                {product.name}
              </option>
            ))}
          </select>
          <button
            onClick={loadDashboardData}
            className="refresh-btn"
            disabled={loading || !selectedProduct}
          >
            <RefreshCw className={`btn-icon ${loading ? 'spinning' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="error-message">
          <AlertTriangle className="error-icon" />
          <span>{error}</span>
          <button onClick={loadDashboardData} className="retry-btn">
            Retry
          </button>
        </div>
      )}

      {dashboardData && (
        <>
          {/* Reorder Alert Banner */}
          {dashboardData.reorder_alert.show_alert && (
            <div className="reorder-alert">
              <AlertTriangle className="alert-icon" />
              <div className="alert-content">
                <h4>Reorder Alert</h4>
                <p>{dashboardData.reorder_alert.message}</p>
              </div>
            </div>
          )}

          {/* Summary Cards */}
          <div className="summary-cards">
            <div className="summary-card best-case">
              <div className="card-icon">
                <TrendingUp />
              </div>
              <div className="card-content">
                <h3>Best Case</h3>
                <p className="card-value">{dashboardData.summary.best_case}</p>
                <span className="card-label">units</span>
              </div>
            </div>

            <div className="summary-card average-case">
              <div className="card-icon">
                <Target />
              </div>
              <div className="card-content">
                <h3>Average Case</h3>
                <p className="card-value">{dashboardData.summary.average_case}</p>
                <span className="card-label">units</span>
              </div>
            </div>

            <div className="summary-card worst-case">
              <div className="card-icon">
                <BarChart3 />
              </div>
              <div className="card-content">
                <h3>Worst Case</h3>
                <p className="card-value">{dashboardData.summary.worst_case}</p>
                <span className="card-label">units</span>
              </div>
            </div>

            <div className="summary-card current-inventory">
              <div className="card-icon">
                <Package />
              </div>
              <div className="card-content">
                <h3>Current Stock</h3>
                <p className="card-value">{dashboardData.product.current_stock}</p>
                <span className="card-label">units</span>
              </div>
            </div>
          </div>



          {/* Forecast Chart */}
          <div className="chart-container">
            <h3>2-Month Forecast Trend</h3>
            {loading ? (
              <div className="chart-loading">
                <div className="loading-spinner"></div>
                <p>Loading chart data...</p>
              </div>
            ) : dashboardData.forecast_data.length > 0 ? (
              <ResponsiveContainer width="50%" height={280}>
                <AreaChart data={dashboardData.forecast_data}>
                  <defs>
                    <linearGradient id="colorPredicted" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#003366" stopOpacity={0.8}/>
                      <stop offset="95%" stopColor="#003366" stopOpacity={0.1}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis 
                    dataKey="date" 
                    tickFormatter={formatDate}
                    stroke="#64748b"
                  />
                  <YAxis stroke="#64748b" />
                  <Tooltip 
                    labelFormatter={(value) => `Date: ${formatDate(value)}`}
                    formatter={(value, name) => [
                      `${value} units`, 
                      name === 'predicted_quantity' ? 'Predicted Sales' : name
                    ]}
                  />
                  <Legend />
                  <Area
                    type="monotone"
                    dataKey="predicted_quantity"
                    stroke="#003366"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#colorPredicted)"
                    name="Predicted Sales"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="no-data">
                <BarChart3 className="no-data-icon" />
                <p>No forecast data available for this product</p>
                <p className="no-data-subtitle">Generate forecasts to see predictions here</p>
              </div>
            )}
          </div>
        </>
      )}

      {!dashboardData && !loading && selectedProduct && (
        <div className="no-data">
          <BarChart3 className="no-data-icon" />
          <p>No forecast data available</p>
          <p className="no-data-subtitle">Select a product to view forecast dashboard</p>
        </div>
      )}
    </div>
  );
};

export default ForecastDashboard;
