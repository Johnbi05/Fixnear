import React, { useState, useEffect } from 'react';
import { useLocation, Link } from 'react-router-dom';
import api from '../services/api';
import {
  Search,
  MapPin,
  Calendar,
  CheckCircle2,
  AlertCircle,
  Clock,
  Shield,
  HelpCircle,
  Phone,
  Tag,
  ArrowRight,
  X,
  Check
} from 'lucide-react';
import StatusBadge from '../components/StatusBadge';

// Step mapping from internal status to plain words
const WORKFLOW_STEPS = [
  { key: 'Reported', label: 'Received', desc: 'Complaint logged into municipal system' },
  { key: 'Verified', label: 'Checked', desc: 'Reviewed and confirmed by municipal team' },
  { key: 'Assigned', label: 'Given to a worker', desc: 'Assigned to field technician for action' },
  { key: 'In Progress', label: 'Work started', desc: 'On-site repair and maintenance in progress' },
  { key: 'Resolved', label: 'Fixed', desc: 'Repair work finished on site' },
  { key: 'Closed', label: 'Closed', desc: 'Final check passed and issue closed' }
];

const STATUS_ORDER = ['Reported', 'Verified', 'Assigned', 'In Progress', 'Resolved', 'Closed'];

export const PublicTrackerPage = () => {
  const location = useLocation();
  const searchParams = new URLSearchParams(location.search);
  const initialCode = searchParams.get('code') || '';

  const [code, setCode] = useState(initialCode);
  const [complaint, setComplaint] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [searched, setSearched] = useState(false);

  // Modals for help lines
  const [showWhereIsMyCode, setShowWhereIsMyCode] = useState(false);
  const [showForgotCodeModal, setShowForgotCodeModal] = useState(false);
  const [forgotPhone, setForgotPhone] = useState('');
  const [forgotLoading, setForgotLoading] = useState(false);
  const [forgotError, setForgotError] = useState('');
  const [forgotResults, setForgotResults] = useState(null);

  const handleTrack = async (searchCode) => {
    const target = (searchCode !== undefined ? searchCode : code).trim();

    // 1. Empty input validation
    if (!target) {
      setError('Please type your complaint code');
      setComplaint(null);
      setHistory([]);
      return;
    }

    try {
      setLoading(true);
      setError('');
      setSearched(true);

      // Call public endpoint with 10s timeout and isPublic flag
      const res = await api.get(`/complaints/track/${encodeURIComponent(target)}`, {
        timeout: 10000,
        isPublic: true
      });

      const responseData = res.data?.data || {};
      const foundComplaint = responseData.complaint || responseData;
      const foundHistory = responseData.timeline || responseData.history || [];

      if (!foundComplaint || !foundComplaint.complaint_code) {
        throw new Error('Complaint not found');
      }

      setComplaint(foundComplaint);
      setHistory(foundHistory);
    } catch (err) {
      setComplaint(null);
      setHistory([]);

      if (!err.response || err.code === 'ECONNABORTED' || err.message?.toLowerCase().includes('timeout')) {
        // Server unreachable or request timeout
        setError('Something went wrong. Please try again.');
      } else if (err.response.status === 404) {
        // 404 Not found
        setError('We could not find this code. Check it and try again.');
      } else if (err.response.status === 429) {
        // 429 Rate limited
        setError(err.response.data?.message || 'Rate limit exceeded. Please wait a minute before searching again.');
      } else {
        setError(err.response.data?.message || 'Something went wrong. Please try again.');
      }
    } finally {
      // Guarantee loading state is always reset
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialCode) {
      handleTrack(initialCode);
    }
  }, [initialCode]);

  const handleSubmit = (e) => {
    e.preventDefault();
    handleTrack();
  };

  // Find complaint codes by phone number
  const handleForgotLookup = async (e) => {
    e.preventDefault();
    const cleanPhone = forgotPhone.replace(/\D/g, '');
    if (!cleanPhone || cleanPhone.length < 10) {
      setForgotError('Please enter a valid 10-digit mobile number.');
      return;
    }

    try {
      setForgotLoading(true);
      setForgotError('');
      setForgotResults(null);

      const res = await api.post('/complaints/public/forgot-code', { phone: cleanPhone }, {
        timeout: 10000,
        isPublic: true
      });

      const data = res.data?.data || {};
      setForgotResults(data);
    } catch (err) {
      setForgotError(err.response?.data?.message || 'Something went wrong. Please try again.');
    } finally {
      setForgotLoading(false);
    }
  };

  // Map history changed_at dates by status
  const dateByStatus = {};
  if (complaint && complaint.created_at) {
    dateByStatus['Reported'] = complaint.created_at;
  }
  history.forEach(item => {
    const st = item.to_status || item.status;
    if (st && (item.date || item.changed_at || item.created_at)) {
      dateByStatus[st] = item.date || item.changed_at || item.created_at;
    }
  });

  const currentStatusIndex = complaint ? STATUS_ORDER.indexOf(complaint.status) : -1;

  return (
    <div className="container" style={{ maxWidth: '880px', paddingTop: '2.5rem', paddingBottom: '4rem', paddingLeft: '1rem', paddingRight: '1rem' }}>
      
      {/* Header */}
      <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', backgroundColor: '#ccfbf1', color: '#0f766e', padding: '0.3rem 0.85rem', borderRadius: '9999px', fontSize: '0.8125rem', fontWeight: 700, marginBottom: '0.75rem' }}>
          <Shield size={15} />
          <span>Check your complaint status</span>
        </div>
        <h1 style={{ fontSize: '2.25rem', color: '#0f172a', marginBottom: '0.5rem', fontWeight: 800 }}>
          Track Your Complaint
        </h1>
        <p style={{ color: '#64748b', fontSize: '1rem', maxWidth: '580px', margin: '0 auto', lineHeight: 1.5 }}>
          Type the code you got when you reported the problem. You will see where your complaint is now.
        </p>

        {/* Search Input Form */}
        <form
          onSubmit={handleSubmit}
          style={{
            maxWidth: '560px',
            margin: '1.75rem auto 0 auto',
            display: 'flex',
            flexWrap: 'wrap',
            gap: '0.5rem',
            backgroundColor: '#ffffff',
            padding: '0.5rem',
            borderRadius: '0.75rem',
            boxShadow: 'var(--shadow-md)',
            border: '1px solid #e2e8f0'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', paddingLeft: '0.75rem', color: '#64748b' }}>
            <Search size={20} />
          </div>
          <input
            type="text"
            placeholder="Example: FN-2026-00001"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            style={{
              flex: '1 1 220px',
              border: 'none',
              outline: 'none',
              fontSize: '1rem',
              color: '#0f172a',
              fontWeight: 500,
              padding: '0.5rem'
            }}
          />
          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading}
            style={{ padding: '0.625rem 1.5rem', fontSize: '0.9375rem', fontWeight: 600, flexShrink: 0 }}
          >
            {loading ? 'Checking Status...' : 'Check Status'}
          </button>
        </form>

        {/* 4 Short Help Lines Under Search Box */}
        <div
          style={{
            maxWidth: '680px',
            margin: '1.25rem auto 0 auto',
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'center',
            alignItems: 'center',
            gap: '0.75rem 1.5rem',
            fontSize: '0.8125rem'
          }}
        >
          {/* 1. Where is my code? */}
          <button
            type="button"
            onClick={() => setShowWhereIsMyCode(true)}
            style={{
              background: 'none',
              border: 'none',
              color: '#0d9488',
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.35rem',
              fontWeight: 600,
              padding: '0.2rem 0.4rem',
              textDecoration: 'underline'
            }}
          >
            <HelpCircle size={14} />
            Where is my code?
          </button>

          {/* 2. Lost your code? */}
          <button
            type="button"
            onClick={() => {
              setShowForgotCodeModal(true);
              setForgotResults(null);
              setForgotError('');
            }}
            style={{
              background: 'none',
              border: 'none',
              color: '#0d9488',
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.35rem',
              fontWeight: 600,
              padding: '0.2rem 0.4rem',
              textDecoration: 'underline'
            }}
          >
            <Phone size={14} />
            Lost your code?
          </button>

          {/* 3. Not reported yet? */}
          <Link
            to="/report"
            style={{
              color: '#0d9488',
              textDecoration: 'none',
              fontWeight: 600,
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.35rem'
            }}
          >
            <span>Not reported yet? <strong>Report an Issue</strong></span>
          </Link>

          {/* 4. Check if problem already reported */}
          <Link
            to="/issues"
            style={{
              color: '#475569',
              textDecoration: 'none',
              fontWeight: 500,
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.35rem'
            }}
          >
            Check if your problem is already reported
          </Link>
        </div>

        {/* Try an example: exactly two codes FN-2026-00001 and FN-2026-00002 */}
        <div style={{ marginTop: '1.25rem', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.8125rem', color: '#64748b' }}>Try an example:</span>
          {['FN-2026-00001', 'FN-2026-00002'].map((sampleCode) => (
            <button
              key={sampleCode}
              type="button"
              onClick={() => {
                setCode(sampleCode);
                handleTrack(sampleCode);
              }}
              className="btn btn-secondary"
              style={{
                fontSize: '0.75rem',
                padding: '0.25rem 0.65rem',
                backgroundColor: '#f1f5f9',
                color: '#0f766e',
                border: '1px solid #cbd5e1',
                borderRadius: '0.375rem',
                cursor: 'pointer',
                fontWeight: 600
              }}
            >
              {sampleCode}
            </button>
          ))}
        </div>
      </div>

      {/* Error state */}
      {error && (
        <div
          className="card"
          style={{
            padding: '1.75rem',
            textAlign: 'center',
            backgroundColor: '#fef2f2',
            border: '1px solid #fecaca',
            color: '#b91c1c',
            marginBottom: '2rem',
            borderRadius: '0.75rem'
          }}
        >
          <AlertCircle size={32} style={{ margin: '0 auto 0.5rem auto' }} />
          <h3 style={{ fontSize: '1.125rem', fontWeight: 700, marginBottom: '0.25rem' }}>{error}</h3>
          <p style={{ fontSize: '0.875rem', color: '#7f1d1d' }}>
            Check the code and try again, or use "Lost your code?" above to find your complaint by phone number.
          </p>
        </div>
      )}

      {/* Results View */}
      {complaint && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.75rem' }}>
          
          {/* Complaint Header Card */}
          <div className="card" style={{ padding: '1.75rem', borderRadius: '0.75rem', backgroundColor: '#ffffff', border: '1px solid #e2e8f0', boxShadow: 'var(--shadow-sm)' }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '0.75rem', marginBottom: '1rem' }}>
              <div>
                <span style={{ fontSize: '1.375rem', fontWeight: 800, color: '#0d9488' }}>
                  {complaint.complaint_code}
                </span>
                <span style={{ marginLeft: '0.75rem', fontSize: '0.8125rem', color: '#64748b' }}>
                  Category: <strong style={{ color: '#0f172a' }}>{complaint.category_name || complaint.category}</strong>
                </span>
              </div>
              <StatusBadge status={complaint.status} />
            </div>

            <h2 style={{ fontSize: '1.25rem', color: '#0f172a', marginBottom: '0.75rem', fontWeight: 700 }}>
              {complaint.title}
            </h2>

            <p style={{ color: '#334155', fontSize: '0.9375rem', lineHeight: 1.6, marginBottom: '1.25rem' }}>
              {complaint.description}
            </p>

            {/* Public safe location & date details */}
            <div style={{ backgroundColor: '#f8fafc', padding: '1rem', borderRadius: '0.5rem', border: '1px solid #e2e8f0', display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: '1rem', fontSize: '0.875rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
                <MapPin size={16} color="#0d9488" />
                <span style={{ color: '#64748b' }}>Area: </span>
                <strong style={{ color: '#0f172a' }}>{complaint.location_text || complaint.address || complaint.location || 'Municipal Area'}</strong>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
                <Calendar size={16} color="#0d9488" />
                <span style={{ color: '#64748b' }}>Reported on: </span>
                <strong style={{ color: '#0f172a' }}>
                  {complaint.created_at ? new Date(complaint.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : 'Recently'}
                </strong>
              </div>
            </div>

            {/* Public Resolution Details if present */}
            {complaint.resolution_remarks && (
              <div style={{ marginTop: '1.25rem', backgroundColor: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: '0.5rem', padding: '1rem', color: '#166534' }}>
                <div style={{ fontWeight: 700, fontSize: '0.875rem', marginBottom: '0.25rem' }}>Resolution Action:</div>
                <p style={{ fontSize: '0.875rem', margin: 0 }}>{complaint.resolution_remarks}</p>
              </div>
            )}
          </div>

          {/* Stepped Progress with Simple Words and Ticks */}
          <div className="card" style={{ padding: '1.75rem', borderRadius: '0.75rem', backgroundColor: '#ffffff', border: '1px solid #e2e8f0', boxShadow: 'var(--shadow-sm)' }}>
            <h3 style={{ fontSize: '1.125rem', fontWeight: 700, color: '#0f172a', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Clock size={18} color="#0d9488" />
              <span>Progress Steps</span>
            </h3>

            {/* Stepper Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: '1rem' }}>
              {WORKFLOW_STEPS.map((step, idx) => {
                const isPassed = currentStatusIndex >= idx;
                const isCurrent = currentStatusIndex === idx;
                const stepDate = dateByStatus[step.key];

                return (
                  <div
                    key={step.key}
                    style={{
                      padding: '1rem 0.75rem',
                      borderRadius: '0.5rem',
                      border: isCurrent ? '2px solid #0d9488' : isPassed ? '1px solid #a7f3d0' : '1px solid #e2e8f0',
                      backgroundColor: isCurrent ? '#f0fdfa' : isPassed ? '#f8fafc' : '#ffffff',
                      textAlign: 'center',
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      position: 'relative'
                    }}
                  >
                    {/* Tick Icon Container */}
                    <div
                      style={{
                        width: '32px',
                        height: '32px',
                        borderRadius: '50%',
                        backgroundColor: isPassed ? '#0d9488' : '#f1f5f9',
                        color: isPassed ? '#ffffff' : '#94a3b8',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        marginBottom: '0.5rem',
                        boxShadow: isCurrent ? '0 0 0 4px rgba(13, 148, 136, 0.2)' : 'none'
                      }}
                    >
                      {isPassed ? (
                        <Check size={18} strokeWidth={3} />
                      ) : (
                        <span style={{ fontSize: '0.75rem', fontWeight: 700 }}>{idx + 1}</span>
                      )}
                    </div>

                    {/* Step Name */}
                    <div
                      style={{
                        fontSize: '0.875rem',
                        fontWeight: isCurrent ? 800 : isPassed ? 700 : 500,
                        color: isCurrent ? '#0d9488' : isPassed ? '#0f172a' : '#64748b',
                        marginBottom: '0.25rem'
                      }}
                    >
                      {step.label}
                    </div>

                    {/* Short Description */}
                    <div style={{ fontSize: '0.6875rem', color: '#64748b', lineHeight: 1.3, marginBottom: '0.5rem' }}>
                      {step.desc}
                    </div>

                    {/* Step Date */}
                    {stepDate && (
                      <div
                        style={{
                          marginTop: 'auto',
                          fontSize: '0.6875rem',
                          fontWeight: 600,
                          color: '#0f766e',
                          backgroundColor: '#ccfbf1',
                          padding: '0.15rem 0.4rem',
                          borderRadius: '0.25rem'
                        }}
                      >
                        {new Date(stepDate).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

        </div>
      )}

      {/* Modal 1: Where is my code? */}
      {showWhereIsMyCode && (
        <div
          role="dialog"
          aria-modal="true"
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.6)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 999,
            padding: '1rem'
          }}
        >
          <div
            className="card"
            style={{
              maxWidth: '480px',
              width: '100%',
              padding: '1.75rem',
              backgroundColor: '#ffffff',
              borderRadius: '0.75rem',
              boxShadow: 'var(--shadow-xl)',
              position: 'relative'
            }}
          >
            <button
              type="button"
              onClick={() => setShowWhereIsMyCode(false)}
              aria-label="Close"
              style={{
                position: 'absolute',
                right: '1rem',
                top: '1rem',
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                color: '#64748b'
              }}
            >
              <X size={20} />
            </button>

            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem', color: '#0d9488' }}>
              <HelpCircle size={22} />
              <h3 style={{ fontSize: '1.25rem', fontWeight: 700, color: '#0f172a', margin: 0 }}>
                Where is my code?
              </h3>
            </div>

            <p style={{ fontSize: '0.9375rem', color: '#334155', lineHeight: 1.6, marginBottom: '1rem' }}>
              Your complaint code is a unique tracking reference (like <strong>FN-2026-00001</strong>) created when you report an issue. You can find it:
            </p>

            <ul style={{ paddingLeft: '1.25rem', fontSize: '0.875rem', color: '#475569', lineHeight: 1.6, marginBottom: '1.5rem' }}>
              <li><strong>On Screen:</strong> Shown immediately after you click Submit on the report form.</li>
              <li><strong>In My Complaints:</strong> Log into your citizen account to view all complaints you filed.</li>
              <li><strong>In Notifications:</strong> Listed in the notification alert sent upon registration.</li>
            </ul>

            <button
              type="button"
              onClick={() => setShowWhereIsMyCode(false)}
              className="btn btn-primary"
              style={{ width: '100%', padding: '0.625rem' }}
            >
              Got it
            </button>
          </div>
        </div>
      )}

      {/* Modal 2: Lost your code? (Forgot my code lookup) */}
      {showForgotCodeModal && (
        <div
          role="dialog"
          aria-modal="true"
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.6)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 999,
            padding: '1rem'
          }}
        >
          <div
            className="card"
            style={{
              maxWidth: '520px',
              width: '100%',
              maxHeight: '90vh',
              overflowY: 'auto',
              padding: '1.75rem',
              backgroundColor: '#ffffff',
              borderRadius: '0.75rem',
              boxShadow: 'var(--shadow-xl)',
              position: 'relative'
            }}
          >
            <button
              type="button"
              onClick={() => setShowForgotCodeModal(false)}
              aria-label="Close"
              style={{
                position: 'absolute',
                right: '1rem',
                top: '1rem',
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                color: '#64748b'
              }}
            >
              <X size={20} />
            </button>

            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem', color: '#0d9488' }}>
              <Phone size={22} />
              <h3 style={{ fontSize: '1.25rem', fontWeight: 700, color: '#0f172a', margin: 0 }}>
                Find Your Complaint Code
              </h3>
            </div>

            <p style={{ fontSize: '0.875rem', color: '#64748b', marginBottom: '1.25rem' }}>
              Enter the phone number associated with your account or complaint. We will look up your active complaint codes.
            </p>

            <form onSubmit={handleForgotLookup} style={{ marginBottom: '1.25rem' }}>
              <div className="form-group" style={{ marginBottom: '0.75rem' }}>
                <label className="form-label" style={{ fontWeight: 600, color: '#334155' }}>
                  Mobile Phone Number
                </label>
                <div style={{ position: 'relative' }}>
                  <input
                    type="tel"
                    className="form-input"
                    placeholder="e.g. 9876543214"
                    value={forgotPhone}
                    onChange={(e) => setForgotPhone(e.target.value)}
                    required
                    style={{ paddingLeft: '2.5rem' }}
                  />
                  <Phone size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
                </div>
              </div>

              {forgotError && (
                <div style={{ color: '#b91c1c', fontSize: '0.75rem', marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                  <AlertCircle size={14} />
                  <span>{forgotError}</span>
                </div>
              )}

              <button
                type="submit"
                className="btn btn-primary"
                disabled={forgotLoading}
                style={{ width: '100%', padding: '0.625rem', fontWeight: 600 }}
              >
                {forgotLoading ? 'Searching...' : 'Find Complaints'}
              </button>
            </form>

            {/* Results of forgot lookup */}
            {forgotResults && (
              <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: '1rem', marginTop: '1rem' }}>
                {forgotResults.codes && forgotResults.codes.length > 0 ? (
                  <div>
                    <div style={{ fontSize: '0.8125rem', fontWeight: 700, color: '#0f766e', marginBottom: '0.75rem' }}>
                      Found {forgotResults.codes.length} complaint{forgotResults.codes.length > 1 ? 's' : ''}:
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '240px', overflowY: 'auto' }}>
                      {forgotResults.complaints.map((item) => (
                        <div
                          key={item.complaint_code}
                          style={{
                            padding: '0.75rem',
                            backgroundColor: '#f8fafc',
                            borderRadius: '0.5rem',
                            border: '1px solid #e2e8f0',
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            gap: '0.5rem'
                          }}
                        >
                          <div>
                            <div style={{ fontWeight: 700, color: '#0d9488', fontSize: '0.875rem' }}>
                              {item.complaint_code}
                            </div>
                            <div style={{ fontSize: '0.75rem', color: '#334155', maxWidth: '240px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                              {item.title}
                            </div>
                            <div style={{ fontSize: '0.6875rem', color: '#64748b' }}>
                              {item.category} • {item.status}
                            </div>
                          </div>
                          <button
                            type="button"
                            onClick={() => {
                              setCode(item.complaint_code);
                              setShowForgotCodeModal(false);
                              handleTrack(item.complaint_code);
                            }}
                            className="btn btn-secondary"
                            style={{
                              fontSize: '0.75rem',
                              padding: '0.35rem 0.65rem',
                              backgroundColor: '#0d9488',
                              color: '#ffffff',
                              border: 'none',
                              borderRadius: '0.375rem',
                              cursor: 'pointer',
                              flexShrink: 0
                            }}
                          >
                            Track
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div style={{ textAlign: 'center', padding: '1rem', color: '#64748b', fontSize: '0.875rem' }}>
                    No complaints found for this phone number. Please check the digits and try again.
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

    </div>
  );
};

export default PublicTrackerPage;
