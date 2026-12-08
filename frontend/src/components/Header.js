import React from 'react';
import { useLocation } from 'react-router-dom';
import UserProfile from './UserProfile';
import NotificationBell from './NotificationBell';
import './Header.css';

const Header = () => {
  const location = useLocation();

  const getSectionTitle = (pathname) => {
    const titles = {
      '/dashboard': 'Dashboard',
      '/customers': 'Customers',
      '/products': 'Products',
      '/inventory': 'Inventory',
      '/sales': 'Sales',
      '/forecast-dashboard': 'Forecast Dashboard',
      '/product-performance': 'Product Performance',
      '/reports': 'Reports',
      '/settings': 'Settings',
      '/api-test': 'API Test'
    };
    return titles[pathname] || 'Dashboard';
  };

  return (
    <header className="main-header">
      <div className="header-content">
        <div className="header-left">
          <h1 className="page-title">{getSectionTitle(location.pathname)}</h1>
        </div>

        <div className="header-right">
          <NotificationBell />
          <UserProfile />
        </div>
      </div>
    </header>
  );
};

export default Header;
