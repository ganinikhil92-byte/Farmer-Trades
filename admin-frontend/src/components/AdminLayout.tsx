import React, { ReactNode } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  ShoppingBag,
  TrendingUp,
  FlaskConical,
  ClipboardList,
  Shield,
  MessageSquare,
  Package,
  UserCog,
  History,
  LogOut,
  Sprout,
  Lock,
} from 'lucide-react';
import { useAdminAuth } from '../context/AdminAuthContext';
import './DashboardLayout.css';

interface AdminNavItem {
  label: string;
  path: string;
  icon: ReactNode;
  permission?: string;
}

const adminNavItems: AdminNavItem[] = [
  { label: 'Admin Dashboard', path: '/', icon: <LayoutDashboard size={18} />, permission: 'dashboard:view' },
  { label: 'Manage Farmers', path: '/farmers', icon: <Users size={18} />, permission: 'farmers:read' },
  { label: 'Manage Buyers', path: '/customers', icon: <ShoppingBag size={18} />, permission: 'buyers:read' },
  { label: 'Produces & Prices', path: '/produce', icon: <TrendingUp size={18} />, permission: 'produce:read' },
  { label: 'Soil Test Requests', path: '/soil-tests', icon: <FlaskConical size={18} />, permission: 'soil_tests:read' },
  { label: 'Listings & Orders', path: '/listings-orders', icon: <ClipboardList size={18} />, permission: 'listings:read' },
  { label: 'Master Stocks', path: '/master-stocks', icon: <Package size={18} />, permission: 'produce:read' },
  { label: 'Support Queries', path: '/queries', icon: <MessageSquare size={18} />, permission: 'queries:read' },
  { label: 'Admin Roles & Users', path: '/rbac', icon: <UserCog size={18} />, permission: '*' },
  { label: 'Audit Log & Sessions', path: '/security', icon: <History size={18} />, permission: 'audit:read' },
  { label: 'Admin Profile', path: '/profile', icon: <Shield size={18} /> },
];

export default function AdminLayout({ children }: { children: ReactNode }) {
  const { user, logout, hasPermission } = useAdminAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const visibleItems = adminNavItems.filter(
    (item) => !item.permission || hasPermission(item.permission)
  );

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="dashboard-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-icon-wrap">
            <Sprout size={22} />
          </div>
          <div>
            <span className="brand-title">Farmer Trades</span>
            <span className="brand-subtitle">Admin Portal</span>
          </div>
        </div>

        <nav className="sidebar-nav">
          {visibleItems.map((item) => {
            const isActive =
              item.path === '/'
                ? location.pathname === '/'
                : location.pathname.startsWith(item.path);
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`sidebar-link ${isActive ? 'active' : ''}`}
              >
                {item.icon}
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="user-pill">
            <div className="user-avatar">
              {user?.name?.charAt(0).toUpperCase() || 'A'}
            </div>
            <div className="user-info">
              <div className="user-name">{user?.name || 'Administrator'}</div>
              <div className="user-role">
                {user?.roleDisplayName || 'Admin'}
              </div>
            </div>
          </div>
          <button onClick={handleLogout} className="logout-btn" title="Sign Out">
            <LogOut size={16} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      <main className="dashboard-main">
        <header className="dashboard-header">
          <div className="header-left">
            <span className="badge badge-green" style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
              <Lock size={12} /> admin.farmertrades.com
            </span>
          </div>
          <div className="header-right" style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <span className="badge badge-blue">
              Role: {user?.roleDisplayName || 'Administrator'}
            </span>
            <span style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>
              {user?.email}
            </span>
          </div>
        </header>

        <div className="dashboard-content">{children}</div>
      </main>
    </div>
  );
}
