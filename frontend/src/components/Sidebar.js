import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  Package,
  Warehouse,
  ShoppingCart,
  TrendingUp,
  BarChart3,
  Activity,
  FileText,
  Settings,
  ChevronDown,
  ChevronRight
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import './Sidebar.css';



const Sidebar = () => {
  const [forecastDropdownOpen, setForecastDropdownOpen] = useState(false);
  const { user } = useAuth();
  const location = useLocation();

  // Check user roles for access control
  const isSalesperson = user?.profile?.role_name === 'salesperson';
  const isAdmin = user?.profile?.role_name === 'admin';

  // Helper function to check if route is active
  const isActiveRoute = (path) => {
    return location.pathname === path;
  };

  // Menu items for all users
  const menuItems = [
    { id: 'dashboard', name: 'Dashboard', icon: LayoutDashboard, path: '/dashboard' },
    { id: 'customers', name: 'Customers', icon: Users, path: '/customers' },
    { id: 'products', name: 'Products', icon: Package, path: '/products' },
    { id: 'inventory', name: 'Inventory', icon: Warehouse, path: '/inventory' },
    { id: 'sales', name: 'Sales', icon: ShoppingCart, path: '/sales' },
  ];

  const menuItemsAfterForecast = [
    { id: 'reports', name: 'Reports', icon: FileText, path: '/reports' },
    { id: 'settings', name: 'Settings', icon: Settings, path: '/settings' },
  ];

  const forecastItems = [
    { id: 'forecast-dashboard', name: 'Dashboard', icon: BarChart3, path: '/forecast-dashboard' },
    { id: 'product-performance', name: 'Performance', icon: Activity, path: '/product-performance' },
  ];

  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <h2 className="sidebar-title">
          <span className="tdc-text">TDC</span> Smart-Sales
        </h2>
      </div>

      <nav className="sidebar-nav">
        {menuItems.map((item) => {
          const IconComponent = item.icon;
          return (
            <Link
              key={item.id}
              to={item.path}
              className={`nav-item ${isActiveRoute(item.path) ? 'active' : ''}`}
            >
              <span className="nav-icon">
                <IconComponent size={18} />
              </span>
              <span className="nav-text">{item.name}</span>
            </Link>
          );
        })}

        {/* Forecast Dropdown - Hide only for salesperson */}
        {!isSalesperson && (
          <div className="nav-dropdown">
            <button
              className={`nav-item dropdown-toggle ${
                ['/forecast-dashboard', '/product-performance'].includes(location.pathname) ? 'active' : ''
              }`}
              onClick={() => setForecastDropdownOpen(!forecastDropdownOpen)}
            >
              <span className="nav-icon">
                <TrendingUp size={18} />
              </span>
              <span className="nav-text">Forecast</span>
              <span className="dropdown-arrow">
                {forecastDropdownOpen ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
              </span>
            </button>

            {forecastDropdownOpen && (
              <div className="dropdown-content">
                {forecastItems.map((item) => {
                  const IconComponent = item.icon;
                  return (
                    <Link
                      key={item.id}
                      to={item.path}
                      className={`nav-item dropdown-item ${isActiveRoute(item.path) ? 'active' : ''}`}
                    >
                      <span className="nav-icon">
                        <IconComponent size={16} />
                      </span>
                      <span className="nav-text">{item.name}</span>
                    </Link>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {menuItemsAfterForecast.map((item) => {
          // Hide Reports page for admins
          if (item.id === 'reports' && isAdmin) {
            return null;
          }

          const IconComponent = item.icon;
          return (
            <Link
              key={item.id}
              to={item.path}
              className={`nav-item ${isActiveRoute(item.path) ? 'active' : ''}`}
            >
              <span className="nav-icon">
                <IconComponent size={18} />
              </span>
              <span className="nav-text">{item.name}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
};

export default Sidebar;
