import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import PasswordField from '../components/PasswordField';
import {
  MapPin,
  User,
  Mail,
  Phone,
  Lock,
  Key,
  Briefcase,
  AlertCircle,
  CheckCircle2,
  ArrowRight,
  ShieldCheck,
  UserCheck,
  Users,
  Lightbulb,
  Check,
  CreditCard,
  FileText
} from 'lucide-react';

const EMAIL_TYPO_MAP = {
  'gmai.com': 'gmail.com',
  'gmial.com': 'gmail.com',
  'gamil.com': 'gmail.com',
  'yaho.com': 'yahoo.com',
  'yahooo.com': 'yahoo.com',
  'hotmial.com': 'hotmail.com',
  'outlok.com': 'outlook.com',
};

export const RegisterPage = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const searchParams = new URLSearchParams(location.search);
  const queryRole = searchParams.get('role');

  const [selectedRole, setSelectedRole] = useState(() => {
    if (queryRole && ['citizen', 'staff', 'admin'].includes(queryRole.toLowerCase())) {
      return queryRole.toLowerCase();
    }
    return 'citizen';
  });

  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    phone: '',
    id_type: '',
    id_number: '',
    department: 'Roads & Streetlights',
    admin_setup_code: '',
    password: '',
    confirm_password: ''
  });

  const [emailError, setEmailError] = useState('');
  const [emailTypoSuggestion, setEmailTypoSuggestion] = useState(null);
  const [phoneError, setPhoneError] = useState('');
  const [idTypeError, setIdTypeError] = useState('');
  const [idNumberError, setIdNumberError] = useState('');
  const [confirmPasswordError, setConfirmPasswordError] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [successMsg, setSuccessMsg] = useState('');

  // Keep selectedRole in sync if URL query parameter changes
  useEffect(() => {
    if (queryRole && ['citizen', 'staff', 'admin'].includes(queryRole.toLowerCase())) {
      setSelectedRole(queryRole.toLowerCase());
      setError('');
      setFieldErrors({});
      setPhoneError('');
      setIdTypeError('');
      setIdNumberError('');
      setSuccessMsg('');
    }
  }, [queryRole]);

  const handleRoleChange = (roleKey) => {
    setSelectedRole(roleKey);
    setError('');
    setFieldErrors({});
    setPhoneError('');
    setIdTypeError('');
    setIdNumberError('');
    setSuccessMsg('');
    navigate(`/register?role=${roleKey}`, { replace: true });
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

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    if (error) setError('');
    if (fieldErrors[name]) {
      setFieldErrors(prev => {
        const next = { ...prev };
        delete next[name];
        return next;
      });
    }

    if (name === 'confirm_password') {
      if (value && value !== formData.password) {
        setConfirmPasswordError('Passwords do not match.');
      } else {
        setConfirmPasswordError('');
      }
    }

    if (name === 'password') {
      if (formData.confirm_password && value !== formData.confirm_password) {
        setConfirmPasswordError('Passwords do not match.');
      } else {
        setConfirmPasswordError('');
      }
    }

    if (name === 'email') {
      setEmailError('');
      setEmailTypoSuggestion(null);
    }
  };

  // Citizen-specific handlers (Staff & Admin remain unchanged)
  const handleCitizenPhoneChange = (e) => {
    const raw = e.target.value;
    if (error) setError('');
    if (fieldErrors.phone) {
      setFieldErrors(prev => {
        const next = { ...prev };
        delete next.phone;
        return next;
      });
    }

    if (/[^0-9]/.test(raw)) {
      setPhoneError('Please enter a valid 10-digit mobile number.');
    } else {
      setPhoneError('');
    }

    const digitsOnly = raw.replace(/[^0-9]/g, '').slice(0, 10);
    setFormData(prev => ({ ...prev, phone: digitsOnly }));
  };

  const handleCitizenPhoneBlur = () => {
    if (!/^[0-9]{10}$/.test(formData.phone)) {
      setPhoneError('Please enter a valid 10-digit mobile number.');
    } else {
      setPhoneError('');
    }
  };

  const handleIdTypeChange = (type) => {
    setFormData(prev => ({ ...prev, id_type: type, id_number: '' }));
    setIdTypeError('');
    setIdNumberError('');
    if (error) setError('');
    if (fieldErrors.id_type || fieldErrors.id_number) {
      setFieldErrors(prev => {
        const next = { ...prev };
        delete next.id_type;
        delete next.id_number;
        return next;
      });
    }
  };

  const handleIdTypeKeyDown = (e, type) => {
    if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault();
      handleIdTypeChange(type);
    } else if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
      e.preventDefault();
      handleIdTypeChange(type === 'aadhaar' ? 'voter_id' : 'aadhaar');
    }
  };

  const handleIdNumberChange = (e) => {
    const raw = e.target.value;
    if (error) setError('');
    if (fieldErrors.id_number) {
      setFieldErrors(prev => {
        const next = { ...prev };
        delete next.id_number;
        return next;
      });
    }

    if (formData.id_type === 'aadhaar') {
      if (/[^0-9]/.test(raw)) {
        setIdNumberError('Please enter a valid 12-digit Aadhaar number (digits only).');
      } else {
        setIdNumberError('');
      }
      const digitsOnly = raw.replace(/[^0-9]/g, '').slice(0, 12);
      setFormData(prev => ({ ...prev, id_number: digitsOnly }));
    } else if (formData.id_type === 'voter_id') {
      const upper = raw.toUpperCase();
      if (/[^A-Z0-9]/.test(upper)) {
        setIdNumberError('Please enter a valid Voter ID number (3 letters followed by 7 digits, e.g. ABC1234567).');
      } else {
        setIdNumberError('');
      }
      const cleaned = upper.replace(/[^A-Z0-9]/g, '').slice(0, 10);
      setFormData(prev => ({ ...prev, id_number: cleaned }));
    }
  };

  const handleIdNumberBlur = () => {
    const value = formData.id_number.trim();
    if (formData.id_type === 'aadhaar') {
      if (!value) {
        setIdNumberError('Please enter your 12-digit Aadhaar number.');
      } else if (!/^[0-9]{12}$/.test(value)) {
        setIdNumberError('Please enter a valid 12-digit Aadhaar number.');
      } else {
        setIdNumberError('');
      }
    } else if (formData.id_type === 'voter_id') {
      const upper = value.toUpperCase();
      if (!upper) {
        setIdNumberError('Please enter your Voter ID number.');
      } else if (!/^[A-Z]{3}[0-9]{7}$/.test(upper)) {
        setIdNumberError('Please enter a valid Voter ID number (3 letters followed by 7 digits, e.g. ABC1234567).');
      } else {
        setIdNumberError('');
      }
    }
  };

  // Client-side and backend onBlur email validation with typo detection
  const handleEmailBlur = async () => {
    const raw = formData.email.trim();
    if (!raw) return;

    // 1. Whitespace check
    if (/\s/.test(raw)) {
      setEmailError('Spaces are not allowed in email address.');
      return;
    }

    // 2. Syntax structure checks
    if (!raw.includes('@')) {
      setEmailError("Missing '@' in email address.");
      return;
    }

    const parts = raw.split('@');
    if (parts.length > 2) {
      setEmailError("Email address cannot contain multiple '@' symbols.");
      return;
    }

    const [local, domain] = parts;
    if (!local) {
      setEmailError("Local part before '@' cannot be empty.");
      return;
    }
    if (!domain) {
      setEmailError("Domain name after '@' is missing.");
      return;
    }
    if (raw.includes('..')) {
      setEmailError("Email cannot contain consecutive dots ('..').");
      return;
    }
    if (domain.startsWith('.') || domain.endsWith('.')) {
      setEmailError('Domain cannot start or end with a dot.');
      return;
    }

    // 3. Typo detection for common domains
    const lowerDomain = domain.toLowerCase();
    if (EMAIL_TYPO_MAP[lowerDomain]) {
      const suggested = `${local.toLowerCase()}@${EMAIL_TYPO_MAP[lowerDomain]}`;
      setEmailTypoSuggestion(suggested);
    } else {
      setEmailTypoSuggestion(null);
    }

    // 4. Quick API check to detect uniqueness or domain rules
    try {
      const res = await api.post('/auth/validate-email', {
        email: raw,
        role: selectedRole,
        check_unique: true
      });
      const data = res.data?.data;
      if (data && !data.is_valid && data.errors?.length) {
        setEmailError(data.errors[0]);
      }
      if (data?.suggested_email) {
        setEmailTypoSuggestion(data.suggested_email);
      }
    } catch {
      // Backend validation will catch on submit if offline
    }
  };

  const handleApplyEmailSuggestion = () => {
    if (emailTypoSuggestion) {
      setFormData(prev => ({ ...prev, email: emailTypoSuggestion }));
      setEmailTypoSuggestion(null);
      setEmailError('');
    }
  };

  // Password rules validation evaluation
  const pwd = formData.password;
  const isPwdMinLength = pwd.length >= 8 && pwd.length <= 64;
  const isPwdUpper = /[A-Z]/.test(pwd);
  const isPwdLower = /[a-z]/.test(pwd);
  const isPwdDigit = /[0-9]/.test(pwd);
  const isPwdNoSpaces = pwd.length > 0 && !/\s/.test(pwd);
  const isPasswordValid = isPwdMinLength && isPwdUpper && isPwdLower && isPwdDigit && isPwdNoSpaces;

  const isConfirmMatch = formData.confirm_password.length > 0 && formData.password === formData.confirm_password;
  const isNameValid = formData.full_name.trim().length >= 2;
  const isEmailValid = formData.email.trim().length > 0 && !emailError && !/\s/.test(formData.email);
  const isAdminCodeValid = selectedRole !== 'admin' || formData.admin_setup_code.trim().length > 0;
  const isCitizenPhoneValid = selectedRole !== 'citizen' || /^[0-9]{10}$/.test(formData.phone);
  const isCitizenIdTypeValid = selectedRole !== 'citizen' || formData.id_type === 'aadhaar' || formData.id_type === 'voter_id';
  const isCitizenIdNumberValid =
    selectedRole !== 'citizen' ||
    (formData.id_type === 'aadhaar'
      ? /^[0-9]{12}$/.test(formData.id_number)
      : formData.id_type === 'voter_id'
      ? /^[A-Z]{3}[0-9]{7}$/.test(formData.id_number)
      : false);

  // Form validity for enabling submit button
  const isFormValid =
    isNameValid &&
    isEmailValid &&
    isCitizenPhoneValid &&
    isCitizenIdTypeValid &&
    isCitizenIdNumberValid &&
    isPasswordValid &&
    isConfirmMatch &&
    isAdminCodeValid;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setFieldErrors({});
    setSuccessMsg('');

    if (selectedRole === 'citizen') {
      if (!/^[0-9]{10}$/.test(formData.phone)) {
        setPhoneError('Please enter a valid 10-digit mobile number.');
        setError('Please enter a valid 10-digit mobile number.');
        return;
      }
      if (formData.id_type !== 'aadhaar' && formData.id_type !== 'voter_id') {
        setIdTypeError('Please select Aadhaar Card or Voter ID Card.');
        setError('Please select Aadhaar Card or Voter ID Card.');
        return;
      }
      if (formData.id_type === 'aadhaar') {
        if (!formData.id_number.trim()) {
          setIdNumberError('Please enter your 12-digit Aadhaar number.');
          setError('Please enter your 12-digit Aadhaar number.');
          return;
        }
        if (!/^[0-9]{12}$/.test(formData.id_number.trim())) {
          setIdNumberError('Please enter a valid 12-digit Aadhaar number.');
          setError('Please enter a valid 12-digit Aadhaar number.');
          return;
        }
      } else if (formData.id_type === 'voter_id') {
        const normalizedVoterId = formData.id_number.trim().toUpperCase();
        if (!normalizedVoterId) {
          setIdNumberError('Please enter your Voter ID number.');
          setError('Please enter your Voter ID number.');
          return;
        }
        if (!/^[A-Z]{3}[0-9]{7}$/.test(normalizedVoterId)) {
          setIdNumberError('Please enter a valid Voter ID number (3 letters followed by 7 digits, e.g. ABC1234567).');
          setError('Please enter a valid Voter ID number (3 letters followed by 7 digits, e.g. ABC1234567).');
          return;
        }
      }
    }

    if (!isPasswordValid) {
      setError('Please ensure your password meets all required security criteria.');
      return;
    }

    if (formData.password !== formData.confirm_password) {
      setError('Passwords do not match.');
      return;
    }

    if (selectedRole === 'admin' && !formData.admin_setup_code.trim()) {
      setError('Admin setup code is required to register as administrator.');
      return;
    }

    try {
      setLoading(true);

      const payload = {
        name: formData.full_name.trim(),
        full_name: formData.full_name.trim(),
        email: formData.email.trim().toLowerCase(),
        phone: formData.phone.trim(),
        password: formData.password,
        confirm_password: formData.confirm_password
      };

      if (selectedRole === 'citizen') {
        payload.id_type = formData.id_type;
        payload.id_number =
          formData.id_type === 'voter_id'
            ? formData.id_number.trim().toUpperCase()
            : formData.id_number.trim();
      } else if (selectedRole === 'staff') {
        payload.department = formData.department;
      } else if (selectedRole === 'admin') {
        payload.admin_setup_code = formData.admin_setup_code.trim();
        payload.setup_code = formData.admin_setup_code.trim();
      }

      const res = await register(payload, selectedRole);

      if (selectedRole === 'staff') {
        setSuccessMsg(res?.message || 'Request sent. The administrator must approve your account before you can sign in.');
      } else if (selectedRole === 'admin') {
        navigate('/admin/dashboard');
      } else {
        navigate('/citizen/dashboard');
      }
    } catch (err) {
      const data = err.response?.data;
      if (data?.error === 'validation_failed' && data?.fields) {
        setFieldErrors(data.fields);
        const firstErrorKey = Object.keys(data.fields)[0];
        const firstErrMsg = data.fields[firstErrorKey][0];
        setError(firstErrMsg || 'Please fix the highlighted validation errors.');
        if (data.suggested_email) {
          setEmailTypoSuggestion(data.suggested_email);
        }
      } else {
        setError(data?.message || 'Registration failed. Please verify your details.');
      }
    } finally {
      setLoading(false);
    }
  };

  const roleOptions = [
    { key: 'citizen', label: 'Citizen', icon: Users, desc: 'Public complaint reporting' },
    { key: 'staff', label: 'Staff', icon: UserCheck, desc: 'Technician & repairs (Approval needed)' },
    { key: 'admin', label: 'Admin', icon: ShieldCheck, desc: 'Municipal administrator (Setup code)' }
  ];

  const roleTitle = selectedRole === 'admin' ? 'Administrator' : selectedRole === 'staff' ? 'Staff Technician' : 'Citizen';

  return (
    <div style={{ minHeight: '80vh', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '1.5rem 1rem' }}>
      <div className="card" style={{ maxWidth: '520px', width: '100%', padding: '2rem 1.75rem', boxShadow: 'var(--shadow-lg)' }}>
        
        {/* Brand Header */}
        <div style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
          <div style={{ width: '48px', height: '48px', borderRadius: '12px', background: 'linear-gradient(135deg, #0d9488 0%, #0f172a 100%)', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', color: '#ffffff', marginBottom: '0.75rem' }}>
            <MapPin size={26} strokeWidth={2.4} />
          </div>
          <h2 style={{ fontSize: '1.5rem', color: '#0f172a', marginBottom: '0.25rem', fontWeight: 800 }}>
            Register for FixNear
          </h2>
          <p style={{ color: '#64748b', fontSize: '0.875rem' }}>
            Create your account as {roleTitle}
          </p>
        </div>

        {/* Three-Role Selector at the Top */}
        <div style={{ marginBottom: '1.5rem' }}>
          <label className="form-label" style={{ marginBottom: '0.5rem', display: 'block', fontWeight: 600, color: '#334155' }}>
            Account Role
          </label>
          <div
            role="radiogroup"
            aria-label="Account Role"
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

        {error && (
          <div style={{ backgroundColor: '#fef2f2', border: '1px solid #fecaca', color: '#b91c1c', padding: '0.75rem', borderRadius: '0.5rem', fontSize: '0.8125rem', marginBottom: '1.25rem', display: 'flex', alignItems: 'flex-start', gap: '0.5rem' }}>
            <AlertCircle size={16} style={{ marginTop: '0.125rem', flexShrink: 0 }} />
            <span>{error}</span>
          </div>
        )}

        {successMsg ? (
          <div style={{ backgroundColor: '#f0fdf4', border: '1px solid #bbf7d0', color: '#166534', padding: '1.25rem', borderRadius: '0.5rem', marginBottom: '1.5rem', textAlign: 'center' }}>
            <CheckCircle2 size={32} color="#16a34a" style={{ margin: '0 auto 0.75rem auto' }} />
            <h4 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '0.35rem' }}>Request Submitted</h4>
            <p style={{ fontSize: '0.875rem', lineHeight: 1.5, marginBottom: '1rem' }}>
              {successMsg}
            </p>
            <Link
              to="/login"
              className="btn btn-primary"
              style={{ display: 'inline-flex', padding: '0.5rem 1rem', fontSize: '0.875rem' }}
            >
              Return to Sign In
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} noValidate>
            
            {/* Full Name */}
            <div className="form-group" style={{ marginBottom: '1rem' }}>
              <label htmlFor="reg-fullname" className="form-label" style={{ fontWeight: 600, color: '#334155' }}>
                Full Name <span style={{ color: '#ef4444' }}>*</span>
              </label>
              <div style={{ position: 'relative' }}>
                <input
                  id="reg-fullname"
                  type="text"
                  name="full_name"
                  className="form-input"
                  placeholder="e.g. Ramesh Chandra"
                  value={formData.full_name}
                  onChange={handleChange}
                  required
                  autoComplete="name"
                  aria-required="true"
                  style={{ paddingLeft: '2.5rem' }}
                />
                <User size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
              </div>
              {fieldErrors.name && (
                <small style={{ color: '#b91c1c', fontSize: '0.75rem', display: 'block', marginTop: '0.25rem' }}>
                  {fieldErrors.name[0]}
                </small>
              )}
            </div>

            {/* Email Address with onBlur validation & Typo Suggestion */}
            <div className="form-group" style={{ marginBottom: '1rem' }}>
              <label htmlFor="reg-email" className="form-label" style={{ fontWeight: 600, color: '#334155' }}>
                Email Address <span style={{ color: '#ef4444' }}>*</span>
              </label>
              <div style={{ position: 'relative' }}>
                <input
                  id="reg-email"
                  type="email"
                  name="email"
                  className="form-input"
                  placeholder={
                    selectedRole === 'admin'
                      ? 'admin@fixnear.gov.in'
                      : selectedRole === 'staff'
                      ? 'staff@fixnear.gov.in'
                      : 'citizen@example.com'
                  }
                  value={formData.email}
                  onChange={handleChange}
                  onBlur={handleEmailBlur}
                  required
                  autoComplete="email"
                  aria-required="true"
                  aria-invalid={emailError || fieldErrors.email ? 'true' : 'false'}
                  style={{
                    paddingLeft: '2.5rem',
                    borderColor: emailError || fieldErrors.email ? '#fca5a5' : undefined
                  }}
                />
                <Mail size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
              </div>

              {/* Inline Email Error */}
              {(emailError || fieldErrors.email) && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: '#b91c1c', fontSize: '0.75rem', marginTop: '0.35rem' }}>
                  <AlertCircle size={14} />
                  <span>{emailError || fieldErrors.email[0]}</span>
                </div>
              )}

              {/* Typo Suggestion Banner */}
              {emailTypoSuggestion && (
                <div
                  style={{
                    marginTop: '0.5rem',
                    backgroundColor: '#f0fdfa',
                    border: '1px solid #99f6e4',
                    borderRadius: '0.5rem',
                    padding: '0.5rem 0.75rem',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: '0.5rem',
                    fontSize: '0.8125rem',
                    color: '#0f766e'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
                    <Lightbulb size={16} color="#0d9488" style={{ flexShrink: 0 }} />
                    <span>Did you mean <strong>{emailTypoSuggestion}</strong>?</span>
                  </div>
                  <button
                    type="button"
                    onClick={handleApplyEmailSuggestion}
                    className="btn btn-secondary"
                    style={{
                      fontSize: '0.75rem',
                      padding: '0.2rem 0.5rem',
                      backgroundColor: '#0d9488',
                      color: '#ffffff',
                      border: 'none',
                      borderRadius: '0.375rem',
                      cursor: 'pointer'
                    }}
                  >
                    Use suggestion
                  </button>
                </div>
              )}
            </div>

            {/* Phone Number */}
            <div className="form-group" style={{ marginBottom: '1rem' }}>
              <label htmlFor="reg-phone" className="form-label" style={{ fontWeight: 600, color: '#334155' }}>
                Phone Number{' '}
                {selectedRole === 'citizen' ? (
                  <span style={{ color: '#ef4444' }}>*</span>
                ) : (
                  <span style={{ color: '#94a3b8', fontSize: '0.75rem', fontWeight: 400 }}>(Optional for recovery)</span>
                )}
              </label>
              <div style={{ position: 'relative' }}>
                <input
                  id="reg-phone"
                  type="tel"
                  name="phone"
                  className="form-input"
                  placeholder={selectedRole === 'citizen' ? 'Enter 10-digit mobile number' : '+91 98765 43210'}
                  value={formData.phone}
                  onChange={selectedRole === 'citizen' ? handleCitizenPhoneChange : handleChange}
                  onBlur={selectedRole === 'citizen' ? handleCitizenPhoneBlur : undefined}
                  maxLength={selectedRole === 'citizen' ? 10 : undefined}
                  inputMode={selectedRole === 'citizen' ? 'numeric' : undefined}
                  required={selectedRole === 'citizen'}
                  aria-required={selectedRole === 'citizen' ? 'true' : undefined}
                  aria-invalid={selectedRole === 'citizen' && (phoneError || fieldErrors.phone) ? 'true' : 'false'}
                  autoComplete="tel"
                  style={{
                    paddingLeft: '2.5rem',
                    borderColor: selectedRole === 'citizen' && (phoneError || fieldErrors.phone) ? '#fca5a5' : undefined
                  }}
                />
                <Phone size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
              </div>
              {((selectedRole === 'citizen' && phoneError) || fieldErrors.phone) && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: '#b91c1c', fontSize: '0.75rem', marginTop: '0.35rem' }}>
                  <AlertCircle size={14} />
                  <span>{(selectedRole === 'citizen' && phoneError) || fieldErrors.phone[0]}</span>
                </div>
              )}
            </div>

            {/* Identity Verification strictly for Citizen */}
            {selectedRole === 'citizen' && (
              <>
                <div className="form-group" style={{ marginBottom: formData.id_type ? '1rem' : '1rem' }}>
                  <label className="form-label" style={{ fontWeight: 600, color: '#334155', marginBottom: '0.5rem' }}>
                    Identity Verification <span style={{ color: '#ef4444' }}>*</span>
                  </label>
                  <div
                    role="radiogroup"
                    aria-label="Identity Verification"
                    aria-required="true"
                    style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(2, 1fr)',
                      gap: '0.5rem'
                    }}
                  >
                    {[
                      { key: 'aadhaar', label: 'Aadhaar Card', icon: CreditCard },
                      { key: 'voter_id', label: 'Voter ID Card', icon: FileText }
                    ].map((opt) => {
                      const IconComponent = opt.icon;
                      const isSelected = formData.id_type === opt.key;
                      return (
                        <div
                          key={opt.key}
                          id={`reg-id-option-${opt.key}`}
                          role="radio"
                          aria-checked={isSelected}
                          tabIndex={0}
                          onClick={() => handleIdTypeChange(opt.key)}
                          onKeyDown={(e) => handleIdTypeKeyDown(e, opt.key)}
                          style={{
                            padding: '0.75rem 0.5rem',
                            borderRadius: '0.5rem',
                            border: isSelected ? '2px solid #0d9488' : '1px solid #e2e8f0',
                            backgroundColor: isSelected ? '#f0fdfa' : '#ffffff',
                            color: isSelected ? '#0f766e' : '#64748b',
                            boxShadow: isSelected ? '0 0 0 1px #0d9488, 0 1px 3px rgba(13, 148, 136, 0.15)' : 'none',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            gap: '0.45rem',
                            transition: 'all 0.15s ease',
                            outline: 'none',
                            textAlign: 'center'
                          }}
                        >
                          <IconComponent
                            size={18}
                            color={isSelected ? '#0d9488' : '#94a3b8'}
                            strokeWidth={isSelected ? 2.4 : 2}
                          />
                          <span style={{ fontSize: '0.8125rem', fontWeight: isSelected ? 700 : 500 }}>
                            {opt.label}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                  {(idTypeError || fieldErrors.id_type) && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: '#b91c1c', fontSize: '0.75rem', marginTop: '0.35rem' }}>
                      <AlertCircle size={14} />
                      <span>{idTypeError || fieldErrors.id_type[0]}</span>
                    </div>
                  )}
                  <small style={{ color: '#64748b', fontSize: '0.72rem', display: 'block', marginTop: '0.35rem' }}>
                    Format validation only. Full ID numbers are not stored in plain text or exposed.
                  </small>
                </div>

                {/* Dynamic ID Number Input Field — rendered ONLY after selection */}
                {formData.id_type && (
                  <div className="form-group" style={{ marginBottom: '1rem' }}>
                    <label htmlFor="reg-id-number" className="form-label" style={{ fontWeight: 600, color: '#334155' }}>
                      {formData.id_type === 'aadhaar' ? 'Aadhaar Number' : 'Voter ID Number'}{' '}
                      <span style={{ color: '#ef4444' }}>*</span>
                    </label>
                    <div style={{ position: 'relative' }}>
                      <input
                        key={formData.id_type}
                        id="reg-id-number"
                        type="text"
                        name="id_number"
                        className="form-input"
                        placeholder={
                          formData.id_type === 'aadhaar'
                            ? 'Enter 12-digit Aadhaar number'
                            : 'Enter Voter ID number'
                        }
                        value={formData.id_number}
                        onChange={handleIdNumberChange}
                        onBlur={handleIdNumberBlur}
                        maxLength={formData.id_type === 'aadhaar' ? 12 : 10}
                        inputMode={formData.id_type === 'aadhaar' ? 'numeric' : 'text'}
                        required
                        aria-required="true"
                        aria-invalid={idNumberError || fieldErrors.id_number ? 'true' : 'false'}
                        autoComplete="off"
                        style={{
                          paddingLeft: '2.5rem',
                          textTransform: formData.id_type === 'voter_id' ? 'uppercase' : 'none',
                          borderColor: idNumberError || fieldErrors.id_number ? '#fca5a5' : undefined
                        }}
                      />
                      {formData.id_type === 'aadhaar' ? (
                        <CreditCard size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
                      ) : (
                        <FileText size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
                      )}
                    </div>
                    {formData.id_type === 'voter_id' && !idNumberError && !fieldErrors.id_number && (
                      <small style={{ color: '#64748b', fontSize: '0.72rem', display: 'block', marginTop: '0.25rem' }}>
                        Format: 3 English letters followed by 7 digits (e.g. ABC1234567)
                      </small>
                    )}
                    {(idNumberError || fieldErrors.id_number) && (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: '#b91c1c', fontSize: '0.75rem', marginTop: '0.35rem' }}>
                        <AlertCircle size={14} />
                        <span>{idNumberError || fieldErrors.id_number[0]}</span>
                      </div>
                    )}
                  </div>
                )}
              </>
            )}

            {/* Department field strictly for Staff */}
            {selectedRole === 'staff' && (
              <div className="form-group" style={{ marginBottom: '1rem' }}>
                <label htmlFor="reg-dept" className="form-label" style={{ fontWeight: 600, color: '#334155' }}>
                  Department / Problem Category <span style={{ color: '#ef4444' }}>*</span>
                </label>
                <div style={{ position: 'relative' }}>
                  <select
                    id="reg-dept"
                    name="department"
                    className="form-input"
                    value={formData.department}
                    onChange={handleChange}
                    style={{ paddingLeft: '2.5rem' }}
                  >
                    <option value="Roads & Streetlights">Roads & Streetlights</option>
                    <option value="Sanitation & Garbage">Sanitation & Garbage</option>
                    <option value="Water & Drainage">Water & Drainage</option>
                    <option value="Public Facilities">Public Facilities</option>
                  </select>
                  <Briefcase size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
                </div>
              </div>
            )}

            {/* Admin Setup Code strictly for Admin */}
            {selectedRole === 'admin' && (
              <div className="form-group" style={{ marginBottom: '1rem' }}>
                <label htmlFor="reg-setupcode" className="form-label" style={{ fontWeight: 600, color: '#334155' }}>
                  Administrator Setup Code <span style={{ color: '#ef4444' }}>*</span>
                </label>
                <div style={{ position: 'relative' }}>
                  <input
                    id="reg-setupcode"
                    type="password"
                    name="admin_setup_code"
                    className="form-input"
                    placeholder="Enter confidential setup code"
                    value={formData.admin_setup_code}
                    onChange={handleChange}
                    required
                    style={{ paddingLeft: '2.5rem' }}
                  />
                  <Key size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
                </div>
                <small style={{ color: '#64748b', fontSize: '0.75rem', marginTop: '0.25rem', display: 'block' }}>
                  Security setup key configured in backend environment.
                </small>
              </div>
            )}

            {/* Password Field with Show/Hide toggle, live checklist & strength bar */}
            <PasswordField
              id="reg-password"
              name="password"
              label="Password"
              value={formData.password}
              onChange={handleChange}
              error={fieldErrors.password ? fieldErrors.password[0] : ''}
              required={true}
              showChecklist={true}
            />

            {/* Confirm Password */}
            <div className="form-group" style={{ marginBottom: '1.25rem' }}>
              <label htmlFor="reg-confirm-password" className="form-label" style={{ fontWeight: 600, color: '#334155' }}>
                Confirm Password <span style={{ color: '#ef4444' }}>*</span>
              </label>
              <div style={{ position: 'relative' }}>
                <input
                  id="reg-confirm-password"
                  type="password"
                  name="confirm_password"
                  className="form-input"
                  placeholder="Re-enter password"
                  value={formData.confirm_password}
                  onChange={handleChange}
                  required
                  autoComplete="new-password"
                  aria-invalid={confirmPasswordError || fieldErrors.confirm_password ? 'true' : 'false'}
                  style={{
                    paddingLeft: '2.5rem',
                    borderColor: confirmPasswordError || fieldErrors.confirm_password ? '#fca5a5' : isConfirmMatch ? '#a7f3d0' : undefined
                  }}
                />
                <Lock size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
                {isConfirmMatch && (
                  <Check size={18} color="#10b981" style={{ position: 'absolute', right: '0.75rem', top: '50%', transform: 'translateY(-50%)' }} />
                )}
              </div>
              {(confirmPasswordError || fieldErrors.confirm_password) && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: '#b91c1c', fontSize: '0.75rem', marginTop: '0.35rem' }}>
                  <AlertCircle size={14} />
                  <span>{confirmPasswordError || fieldErrors.confirm_password[0]}</span>
                </div>
              )}
            </div>

            {selectedRole === 'staff' && (
              <div style={{ backgroundColor: '#fffbeb', border: '1px solid #fde68a', color: '#92400e', padding: '0.75rem', borderRadius: '0.5rem', fontSize: '0.75rem', marginBottom: '1.25rem', lineHeight: 1.4 }}>
                <strong>Staff Notice:</strong> Technician accounts are submitted in a pending state and must be approved by an administrator before access is granted.
              </div>
            )}

            {selectedRole === 'admin' && (
              <div style={{ backgroundColor: '#fdf2f8', border: '1px solid #fbcfe8', color: '#9d174d', padding: '0.75rem', borderRadius: '0.5rem', fontSize: '0.75rem', marginBottom: '1.25rem', lineHeight: 1.4 }}>
                <strong>Admin Notice:</strong> Restricted to authorized personnel. Attempts are logged and rate-limited.
              </div>
            )}

            {/* Submit Button - disabled until valid */}
            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading || !isFormValid}
              style={{
                width: '100%',
                padding: '0.75rem',
                fontSize: '0.9375rem',
                fontWeight: 600,
                opacity: (!isFormValid || loading) ? 0.6 : 1,
                cursor: (!isFormValid || loading) ? 'not-allowed' : 'pointer'
              }}
            >
              {loading
                ? 'Processing Registration...'
                : selectedRole === 'staff'
                ? 'Submit Staff Application'
                : `Register as ${selectedRole.charAt(0).toUpperCase() + selectedRole.slice(1)}`}
              {!loading && <ArrowRight size={16} />}
            </button>
          </form>
        )}

        {/* Link back to Sign In */}
        <div style={{ marginTop: '1.5rem', textAlign: 'center', fontSize: '0.875rem', color: '#64748b' }}>
          Already have an account?{' '}
          <Link to={`/login`} style={{ color: '#0d9488', fontWeight: 600, textDecoration: 'none' }}>
            Sign In
          </Link>
        </div>

      </div>
    </div>
  );
};

export default RegisterPage;
