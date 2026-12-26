import React, { useEffect, useState, FormEvent } from 'react';
import { useAuth } from '../../context/AuthContext';
import { Shield, Award, CheckCircle2, KeyRound, Copy, RefreshCw } from 'lucide-react';
import api from '../../utils/api';

export default function AdminProfile() {
  const { user } = useAuth();
  const [mfaStatus, setMfaStatus] = useState<{
    mfaEnabled: boolean;
    mfaRequiredForRole: boolean;
    enrolledAt?: string;
    remainingRecoveryCodes: number;
  } | null>(null);
  const [otpCode, setOtpCode] = useState('');
  const [newCodes, setNewCodes] = useState<string[]>([]);
  const [mfaMsg, setMfaMsg] = useState('');
  const [mfaErr, setMfaErr] = useState('');
  const [busy, setBusy] = useState(false);

  const loadMfaStatus = async () => {
    try {
      const res = await api.get('/admin/auth/mfa/status');
      if (res.data?.success) {
        setMfaStatus(res.data);
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadMfaStatus();
  }, []);

  const handleRegenerateCodes = async (e: FormEvent) => {
    e.preventDefault();
    setMfaErr('');
    setMfaMsg('');
    setBusy(true);
    try {
      const res = await api.post('/admin/auth/mfa/recovery-codes/regenerate', {
        otpCode: otpCode.trim(),
      });
      setNewCodes(res.data?.recoveryCodes || []);
      setOtpCode('');
      setMfaMsg('New recovery codes generated. Previous codes are now invalid.');
      await loadMfaStatus();
    } catch (err: any) {
      setMfaErr(err?.response?.data?.detail || 'Failed to regenerate recovery codes.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div style={{ color: 'var(--primary)', background: 'var(--primary-subtle)', padding: '0.5rem', borderRadius: 'var(--radius-md)' }}>
            <Shield size={22} />
          </div>
          <div>
            <h2>Administrator Profile</h2>
            <p>System governance, master data controls, and platform privileges.</p>
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1.5rem' }}>
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1.5rem' }}>
            <div
              style={{
                width: '64px',
                height: '64px',
                borderRadius: '50%',
                background: 'var(--primary)',
                color: 'white',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '1.75rem',
                fontWeight: 700
              }}
            >
              {user?.name.charAt(0) || 'A'}
            </div>
            <div>
              <h3 style={{ margin: 0 }}>{user?.name || 'Administrator'}</h3>
              <p style={{ margin: 0, color: 'var(--text-muted)' }}>{user?.email || 'nikhilgani987@gmail.com'}</p>
              <span className="badge badge-green" style={{ marginTop: '0.25rem', display: 'inline-block' }}>
                {user?.roleDisplayName || 'Full System Super-Admin'}
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', borderTop: '1px solid var(--border)', paddingTop: '1.25rem' }}>
            <div>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Jurisdiction</span>
              <p style={{ margin: '0.2rem 0 0', fontWeight: 600 }}>State of Karnataka, Department of Agriculture & APMC</p>
            </div>
            <div>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Official Email</span>
              <p style={{ margin: '0.2rem 0 0', fontWeight: 600 }}>{user?.email || 'nikhilgani987@gmail.com'}</p>
            </div>
            <div>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Security Level</span>
              <p style={{ margin: '0.2rem 0 0', fontWeight: 600 }}>Level 4 (Master Data CRUD + User Auditing)</p>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Award size={20} color="var(--primary)" /> Administrative Permissions
          </h3>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
            <li style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <CheckCircle2 size={16} color="var(--primary)" /> Add / Delete Crops Master Catalog
            </li>
            <li style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <CheckCircle2 size={16} color="var(--primary)" /> Verify & Deactivate Karnataka Farmers
            </li>
            <li style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <CheckCircle2 size={16} color="var(--primary)" /> Audit Customer Orders & Payment Gateway Transactions
            </li>
            <li style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <CheckCircle2 size={16} color="var(--primary)" /> Respond & Resolve Mandi Inquiries & Support Tickets
            </li>
          </ul>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <KeyRound size={20} color="var(--primary)" /> Two-Factor Authentication (TOTP MFA)
          </h3>
          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '1rem' }}>
            <span className={`badge ${mfaStatus?.mfaEnabled ? 'badge-green' : 'badge-amber'}`}>
              {mfaStatus?.mfaEnabled ? 'MFA Enabled' : 'MFA Pending'}
            </span>
            {mfaStatus && (
              <span className="badge badge-blue">
                Unused Recovery Codes: {mfaStatus.remainingRecoveryCodes}
              </span>
            )}
          </div>

          {mfaStatus?.mfaEnabled && (
            <form onSubmit={handleRegenerateCodes} style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
              <label className="form-label" style={{ marginBottom: 0 }}>
                Regenerate Recovery Codes (requires current 6-digit OTP)
              </label>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <input
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  className="input"
                  placeholder="6-digit OTP"
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  required
                />
                <button type="submit" disabled={busy || otpCode.length !== 6} className="btn btn-secondary btn-sm">
                  <RefreshCw size={14} /> Regenerate
                </button>
              </div>
              {mfaErr && <span className="badge badge-red">{mfaErr}</span>}
              {mfaMsg && <span className="badge badge-green">{mfaMsg}</span>}
              {newCodes.length > 0 && (
                <div style={{ background: '#f8faf7', border: '1px solid #e5ebe5', borderRadius: '0.5rem', padding: '0.75rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                    <strong style={{ fontSize: '0.8rem' }}>Save these new codes now (shown once):</strong>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => navigator.clipboard.writeText(newCodes.join('\n'))}
                    >
                      <Copy size={13} /> Copy
                    </button>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.35rem', fontFamily: 'monospace', fontSize: '0.8rem' }}>
                    {newCodes.map((c) => <div key={c}>{c}</div>)}
                  </div>
                </div>
              )}
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
