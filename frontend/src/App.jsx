import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Layout from './components/Layout';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Vendors from './pages/Vendors';
import Products from './pages/Products';
import Inventory from './pages/Inventory';
import Analytics from './pages/Analytics';
import Transactions from './pages/Transactions';
import Reports from './pages/Reports';
import Settings from './pages/Settings';
import DemandForecasting from './pages/DemandForecasting';
import CustomerAnalytics from './pages/CustomerAnalytics';
import RecommendationAnalytics from './pages/RecommendationAnalytics';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Login Route */}
          <Route path="/login" element={<Login />} />

          {/* Protected Application Routes */}
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Dashboard />} />
            <Route
              path="vendors"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <Vendors />
                </ProtectedRoute>
              }
            />
            <Route
              path="products"
              element={
                <ProtectedRoute allowedRoles={['admin', 'vendor']}>
                  <Products />
                </ProtectedRoute>
              }
            />
            <Route
              path="inventory"
              element={
                <ProtectedRoute allowedRoles={['admin', 'vendor']}>
                  <Inventory />
                </ProtectedRoute>
              }
            />
            <Route
              path="forecasting"
              element={
                <ProtectedRoute allowedRoles={['admin', 'vendor']}>
                  <DemandForecasting />
                </ProtectedRoute>
              }
            />
            <Route
              path="customer-analytics"
              element={
                <ProtectedRoute allowedRoles={['admin', 'vendor', 'customer']}>
                  <CustomerAnalytics />
                </ProtectedRoute>
              }
            />
            <Route
              path="recommendations"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <RecommendationAnalytics />
                </ProtectedRoute>
              }
            />
            <Route
              path="analytics"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <Analytics />
                </ProtectedRoute>
              }
            />
            <Route
              path="transactions"
              element={
                <ProtectedRoute allowedRoles={['admin', 'vendor', 'customer']}>
                  <Transactions />
                </ProtectedRoute>
              }
            />
            <Route
              path="reports"
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <Reports />
                </ProtectedRoute>
              }
            />
            <Route
              path="settings"
              element={
                <ProtectedRoute allowedRoles={['admin', 'vendor', 'customer']}>
                  <Settings />
                </ProtectedRoute>
              }
            />
          </Route>

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
