import React, { useState } from 'react';
import { Lock, Eye, EyeOff, Check, X, ShieldAlert } from 'lucide-react';

export const PasswordField = ({
  id = 'password',
  name = 'password',
  value = '',
  onChange,
  onBlur,
  placeholder = 'Create a secure password',
  label = 'Password',
  required = true,
  disabled = false,
  error = '',
  showChecklist = true,
  autoComplete = 'new-password'
}) => {
  const [showPassword, setShowPassword] = useState(false);
  const [isFocused, setIsFocused] = useState(false);

  // Validation criteria
  const hasMinLength = value.length >= 8 && value.length <= 64;
  const hasUpper = /[A-Z]/.test(value);
  const hasLower = /[a-z]/.test(value);
  const hasDigit = /[0-9]/.test(value);
  const hasNoSpaces = value.length > 0 && !/\s/.test(value);
  const hasSpecial = /[!@#$%^&*(),.?":{}|<>\-_=+/\\~`]/.test(value);

  // Core rules required to pass
  const coreRules = [
    { key: 'len', label: '8 to 64 characters', passed: hasMinLength },
    { key: 'upper', label: 'At least one capital letter (A-Z)', passed: hasUpper },
    { key: 'lower', label: 'At least one small letter (a-z)', passed: hasLower },
    { key: 'digit', label: 'At least one number (0-9)', passed: hasDigit },
    { key: 'spaces', label: 'No spaces allowed', passed: hasNoSpaces }
  ];

  const passedCount = coreRules.filter(r => r.passed).length;

  // Strength score: 0 to 4
  let strengthLabel = 'Too Weak';
  let strengthColor = '#ef4444'; // Red
  let strengthPercent = 20;

  if (passedCount === 5) {
    if (hasSpecial) {
      strengthLabel = 'Strong (Bonus Special Character)';
      strengthColor = '#0d9488'; // Civic Teal
      strengthPercent = 100;
    } else {
      strengthLabel = 'Good (Recommended: Add special symbol)';
      strengthColor = '#14b8a6'; // Light Teal
      strengthPercent = 80;
    }
  } else if (passedCount >= 3) {
    strengthLabel = 'Fair';
    strengthColor = '#f59e0b'; // Amber
    strengthPercent = 50;
  } else if (value.length > 0) {
    strengthLabel = 'Weak';
    strengthColor = '#ef4444'; // Red
    strengthPercent = 25;
  } else {
    strengthLabel = 'Required';
    strengthColor = '#cbd5e1';
    strengthPercent = 0;
  }

  return (
    <div className="form-group" style={{ marginBottom: '1.25rem' }}>
      {label && (
        <label
          htmlFor={id}
          className="form-label"
          style={{ display: 'block', marginBottom: '0.375rem', fontWeight: 600, color: '#334155', fontSize: '0.875rem' }}
        >
          {label} {required && <span style={{ color: '#ef4444' }}>*</span>}
        </label>
      )}

      {/* Input container */}
      <div style={{ position: 'relative' }}>
        <input
          id={id}
          name={name}
          type={showPassword ? 'text' : 'password'}
          className="form-input"
          placeholder={placeholder}
          value={value}
          onChange={onChange}
          onFocus={() => setIsFocused(true)}
          onBlur={(e) => {
            setIsFocused(false);
            if (onBlur) onBlur(e);
          }}
          required={required}
          disabled={disabled}
          autoComplete={autoComplete}
          aria-invalid={error || (value && passedCount < 5) ? 'true' : 'false'}
          aria-describedby={`${id}-criteria`}
          style={{
            paddingLeft: '2.5rem',
            paddingRight: '2.75rem',
            width: '100%',
            borderColor: error ? '#fca5a5' : isFocused ? '#0d9488' : '#cbd5e1',
            boxShadow: isFocused ? '0 0 0 3px rgba(13, 148, 136, 0.15)' : 'none'
          }}
        />

        {/* Lock Icon */}
        <Lock
          size={16}
          aria-hidden="true"
          style={{
            position: 'absolute',
            left: '0.875rem',
            top: '50%',
            transform: 'translateY(-50%)',
            color: '#94a3b8',
            pointerEvents: 'none'
          }}
        />

        {/* Show/Hide Password Toggle Button */}
        <button
          type="button"
          onClick={() => setShowPassword(prev => !prev)}
          tabIndex={0}
          aria-label={showPassword ? 'Hide password' : 'Show password'}
          style={{
            position: 'absolute',
            right: '0.5rem',
            top: '50%',
            transform: 'translateY(-50%)',
            background: 'none',
            border: 'none',
            color: '#64748b',
            cursor: 'pointer',
            padding: '0.375rem',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            borderRadius: '0.375rem',
            outline: 'none'
          }}
        >
          {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
        </button>
      </div>

      {/* Strength indicator bar */}
      {value.length > 0 && (
        <div style={{ marginTop: '0.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.75rem', marginBottom: '0.25rem' }}>
            <span style={{ color: '#64748b' }}>Password Strength:</span>
            <span style={{ fontWeight: 700, color: strengthColor }}>{strengthLabel}</span>
          </div>
          <div style={{ height: '5px', backgroundColor: '#e2e8f0', borderRadius: '9999px', overflow: 'hidden' }}>
            <div
              style={{
                width: `${strengthPercent}%`,
                height: '100%',
                backgroundColor: strengthColor,
                transition: 'width 0.25s ease, background-color 0.25s ease'
              }}
            />
          </div>
        </div>
      )}

      {/* Live Requirement Checklist */}
      {showChecklist && (value.length > 0 || isFocused) && (
        <div
          id={`${id}-criteria`}
          style={{
            marginTop: '0.75rem',
            padding: '0.75rem',
            backgroundColor: '#f8fafc',
            borderRadius: '0.5rem',
            border: '1px solid #e2e8f0',
            fontSize: '0.75rem'
          }}
        >
          <div style={{ fontWeight: 600, color: '#334155', marginBottom: '0.375rem' }}>
            Password Requirements:
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '0.35rem' }}>
            {coreRules.map((rule) => (
              <div
                key={rule.key}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.375rem',
                  color: rule.passed ? '#0f766e' : '#64748b',
                  fontWeight: rule.passed ? 600 : 400
                }}
              >
                {rule.passed ? (
                  <Check size={14} color="#0d9488" strokeWidth={2.5} style={{ flexShrink: 0 }} />
                ) : (
                  <span
                    style={{
                      width: '12px',
                      height: '12px',
                      borderRadius: '50%',
                      border: '1.5px solid #cbd5e1',
                      display: 'inline-block',
                      flexShrink: 0
                    }}
                  />
                )}
                <span>{rule.label}</span>
              </div>
            ))}
          </div>

          <div style={{ marginTop: '0.5rem', paddingTop: '0.5rem', borderTop: '1px dashed #e2e8f0', display: 'flex', alignItems: 'center', gap: '0.375rem', color: hasSpecial ? '#0f766e' : '#94a3b8', fontSize: '0.6875rem' }}>
            {hasSpecial ? (
              <Check size={12} color="#0d9488" strokeWidth={2.5} />
            ) : (
              <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#cbd5e1', display: 'inline-block' }} />
            )}
            <span>Special character recommended (!@#$%^&*) for maximum security</span>
          </div>
        </div>
      )}

      {/* Field error if provided */}
      {error && (
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: '#b91c1c', fontSize: '0.75rem', marginTop: '0.375rem' }}>
          <ShieldAlert size={14} />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
};

export default PasswordField;

