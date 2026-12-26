import React, { useEffect, useState, FormEvent } from 'react';
import { Shield, UserPlus, CheckCircle2, XCircle, KeyRound } from 'lucide-react';
import api from '../../utils/api';
import { useAdminAuth } from '../../context/AdminAuthContext';

interface RoleDef {
  id: number;
  name: string;
  displayName: string;
  description: string;
  permissions: string[];
}

interface AdminUserRow {
  id: number;
  email: string;
  name: string;
  roleName: string;
  roleDisplayName: string;
  isActive: boolean;
  invitedBy?: string;
  lastLogin?: string;
}

export default function AdminUsersRBAC() {
  const { user } = useAdminAuth();
  const [roles, setRoles] = useState<RoleDef[]>([]);
  const [adminUsers, setAdminUsers] = useState<AdminUserRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Invite form state
  const [email, setEmail] = useState('');
  const [name, setName] = useState('');
  const [roleName, setRoleName] = useState('admin');
  const [password, setPassword] = useState('');
  const [creating, setCreating] = useState(false);

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const [rolesRes, usersRes] = await Promise.all([
        api.get('/admin/roles'),
        api.get('/admin/users'),
      ]);
      setRoles(rolesRes.data?.roles || []);
      setAdminUsers(usersRes.data?.users || []);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load RBAC data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');
    setCreating(true);
    try {
      await api.post('/admin/users', { email, name, roleName, password: password || undefined });
      setSuccessMsg(`Administrator ${email} added with role ${roleName}.`);
      setEmail('');
      setName('');
      setPassword('');
      await loadData();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not create admin user.');
    } finally {
      setCreating(false);
    }
  };

  const handleRoleChange = async (adminId: number, newRole: string) => {
    setError('');
    setSuccessMsg('');
    try {
      await api.put(`/admin/users/${adminId}`, { roleName: newRole });
      setSuccessMsg('Administrator role updated.');
      await loadData();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to update role.');
    }
  };

  const handleToggleActive = async (row: AdminUserRow) => {
    setError('');
    setSuccessMsg('');
    try {
      await api.put(`/admin/users/${row.id}`, { isActive: !row.isActive });
      setSuccessMsg(`${row.email} is now ${!row.isActive ? 'active' : 'suspended'}.`);
      await loadData();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to update status.');
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div>
        <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Shield size={22} color="#174d32" />
          Admin Roles &amp; Access Control (RBAC)
        </h2>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.9rem' }}>
          Manage administrator accounts and assign granular permissions (Super Admin, Admin, Marketplace Manager, Support Admin).
        </p>
      </div>

      {error && (
        <div className="badge badge-red" style={{ padding: '0.75rem 1rem', borderRadius: '0.5rem' }}>
          {error}
        </div>
      )}
      {successMsg && (
        <div className="badge badge-green" style={{ padding: '0.75rem 1rem', borderRadius: '0.5rem' }}>
          {successMsg}
        </div>
      )}

      {/* Role Matrix */}
      <div className="card">
        <h3 style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <KeyRound size={18} color="#398653" /> Role Permission Matrix
        </h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1rem' }}>
          {roles.map((r) => (
            <div
              key={r.id}
              style={{
                border: '1px solid var(--color-border)',
                borderRadius: '0.75rem',
                padding: '1rem',
                background: '#f8faf7',
              }}
            >
              <div style={{ fontWeight: 700, color: '#174d32', marginBottom: '0.25rem' }}>
                {r.displayName}
              </div>
              <div style={{ fontSize: '0.78rem', color: '#475569', marginBottom: '0.75rem' }}>
                {r.description}
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem' }}>
                {r.permissions.map((p) => (
                  <span key={p} className="badge badge-green" style={{ fontSize: '0.7rem' }}>
                    {p === '*' ? 'ALL PERMISSIONS (*)' : p}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Invite / Create Admin User */}
      <div className="card">
        <h3 style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <UserPlus size={18} color="#398653" /> Add Administrator
        </h3>
        <form
          onSubmit={handleCreate}
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))',
            gap: '0.85rem',
            alignItems: 'end',
          }}
        >
          <div>
            <label className="form-label">Email</label>
            <input
              type="email"
              className="input"
              placeholder="manager@farmertrades.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="form-label">Full Name</label>
            <input
              type="text"
              className="input"
              placeholder="Admin Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="form-label">Role</label>
            <select
              className="input"
              value={roleName}
              onChange={(e) => setRoleName(e.target.value)}
            >
              {roles.map((r) => (
                <option key={r.name} value={r.name}>
                  {r.displayName}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="form-label">Password (if new user)</label>
            <input
              type="password"
              className="input"
              placeholder="Min 6 characters"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button type="submit" disabled={creating} className="btn btn-primary">
            {creating ? 'Adding...' : 'Add Admin'}
          </button>
        </form>
      </div>

      {/* Admin Users Table */}
      <div className="card">
        <h3 style={{ marginBottom: '1rem' }}>Authorized Administrators ({adminUsers.length})</h3>
        {loading ? (
          <p>Loading administrators...</p>
        ) : (
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Assigned Role</th>
                  <th>Status</th>
                  <th>Invited By</th>
                  <th>Last Login</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {adminUsers.map((row) => {
                  const isSelf = row.email === user?.email;
                  return (
                    <tr key={row.id}>
                      <td style={{ fontWeight: 600 }}>{row.name}</td>
                      <td>{row.email}</td>
                      <td>
                        <select
                          className="input"
                          style={{ padding: '0.35rem 0.6rem', fontSize: '0.82rem' }}
                          value={row.roleName}
                          disabled={isSelf}
                          onChange={(e) => handleRoleChange(row.id, e.target.value)}
                        >
                          {roles.map((r) => (
                            <option key={r.name} value={r.name}>
                              {r.displayName}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td>
                        {row.isActive ? (
                          <span className="badge badge-green">
                            <CheckCircle2 size={12} /> Active
                          </span>
                        ) : (
                          <span className="badge badge-red">
                            <XCircle size={12} /> Inactive
                          </span>
                        )}
                      </td>
                      <td>{row.invitedBy || '—'}</td>
                      <td style={{ fontSize: '0.78rem', color: '#64748b' }}>
                        {row.lastLogin ? new Date(row.lastLogin).toLocaleString() : 'Never'}
                      </td>
                      <td>
                        <button
                          className={`btn btn-sm ${row.isActive ? 'btn-danger' : 'btn-primary'}`}
                          disabled={isSelf}
                          onClick={() => handleToggleActive(row)}
                        >
                          {row.isActive ? 'Deactivate' : 'Activate'}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
