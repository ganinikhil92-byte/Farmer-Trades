import React, { useState, FormEvent, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Shield, Lock, Mail, ArrowLeft, CheckCircle2, AlertCircle } from 'lucide-react';
import '../Landing.css';

export default function AdminLogin() {
  const { user, login, logout } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState('nikhilgani987@gmail.com');
  const [password, setPassword] = useState('Nikhil@2005');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  // If already logged in as admin, redirect to admin dashboard
  useEffect(() => {
    if (user && user.role === 'admin') {
      navigate('/admin', { replace: true });
    }
  }, [user, navigate]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError('');

    if (!email.trim()) {
      setError('Please enter your administrator email address.');
      return;
    }
    if (!password) {
      setError('Please enter your administrator password.');
      return;
    }

    setLoading(true);
    try {
      if (user && user.role !== 'admin') {
        logout();
      }
      const res = await login(email.trim(), password, 'admin');
      if (res.success) {
        navigate('/admin', { replace: true });
      } else {
        setError(res.error || 'Authentication failed. Please verify your admin credentials.');
      }
    } catch (err: any) {
      setError(err?.message || 'Server error during authentication.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div
      className="auth-page"
      style={{
        background: 'radial-gradient(circle at 20% 30%, rgba(240, 247, 239, 0.85) 0%, rgba(248, 250, 247, 0.95) 70%)',
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '1.5rem',
      }}
    >
      <div
        className="auth-card animate-scaleIn"
        style={{
          background: '#FFFFFF',
          maxWidth: '460px',
          boxShadow: '0 16px 40px rgba(20, 35, 26, 0.08)',
          border: '1px solid #E5EBE5',
          borderRadius: '1.5rem',
          padding: '2.5rem 2rem',
        }}
      >
        <div className="auth-header" style={{ marginBottom: '1.5rem', textAlign: 'center' }}>
          <div
            style={{
              width: '64px',
              height: '64px',
              borderRadius: '16px',
              background: '#E6F4E7',
              color: '#174D32',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              margin: '0 auto 1rem auto',
              border: '1px solid rgba(85, 166, 107, 0.3)',
            }}
          >
            <Shield size={32} />
          </div>
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.4rem',
              padding: '0.25rem 0.75rem',
              borderRadius: '9999px',
              background: '#E6F4E7',
              border: '1px solid rgba(85, 166, 107, 0.3)',
              fontSize: '0.75rem',
              fontWeight: 700,
              color: '#174D32',
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              marginBottom: '0.6rem',
            }}
          >
            <CheckCircle2 size={13} />
            Restricted Access
          </div>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: '#14231A', margin: 0 }}>
            Karnataka Admin Portal
          </h2>
          <p style={{ fontSize: '0.875rem', color: '#68736B', marginTop: '0.35rem' }}>
            Official Administrator & Master Control Access
          </p>
        </div>

        {user && user.role !== 'admin' && (
          <div
            style={{
              background: '#eff6ff',
              border: '1px solid #bfdbfe',
              borderRadius: '0.75rem',
              padding: '0.75rem 1rem',
              marginBottom: '1.25rem',
              fontSize: '0.85rem',
              color: '#1e40af',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: '0.5rem',
            }}
          >
            <div>
              Signed in as <strong>{user.name}</strong> ({user.role}). Sign in below to switch to Administrator.
            </div>
            <button
              type="button"
              onClick={() => logout()}
              style={{
                background: '#dbeafe',
                border: '1px solid #93c5fd',
                color: '#1e40af',
                fontWeight: 700,
                fontSize: '0.78rem',
                padding: '0.25rem 0.55rem',
                borderRadius: '0.4rem',
                cursor: 'pointer',
                whiteSpace: 'nowrap',
              }}
            >
              Sign Out First
            </button>
          </div>
        )}

        {error && (
          <div
            className="auth-error"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem',
              textAlign: 'left',
              padding: '0.75rem 1rem',
            }}
          >
            <AlertCircle size={18} style={{ flexShrink: 0 }} />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <div className="form-group">
            <label className="form-label" style={{ fontWeight: 600, color: '#334155', fontSize: '0.875rem' }}>
              Administrator Email
            </label>
            <div className="input-with-icon">
              <Mail size={18} />
              <input
                type="email"
                className="input"
                required
                placeholder="admin@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="off"
                name="admin_direct_email"
                autoFocus
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label" style={{ fontWeight: 600, color: '#334155', fontSize: '0.875rem' }}>
              Admin Secure Password
            </label>
            <div className="input-with-icon">
              <Lock size={18} />
              <input
                type="password"
                className="input"
                required
                placeholder="Enter password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="new-password"
                name="admin_direct_password"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="btn btn-primary"
            style={{
              width: '100%',
              padding: '0.85rem',
              fontSize: '1rem',
              fontWeight: 700,
              background: 'linear-gradient(135deg, #059669 0%, #047857 100%)',
              border: 'none',
              boxShadow: '0 4px 12px rgba(5, 150, 105, 0.35)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '0.5rem',
            }}
          >
            {loading ? 'Authenticating...' : 'Sign In to Admin Portal'}
          </button>
        </form>

        <div style={{ textAlign: 'center', marginTop: '1.5rem' }}>
          <Link
            to="/"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.35rem',
              fontSize: '0.85rem',
              color: '#64748b',
              textDecoration: 'none',
              fontWeight: 600,
            }}
          >
            <ArrowLeft size={16} /> Back to Main Public Portal
          </Link>
        </div>
      </div>
    </div>
  );
}
