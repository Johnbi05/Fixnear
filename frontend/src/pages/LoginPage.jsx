import React, { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { MapPin, Lock, Mail, AlertCircle, ArrowRight, ShieldCheck, UserCheck, Users } from 'lucide-react';

export const LoginPage = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  // Role selector defaulted to localStorage or 'citizen'
  const [selectedRole, setSelectedRole] = useState(() => {
    try {
      const saved = localStorage.getItem('fixnear_login_role');
      if (saved && ['citizen', 'staff', 'admin'].includes(saved.toLowerCase())) {
        return saved.toLowerCase();
      }
    } catch {
      // Fallback if localStorage is inaccessible
    }
    return 'citizen';
  });

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const searchParams = new URLSearchParams(location.search);
  const sessionExpired = searchParams.get('session_expired');

  // VITE_SHOW_DEMO: Show demo accounts only when explicitly set to 'true' (defaults to false)
  const showDemo = import.meta.env.VITE_SHOW_DEMO === 'true';

  const roleLabel = selectedRole === 'admin' ? 'Admin' : selectedRole === 'staff' ? 'Staff' : 'Citizen';

  const handleRoleChange = (roleKey) => {
    setSelectedRole(roleKey);
    try {
      localStorage.setItem('fixnear_login_role', roleKey);
    } catch {
      // Ignore storage write issues
    }
    // Changing the role clears any error message
    setError('');
  };

  const handleRoleKeyDown = (e, roleKey) => {
    if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault();
      handleRoleChange(roleKey);
    } else if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
      e.preventDefault();
      const roles = ['citizen', 'staff', 'admin'];
      const nextIndex = (roles.indexOf(roleKey) + 1) % roles.length;
      handleRoleChange(roles[nextIndex]);
    } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
      e.preventDefault();
      const roles = ['citizen', 'staff', 'admin'];
      const prevIndex = (roles.indexOf(roleKey) - 1 + roles.length) % roles.length;
      handleRoleChange(roles[prevIndex]);
    }
  };

  const handleUseDemoAccount = () => {
    setError('');
    if (selectedRole === 'admin') {
      setEmail('admin@fixnear.gov.in');
      setPassword('Admin@123');
    } else if (selectedRole === 'staff') {
      setEmail('vikram.roads@fixnear.gov.in');
      setPassword('Staff@123');
    } else {
      setEmail('amit.kumar@gmail.com');
      setPassword('Citizen@123');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) {
      setError('Please provide both email and password.');
      return;
    }

    try {
      setLoading(true);
      setError('');
      // Send selectedRole as expected_role
      const loggedUser = await login(email, password, selectedRole);

      // Route dynamically to role dashboard based on verified authenticated user role
      const actualRole = (loggedUser.role || selectedRole).toLowerCase();
      if (actualRole === 'admin') {
        navigate('/admin/dashboard');
      } else if (actualRole === 'staff') {
        navigate('/staff/dashboard');
      } else {
        navigate('/citizen/dashboard');
      }
    } catch (err) {
      setError(err.response?.data?.message || 'Login failed. Please verify your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const roleOptions = [
    { key: 'citizen', label: 'Citizen', icon: Users, desc: 'Report & track problems' },
    { key: 'staff', label: 'Staff', icon: UserCheck, desc: 'Field tasks & repairs' },
    { key: 'admin', label: 'Admin', icon: ShieldCheck, desc: 'Triage & assignments' }
  ];

  return (
    <div style={{ minHeight: '80vh', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '1.5rem 1rem' }}>
      <div className="card" style={{ maxWidth: '460px', width: '100%', padding: '2rem 1.75rem', boxShadow: 'var(--shadow-lg)' }}>
        
        {/* Brand Header */}
        <div style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
          <div style={{ width: '48px', height: '48px', borderRadius: '12px', background: 'linear-gradient(135deg, #0d9488 0%, #0f172a 100%)', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', color: '#ffffff', marginBottom: '0.75rem' }}>
            <MapPin size={26} strokeWidth={2.4} />
          </div>
          <h2 style={{ fontSize: '1.5rem', color: '#0f172a', marginBottom: '0.25rem', fontWeight: 800 }}>
            Sign In to FixNear
          </h2>
          <p style={{ color: '#64748b', fontSize: '0.875rem' }}>
            Choose your portal role to access your dashboard
          </p>
        </div>

        {sessionExpired && (
          <div style={{ backgroundColor: '#fffbeb', border: '1px solid #fde68a', color: '#92400e', padding: '0.75rem', borderRadius: '0.5rem', fontSize: '0.8125rem', marginBottom: '1.25rem' }}>
            Your session expired or was revoked. Please sign in again.
          </div>
        )}

        {error && (
          <div style={{ backgroundColor: '#fef2f2', border: '1px solid #fecaca', color: '#b91c1c', padding: '0.75rem', borderRadius: '0.5rem', fontSize: '0.8125rem', marginBottom: '1.25rem', display: 'flex', alignItems: 'flex-start', gap: '0.5rem' }}>
            <AlertCircle size={16} style={{ marginTop: '0.125rem', flexShrink: 0 }} />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit}>
          
          {/* ONLY ONE Role Selector: Above Email Address */}
          <div style={{ marginBottom: '1.25rem' }}>
            <label className="form-label" style={{ marginBottom: '0.5rem', display: 'block', fontWeight: 600, color: '#334155' }}>
              Sign in as
            </label>
            <div
              role="radiogroup"
              aria-label="Sign in as"
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: '0.5rem'
              }}
            >
              {roleOptions.map((opt) => {
                const IconComponent = opt.icon;
                const isSelected = selectedRole === opt.key;
                return (
                  <div
                    key={opt.key}
                    role="radio"
                    aria-checked={isSelected}
                    tabIndex={0}
                    onClick={() => handleRoleChange(opt.key)}
                    onKeyDown={(e) => handleRoleKeyDown(e, opt.key)}
                    style={{
                      padding: '0.75rem 0.35rem',
                      borderRadius: '0.5rem',
                      border: isSelected ? '2px solid #0d9488' : '1px solid #e2e8f0',
                      backgroundColor: isSelected ? '#f0fdfa' : '#ffffff',
                      color: isSelected ? '#0f766e' : '#64748b',
                      boxShadow: isSelected ? '0 0 0 1px #0d9488, 0 1px 3px rgba(13, 148, 136, 0.15)' : 'none',
                      cursor: 'pointer',
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '0.35rem',
                      transition: 'all 0.15s ease',
                      outline: 'none',
                      textAlign: 'center'
                    }}
                  >
                    <IconComponent
                      size={20}
                      color={isSelected ? '#0d9488' : '#94a3b8'}
                      strokeWidth={isSelected ? 2.5 : 2}
                    />
                    <span style={{ fontSize: '0.8125rem', fontWeight: isSelected ? 700 : 500 }}>
                      {opt.label}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="form-group" style={{ marginBottom: '1rem' }}>
            <label className="form-label">Email Address</label>
            <div style={{ position: 'relative' }}>
              <input
                type="email"
                className="form-input"
                placeholder={
                  selectedRole === 'admin'
                    ? 'admin@fixnear.gov.in'
                    : selectedRole === 'staff'
                    ? 'vikram.roads@fixnear.gov.in'
                    : 'amit.kumar@gmail.com'
                }
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                style={{ paddingLeft: '2.5rem' }}
              />
              <Mail size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
            </div>
          </div>

          <div className="form-group" style={{ marginBottom: '1.25rem' }}>
            <label className="form-label">Password</label>
            <div style={{ position: 'relative' }}>
              <input
                type="password"
                className="form-input"
                placeholder="Enter password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                style={{ paddingLeft: '2.5rem' }}
              />
              <Lock size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
            </div>
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading}
            style={{ width: '100%', padding: '0.75rem', fontSize: '0.9375rem', fontWeight: 600 }}
          >
            {loading ? 'Authenticating...' : `Sign In as ${roleLabel}`}
            {!loading && <ArrowRight size={16} />}
          </button>
        </form>

        {/* Small text link for Demo Account autofill (shown only if VITE_SHOW_DEMO is true) */}
        {showDemo && (
          <div style={{ marginTop: '0.875rem', textAlign: 'center' }}>
            <button
              type="button"
              onClick={handleUseDemoAccount}
              style={{
                background: 'none',
                border: 'none',
                color: '#0d9488',
                fontSize: '0.8125rem',
                fontWeight: 600,
                cursor: 'pointer',
                textDecoration: 'underline',
                padding: '0.25rem 0.5rem'
              }}
            >
              Use demo {roleLabel} account
            </button>
          </div>
        )}

        {/* Dynamic Registration link following selected role */}
        <div style={{ marginTop: '1.25rem', textAlign: 'center', fontSize: '0.875rem', color: '#64748b' }}>
          <span>New here? </span>
          <Link
            to={`/register?role=${selectedRole}`}
            style={{ color: '#0d9488', fontWeight: 600, textDecoration: 'none' }}
          >
            Register as {roleLabel}
          </Link>
        </div>


      </div>
    </div>
  );
};

export default LoginPage;
