import React, { useState, useEffect } from 'react';
import { AlertTriangle, Package, RefreshCw } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import './LowStockAlerts.css';

const LowStockAlerts = () => {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const { api } = useAuth();

  const fetchLowStockAlerts = async () => {
    try {
      setLoading(true);
      setError('');
      const response = await api.get('/api/sales/low_stock_alerts/');
      setAlerts(response.data.alerts || []);
    } catch (err) {
      console.error('Error fetching low stock alerts:', err);
      setError('Failed to load low stock alerts');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLowStockAlerts();
  }, []);

  if (loading) {
    return (
      <div className="low-stock-alerts loading">
        <div className="loading-spinner"></div>
        <p>Loading alerts...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="low-stock-alerts error">
        <AlertTriangle size={20} />
        <span>{error}</span>
        <button onClick={fetchLowStockAlerts} className="retry-btn">
          <RefreshCw size={16} />
        </button>
      </div>
    );
  }

  if (alerts.length === 0) {
    return (
      <div className="low-stock-alerts empty">
        <Package size={24} />
        <p>All products are well stocked!</p>
      </div>
    );
  }

  return (
    <div className="low-stock-alerts">
      <div className="alerts-header">
        <h4>
          <AlertTriangle size={18} />
          Low Stock Alerts ({alerts.length})
        </h4>
        <button onClick={fetchLowStockAlerts} className="refresh-btn">
          <RefreshCw size={16} />
        </button>
      </div>

      <div className="alerts-list">
        {alerts.map(alert => (
          <div 
            key={alert.id} 
            className={`alert-item ${alert.status}`}
          >
            <div className="alert-info">
              <div className="alert-name">{alert.name}</div>
              <div className="alert-stock">
                {alert.current_stock} {alert.unit} remaining 
                (Reorder at {alert.reorder_level})
              </div>
              <div className="alert-category">{alert.category}</div>
            </div>
            <div className={`alert-status ${alert.status}`}>
              {alert.status === 'critical' ? 'OUT OF STOCK' : 'LOW STOCK'}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default LowStockAlerts;
