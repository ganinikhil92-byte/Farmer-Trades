import React, { ReactNode } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Wheat } from 'lucide-react';
import { AdminAuthProvider, useAdminAuth } from './context/AdminAuthContext';
import AdminLayout from './components/AdminLayout';

import AdminLogin from './pages/admin/AdminLogin';
import AdminDashboard from './pages/admin/AdminDashboard';
import FarmersList from './pages/admin/FarmersList';
import CustomersList from './pages/admin/CustomersList';
import ProduceManager from './pages/admin/ProduceManager';
import SoilTestAdmin from './pages/admin/SoilTestAdmin';
import ListingsOrders from './pages/admin/ListingsOrders';
import MasterStocks from './pages/admin/MasterStocks';
import QueriesList from './pages/admin/QueriesList';
import ManageList from './pages/admin/ManageList';
import AdminProfile from './pages/admin/AdminProfile';
import AdminUsersRBAC from './pages/admin/AdminUsersRBAC';
import AuditAndSessions from './pages/admin/AuditAndSessions';

function ProtectedRoute({
  children,
  permission,
}: {
  children: ReactNode;
  permission?: string;
}) {
  const { user, loading, hasPermission } = useAdminAuth();

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <p style={{ color: '#475569' }}>Verifying administrator session...</p>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (permission && !hasPermission(permission)) {
    return (
      <AdminLayout>
        <div className="card">
          <h3>Access Denied</h3>
          <p style={{ color: '#64748b', marginTop: '0.5rem' }}>
            Your role ({user.roleDisplayName}) does not have permission: <code>{permission}</code>.
          </p>
        </div>
      </AdminLayout>
    );
  }

  return <AdminLayout>{children}</AdminLayout>;
}

export default function App() {
  return (
    <AdminAuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<AdminLogin />} />

          <Route
            path="/"
            element={
              <ProtectedRoute permission="dashboard:view">
                <AdminDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/farmers"
            element={
              <ProtectedRoute permission="farmers:read">
                <FarmersList />
              </ProtectedRoute>
            }
          />
          <Route
            path="/customers"
            element={
              <ProtectedRoute permission="buyers:read">
                <CustomersList />
              </ProtectedRoute>
            }
          />
          <Route
            path="/produce"
            element={
              <ProtectedRoute permission="produce:read">
                <ProduceManager />
              </ProtectedRoute>
            }
          />
          <Route
            path="/soil-tests"
            element={
              <ProtectedRoute permission="soil_tests:read">
                <SoilTestAdmin />
              </ProtectedRoute>
            }
          />
          <Route
            path="/listings-orders"
            element={
              <ProtectedRoute permission="listings:read">
                <ListingsOrders />
              </ProtectedRoute>
            }
          />
          <Route
            path="/master-stocks"
            element={
              <ProtectedRoute permission="produce:read">
                <MasterStocks />
              </ProtectedRoute>
            }
          />
          <Route
            path="/queries"
            element={
              <ProtectedRoute permission="queries:read">
                <QueriesList />
              </ProtectedRoute>
            }
          />
          <Route
            path="/manage-list"
            element={
              <ProtectedRoute permission="produce:write">
                <ManageList title="Crops" endpoint="crops" icon={<Wheat size={18} />} />
              </ProtectedRoute>
            }
          />
          <Route
            path="/rbac"
            element={
              <ProtectedRoute permission="*">
                <AdminUsersRBAC />
              </ProtectedRoute>
            }
          />
          <Route
            path="/security"
            element={
              <ProtectedRoute permission="audit:read">
                <AuditAndSessions />
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <AdminProfile />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AdminAuthProvider>
  );
}
