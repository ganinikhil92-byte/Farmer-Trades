import React, { useEffect, useState } from 'react';
import { History, MonitorCheck, RefreshCw, ShieldAlert } from 'lucide-react';
import api from '../../utils/api';
import { useAdminAuth } from '../../context/AdminAuthContext';

interface AuditEntry {
  id: number;
  adminEmail: string;
  adminRole: string;
  action: string;
  resourceType: string;
  resourceId: string;
  details: Record<string, any>;
  ipAddress: string;
  timestamp: string;
}

interface SessionRow {
  id: number;
  sessionId: string;
  adminEmail: string;
  roleName: string;
  ipAddress: string;
  userAgent: string;
  createdAt: string;
  expiresAt: string;
  revoked: boolean;
}

export default function AuditAndSessions() {
  const { hasPermission } = useAdminAuth();
  const [logs, setLogs] = useState<AuditEntry[]>([]);
  const [sessions, setSessions] = useState<SessionRow[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState('');
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');

  const loadAll = async () => {
    setLoading(true);
    try {
      const [auditRes, sessRes] = await Promise.all([
        api.get('/admin/audit-log?limit=100'),
        api.get('/admin/sessions?limit=50'),
      ]);
      setLogs(auditRes.data?.logs || []);
      setSessions(sessRes.data?.sessions || []);
      setCurrentSessionId(sessRes.data?.currentSessionId || '');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleRevoke = async (sessionId: string) => {
    setMsg('');
    await api.post(`/admin/sessions/${sessionId}/revoke`);
    setMsg(`Session ${sessionId.slice(0, 8)}... revoked.`);
    await loadAll();
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <History size={22} color="#174d32" />
            Security Audit Log &amp; Active Sessions
          </h2>
          <p style={{ color: 'var(--color-text-muted)', fontSize: '0.9rem' }}>
            Track every administrative action and manage active admin portal sessions.
          </p>
        </div>
        <button className="btn btn-secondary btn-sm" onClick={loadAll}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {msg && <div className="badge badge-amber">{msg}</div>}

      {/* Active Sessions */}
      <div className="card">
        <h3 style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <MonitorCheck size={18} color="#398653" /> Admin Sessions ({sessions.length})
        </h3>
        {loading ? (
          <p>Loading sessions...</p>
        ) : (
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Admin</th>
                  <th>Role</th>
                  <th>IP Address</th>
                  <th>Created</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {sessions.map((s) => (
                  <tr key={s.sessionId}>
                    <td style={{ fontWeight: 600 }}>
                      {s.adminEmail}{' '}
                      {s.sessionId === currentSessionId && (
                        <span className="badge badge-blue">Current</span>
                      )}
                    </td>
                    <td>{s.roleName}</td>
                    <td>{s.ipAddress || '—'}</td>
                    <td style={{ fontSize: '0.78rem' }}>
                      {new Date(s.createdAt).toLocaleString()}
                    </td>
                    <td>
                      {s.revoked ? (
                        <span className="badge badge-red">Revoked</span>
                      ) : (
                        <span className="badge badge-green">Active</span>
                      )}
                    </td>
                    <td>
                      {!s.revoked && hasPermission('*') && s.sessionId !== currentSessionId && (
                        <button
                          className="btn btn-danger btn-sm"
                          onClick={() => handleRevoke(s.sessionId)}
                        >
                          <ShieldAlert size={13} /> Revoke
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Audit Log */}
      <div className="card">
        <h3 style={{ marginBottom: '1rem' }}>Audit Trail ({logs.length})</h3>
        {loading ? (
          <p>Loading audit log...</p>
        ) : (
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Admin</th>
                  <th>Action</th>
                  <th>Resource</th>
                  <th>IP</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((entry) => (
                  <tr key={entry.id}>
                    <td style={{ fontSize: '0.78rem', whiteSpace: 'nowrap' }}>
                      {new Date(entry.timestamp).toLocaleString()}
                    </td>
                    <td>{entry.adminEmail}</td>
                    <td>
                      <span className="badge badge-blue">{entry.action}</span>
                    </td>
                    <td>
                      {entry.resourceType}
                      {entry.resourceId ? ` #${entry.resourceId}` : ''}
                    </td>
                    <td>{entry.ipAddress || '—'}</td>
                    <td style={{ fontSize: '0.75rem', color: '#475569' }}>
                      {JSON.stringify(entry.details)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
