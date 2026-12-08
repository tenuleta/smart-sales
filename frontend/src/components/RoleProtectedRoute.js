import React from 'react';
import { useAuth } from '../contexts/AuthContext';
import AccessDenied from './AccessDenied';

const RoleProtectedRoute = ({ children, allowedRoles = [], restrictedRoles = [] }) => {
  const { user } = useAuth();
  
  // Get user role
  const userRole = user?.profile?.role_name || 'user';
  
  // Check if user role is restricted (for salesperson restrictions)
  if (restrictedRoles.length > 0 && restrictedRoles.includes(userRole)) {
    return <AccessDenied userRole={userRole} />;
  }
  
  // Check if user role is allowed (for specific role requirements)
  if (allowedRoles.length > 0 && !allowedRoles.includes(userRole)) {
    return <AccessDenied userRole={userRole} />;
  }
  
  return children;
};

export default RoleProtectedRoute;
