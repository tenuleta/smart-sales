import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import Header from './Header';
import Dashboard from './Dashboard';
import Customers from './Customers';
import Products from './Products';
import Inventory from './Inventory';
import Sales from './Sales';
import ForecastDashboard from './ForecastDashboard';
import ProductPerformance from './ProductPerformance';
import Reports from './Reports';
import Settings from './Settings';
import ApiTest from './ApiTest';
import RoleProtectedRoute from './RoleProtectedRoute';
import NotFound from './NotFound';
import './Layout.css';

const Layout = () => {
  return (
    <div className="layout">
      <Sidebar />
      <main className="main-content">
        <Header />
        <div className="content-area">
          <Routes>
            {/* Default dashboard route */}
            <Route path="/dashboard" element={<Dashboard />} />

            {/* Main navigation routes */}
            <Route path="/customers" element={<Customers />} />
            <Route path="/products" element={<Products />} />
            <Route path="/inventory" element={<Inventory />} />
            <Route path="/sales" element={<Sales />} />

            {/* Role-protected forecast routes - restricted for salesperson */}
            <Route
              path="/forecast-dashboard"
              element={
                <RoleProtectedRoute restrictedRoles={['salesperson']}>
                  <ForecastDashboard />
                </RoleProtectedRoute>
              }
            />
            <Route
              path="/product-performance"
              element={
                <RoleProtectedRoute restrictedRoles={['salesperson']}>
                  <ProductPerformance />
                </RoleProtectedRoute>
              }
            />

            {/* Other routes */}
            <Route
              path="/reports"
              element={
                <RoleProtectedRoute restrictedRoles={['admin']}>
                  <Reports />
                </RoleProtectedRoute>
              }
            />
            <Route path="/settings" element={<Settings />} />
            <Route path="/api-test" element={<ApiTest />} />

            {/* Default redirect to dashboard */}
            <Route path="/" element={<Navigate to="/dashboard" replace />} />

            {/* 404 for unknown routes within the app */}
            <Route path="*" element={<NotFound />} />
          </Routes>
        </div>
      </main>
    </div>
  );
};

export default Layout;
