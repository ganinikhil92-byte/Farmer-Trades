import React, { useState, FormEvent, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Shield,
  Lock,
  Mail,
  AlertCircle,
  CheckCircle2,
  KeyRound,
  Copy,
  Download,
  ArrowLeft,
  Smartphone,
} from 'lucide-react';
import { useAdminAuth } from '../../context/AdminAuthContext';
import api from '../../utils/api';

type AuthStep = 'credentials' | 'mfa_verify' | 'mfa_enroll' | 'mfa_recovery' | 'recovery_codes';

export default function AdminLogin() {
  const [step, setStep] = useState<AuthStep>('credentials');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [challengeToken, setChallengeToken] = useState('');
  const [adminEmailPreview, setAdminEmailPreview] = useState('');

  // MFA Verify / Enroll / Recovery state
  const [otpCode, setOtpCode] = useState('');
  const [recoveryCode, setRecoveryCode] = useState('');
  const [qrCodeDataUri, setQrCodeDataUri] = useState('');
  const [manualKey, setManualKey] = useState('');
  const [issuedRecoveryCodes, setIssuedRecoveryCodes] = useState<string[]>([]);
  const [pendingSession, setPendingSession] = useState<{ token: string; admin: any } | null>(null);
  const [codesSavedConfirmed, setCodesSavedConfirmed] = useState(false);
  const [copiedNotice, setCopiedNotice] = useState('');

  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const { user, login, completeMfaSession } = useAdminAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (user && step !== 'recovery_codes') {
      navigate('/', { replace: true });
    }
  }, [user, step, navigate]);

  const initiateEnrollment = async (cToken: string) => {
    setError('');
    setSubmitting(true);
    try {
      const res = await api.post('/admin/auth/mfa/enroll/initiate', {
        challengeToken: cToken,
      });
      setQrCodeDataUri(res.data?.qrCodeDataUri || '');
      setManualKey(res.data?.manualKey || '');
      setStep('mfa_enroll');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to initialize MFA enrollment.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCredentialsSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const result = await login(email, password);
      if (!result.success) {
        setError(result.error || 'Authentication failed.');
        return;
      }
      if (result.mfaRequired && result.challengeToken) {
        setChallengeToken(result.challengeToken);
        setAdminEmailPreview(result.adminPreview?.email || email.trim().toLowerCase());
        setOtpCode('');
        setRecoveryCode('');
        if (result.enrollmentRequired || !result.mfaEnrolled) {
          await initiateEnrollment(result.challengeToken);
        } else {
          setStep('mfa_verify');
        }
        return;
      }
      if (result.adminPreview?.roleName === 'super_admin' || result.adminPreview?.roleName === 'admin') {
        setError('MFA verification is mandatory before entering the dashboard.');
        return;
      }
      navigate('/', { replace: true });
    } finally {
      setSubmitting(false);
    }
  };

  const handleMfaVerifySubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const res = await api.post('/admin/auth/mfa/verify', {
        challengeToken,
        otpCode: otpCode.trim(),
      });
      if (res.data?.success && res.data?.token && res.data?.admin) {
        await completeMfaSession(res.data.token, res.data.admin);
        navigate('/', { replace: true });
      } else {
        setError('MFA verification failed.');
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Invalid or expired 6-digit authenticator code.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleEnrollVerifySubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const res = await api.post('/admin/auth/mfa/enroll/verify', {
        challengeToken,
        otpCode: otpCode.trim(),
      });
      if (res.data?.success && res.data?.token && res.data?.admin) {
        setIssuedRecoveryCodes(res.data?.recoveryCodes || []);
        setPendingSession({ token: res.data.token, admin: res.data.admin });
        setCodesSavedConfirmed(false);
        setStep('recovery_codes');
      } else {
        setError('Enrollment verification failed.');
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Invalid 6-digit authenticator code.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRecoverySubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const res = await api.post('/admin/auth/mfa/recovery', {
        challengeToken,
        recoveryCode: recoveryCode.trim(),
      });
      if (res.data?.success && res.data?.token && res.data?.admin) {
        await completeMfaSession(res.data.token, res.data.admin);
        navigate('/', { replace: true });
      } else {
        setError('Recovery code verification failed.');
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Invalid or already used recovery code.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCopy = async (text: string, label: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedNotice(`${label} copied`);
      setTimeout(() => setCopiedNotice(''), 2500);
    } catch {
      setCopiedNotice('Copy failed — please copy manually.');
    }
  };

  const handleDownloadRecoveryCodes = () => {
    const content = [
      'Farmer Trades Administration Portal — Single-Use MFA Recovery Codes',
      `Account: ${adminEmailPreview}`,
      `Generated: ${new Date().toISOString()}`,
      '',
      ...issuedRecoveryCodes.map((c, idx) => `${idx + 1}. ${c}`),
      '',
      'Each code can be used only once. Store this file securely.',
    ].join('\n');
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'farmer-trades-admin-recovery-codes.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleContinueAfterCodes = async () => {
    if (!pendingSession || !codesSavedConfirmed) return;
    await completeMfaSession(pendingSession.token, pendingSession.admin);
    navigate('/', { replace: true });
  };

  const resetToLogin = () => {
    setStep('credentials');
    setChallengeToken('');
    setOtpCode('');
    setRecoveryCode('');
    setQrCodeDataUri('');
    setManualKey('');
    setError('');
  };

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'linear-gradient(135deg, #0a271c 0%, #174d32 50%, #103c2b 100%)',
        padding: '1.5rem',
      }}
    >
      <div
        className="card-elevated"
        style={{
          width: '100%',
          maxWidth: step === 'mfa_enroll' || step === 'recovery_codes' ? '480px' : '430px',
          padding: '2.25rem',
          background: '#ffffff',
        }}
      >
        <div style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
          <div
            style={{
              width: '54px',
              height: '54px',
              borderRadius: '14px',
              background: '#e6f4e7',
              color: '#174d32',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              marginBottom: '0.85rem',
            }}
          >
            {step === 'mfa_enroll' ? <Smartphone size={28} /> : <Shield size={28} />}
          </div>
          <h2 style={{ fontSize: '1.5rem', color: '#14263d', marginBottom: '0.35rem' }}>
            Farmer Trades Admin
          </h2>
          <p style={{ fontSize: '0.85rem', color: '#64748b' }}>
            {step === 'credentials' && (
              <>Restricted Administration Portal · <strong>admin.farmertrades.com</strong></>
            )}
            {step === 'mfa_verify' && `Two-Factor Verification for ${adminEmailPreview}`}
            {step === 'mfa_enroll' && `Set Up Authenticator MFA for ${adminEmailPreview}`}
            {step === 'mfa_recovery' && `Recovery Code Verification for ${adminEmailPreview}`}
            {step === 'recovery_codes' && 'Save Your Single-Use Recovery Codes'}
          </p>
        </div>

        {error && (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem',
              padding: '0.75rem 1rem',
              borderRadius: '0.65rem',
              background: '#fee2e2',
              color: '#b91c1c',
              fontSize: '0.85rem',
              marginBottom: '1.25rem',
            }}
          >
            <AlertCircle size={16} style={{ flexShrink: 0 }} />
            <span>{error}</span>
          </div>
        )}

        {copiedNotice && (
          <div className="badge badge-green" style={{ width: '100%', justifyContent: 'center', marginBottom: '1rem' }}>
            {copiedNotice}
          </div>
        )}

        {/* Step 1: Email & Password */}
        {step === 'credentials' && (
          <form onSubmit={handleCredentialsSubmit}>
            <div className="form-group">
              <label className="form-label" htmlFor="admin-email">
                Administrator Email
              </label>
              <div style={{ position: 'relative' }}>
                <Mail
                  size={16}
                  style={{
                    position: 'absolute',
                    left: '0.85rem',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    color: '#64748b',
                  }}
                />
                <input
                  id="admin-email"
                  type="email"
                  className="input"
                  style={{ paddingLeft: '2.4rem' }}
                  placeholder="owner@farmertrades.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  autoComplete="email"
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="admin-password">
                Password
              </label>
              <div style={{ position: 'relative' }}>
                <Lock
                  size={16}
                  style={{
                    position: 'absolute',
                    left: '0.85rem',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    color: '#64748b',
                  }}
                />
                <input
                  id="admin-password"
                  type="password"
                  className="input"
                  style={{ paddingLeft: '2.4rem' }}
                  placeholder="Enter administrator password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  autoComplete="current-password"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="btn btn-primary"
              style={{ width: '100%', padding: '0.75rem 1rem', marginTop: '0.5rem' }}
            >
              {submitting ? 'Verifying Credentials...' : 'Sign In to Admin Portal'}
            </button>
          </form>
        )}

        {/* Screen A: MFA Verification */}
        {step === 'mfa_verify' && (
          <form onSubmit={handleMfaVerifySubmit}>
            <div className="form-group">
              <label className="form-label" htmlFor="mfa-otp">
                6-Digit Authenticator Code
              </label>
              <input
                id="mfa-otp"
                type="text"
                inputMode="numeric"
                maxLength={6}
                className="input"
                style={{ textAlign: 'center', fontSize: '1.35rem', letterSpacing: '0.35rem', fontWeight: 700 }}
                placeholder="000000"
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                required
                autoFocus
                autoComplete="one-time-code"
              />
              <p style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '0.45rem' }}>
                Open Google Authenticator or Microsoft Authenticator and enter the current 6-digit code.
              </p>
            </div>

            <button
              type="submit"
              disabled={submitting || otpCode.length !== 6}
              className="btn btn-primary"
              style={{ width: '100%', padding: '0.75rem 1rem' }}
            >
              {submitting ? 'Verifying Code...' : 'Verify & Sign In'}
            </button>

            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '1rem', fontSize: '0.82rem' }}>
              <button
                type="button"
                onClick={resetToLogin}
                style={{ color: '#475569', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}
              >
                <ArrowLeft size={14} /> Back to Sign In
              </button>
              <button
                type="button"
                onClick={() => { setError(''); setStep('mfa_recovery'); }}
                style={{ color: '#174d32', fontWeight: 600 }}
              >
                Use a recovery code
              </button>
            </div>
          </form>
        )}

        {/* Screen B: MFA Enrollment */}
        {step === 'mfa_enroll' && (
          <form onSubmit={handleEnrollVerifySubmit}>
            <div
              style={{
                background: '#f8faf7',
                border: '1px solid #e5ebe5',
                borderRadius: '0.75rem',
                padding: '1rem',
                marginBottom: '1rem',
                textAlign: 'center',
              }}
            >
              <p style={{ fontSize: '0.82rem', color: '#334155', marginBottom: '0.75rem' }}>
                Scan this QR code with Google Authenticator or Microsoft Authenticator:
              </p>
              {qrCodeDataUri ? (
                <img
                  src={qrCodeDataUri}
                  alt="TOTP MFA QR Code"
                  style={{
                    width: '180px',
                    height: '180px',
                    margin: '0 auto',
                    background: '#ffffff',
                    padding: '0.5rem',
                    borderRadius: '0.5rem',
                    border: '1px solid #e5ebe5',
                  }}
                />
              ) : (
                <p style={{ fontSize: '0.82rem', color: '#64748b' }}>Generating QR code...</p>
              )}

              {manualKey && (
                <div style={{ marginTop: '0.85rem' }}>
                  <div style={{ fontSize: '0.74rem', color: '#64748b', marginBottom: '0.25rem' }}>
                    Or enter this setup key manually:
                  </div>
                  <div
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '0.5rem',
                      background: '#ffffff',
                      border: '1px solid #d1dcd1',
                      borderRadius: '0.45rem',
                      padding: '0.35rem 0.65rem',
                      fontFamily: 'monospace',
                      fontSize: '0.82rem',
                      fontWeight: 600,
                    }}
                  >
                    <span>{manualKey}</span>
                    <button
                      type="button"
                      onClick={() => handleCopy(manualKey, 'Setup key')}
                      title="Copy setup key"
                    >
                      <Copy size={14} color="#174d32" />
                    </button>
                  </div>
                </div>
              )}
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="enroll-otp">
                Enter 6-Digit Verification Code
              </label>
              <input
                id="enroll-otp"
                type="text"
                inputMode="numeric"
                maxLength={6}
                className="input"
                style={{ textAlign: 'center', fontSize: '1.35rem', letterSpacing: '0.35rem', fontWeight: 700 }}
                placeholder="000000"
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                required
                autoComplete="one-time-code"
              />
            </div>

            <button
              type="submit"
              disabled={submitting || otpCode.length !== 6}
              className="btn btn-primary"
              style={{ width: '100%', padding: '0.75rem 1rem' }}
            >
              {submitting ? 'Activating MFA...' : 'Enable MFA & Continue'}
            </button>

            <button
              type="button"
              onClick={resetToLogin}
              style={{
                width: '100%',
                marginTop: '0.85rem',
                fontSize: '0.82rem',
                color: '#475569',
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '0.3rem',
              }}
            >
              <ArrowLeft size={14} /> Cancel
            </button>
          </form>
        )}

        {/* Screen C: Recovery Codes (shown once after enrollment) */}
        {step === 'recovery_codes' && (
          <div>
            <div
              style={{
                background: '#fef3c7',
                border: '1px solid rgba(217, 119, 6, 0.35)',
                color: '#92400e',
                borderRadius: '0.65rem',
                padding: '0.75rem 1rem',
                fontSize: '0.8rem',
                marginBottom: '1rem',
              }}
            >
              <strong>Important:</strong> These single-use recovery codes are shown <strong>only once</strong>.
              Save them in a password manager or secure offline location before continuing.
            </div>

            <div
              style={{
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: '0.5rem',
                background: '#f8faf7',
                border: '1px solid #e5ebe5',
                borderRadius: '0.65rem',
                padding: '0.9rem',
                marginBottom: '1rem',
                fontFamily: 'monospace',
                fontSize: '0.88rem',
                fontWeight: 700,
                textAlign: 'center',
              }}
            >
              {issuedRecoveryCodes.map((code) => (
                <div
                  key={code}
                  style={{
                    background: '#ffffff',
                    padding: '0.35rem',
                    borderRadius: '0.35rem',
                    border: '1px solid #e5ebe5',
                  }}
                >
                  {code}
                </div>
              ))}
            </div>

            <div style={{ display: 'flex', gap: '0.65rem', marginBottom: '1rem' }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ flex: 1 }}
                onClick={() => handleCopy(issuedRecoveryCodes.join('\n'), 'Recovery codes')}
              >
                <Copy size={14} /> Copy Codes
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ flex: 1 }}
                onClick={handleDownloadRecoveryCodes}
              >
                <Download size={14} /> Download .txt
              </button>
            </div>

            <label
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem',
                fontSize: '0.82rem',
                color: '#334155',
                marginBottom: '1rem',
                cursor: 'pointer',
              }}
            >
              <input
                type="checkbox"
                checked={codesSavedConfirmed}
                onChange={(e) => setCodesSavedConfirmed(e.target.checked)}
              />
              <span>I have saved my recovery codes securely.</span>
            </label>

            <button
              type="button"
              disabled={!codesSavedConfirmed}
              onClick={handleContinueAfterCodes}
              className="btn btn-primary"
              style={{ width: '100%', padding: '0.75rem 1rem', opacity: codesSavedConfirmed ? 1 : 0.6 }}
            >
              Continue to Admin Dashboard
            </button>
          </div>
        )}

        {/* Screen D: MFA Recovery */}
        {step === 'mfa_recovery' && (
          <form onSubmit={handleRecoverySubmit}>
            <div className="form-group">
              <label className="form-label" htmlFor="recovery-code">
                Single-Use Recovery Code
              </label>
              <div style={{ position: 'relative' }}>
                <KeyRound
                  size={16}
                  style={{
                    position: 'absolute',
                    left: '0.85rem',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    color: '#64748b',
                  }}
                />
                <input
                  id="recovery-code"
                  type="text"
                  className="input"
                  style={{ paddingLeft: '2.4rem', fontFamily: 'monospace', letterSpacing: '0.08rem', textTransform: 'uppercase' }}
                  placeholder="XXXX-XXXX"
                  value={recoveryCode}
                  onChange={(e) => setRecoveryCode(e.target.value)}
                  required
                  autoFocus
                />
              </div>
              <p style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '0.45rem' }}>
                Enter one of your unused 8-character recovery codes. It will be invalidated after sign-in.
              </p>
            </div>

            <button
              type="submit"
              disabled={submitting || recoveryCode.trim().length < 8}
              className="btn btn-primary"
              style={{ width: '100%', padding: '0.75rem 1rem' }}
            >
              {submitting ? 'Verifying Recovery Code...' : 'Verify Recovery Code & Sign In'}
            </button>

            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '1rem', fontSize: '0.82rem' }}>
              <button
                type="button"
                onClick={() => { setError(''); setStep('mfa_verify'); }}
                style={{ color: '#475569', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}
              >
                <ArrowLeft size={14} /> Use Authenticator Code
              </button>
              <button type="button" onClick={resetToLogin} style={{ color: '#475569' }}>
                Cancel
              </button>
            </div>
          </form>
        )}

        <div
          style={{
            marginTop: '1.5rem',
            paddingTop: '1rem',
            borderTop: '1px solid #e5ebe5',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '0.45rem',
            fontSize: '0.75rem',
            color: '#64748b',
          }}
        >
          <CheckCircle2 size={14} color="#16a34a" />
          <span>TOTP MFA · Audience-scoped JWT · Audit logging active</span>
        </div>
      </div>
    </div>
  );
}
