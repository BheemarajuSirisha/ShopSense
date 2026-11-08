import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/useAuth';

export default function ProtectedRoute({ children, allowedRoles }) {
  const { user, isAuthenticated } = useAuth();
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  const role = (user?.tokenRole || (user?.role?.toLowerCase().includes('merchant') || user?.role?.toLowerCase().includes('vendor') ? 'vendor' : (user?.role?.toLowerCase().includes('customer') ? 'customer' : 'admin')));

  if (allowedRoles && !allowedRoles.includes(role)) {
    // Unauthorized route redirects to that role's home (e.g. '/' which renders role-specific dashboard/shop)
    return <Navigate to="/" replace />;
  }

  return children;
}
