import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import {
  MapPin,
  CheckCircle2,
  Clock,
  ArrowRight,
  Shield,
  Layers,
  Search,
  Sparkles,
  Users,
  Building2,
  FileText,
  AlertCircle
} from 'lucide-react';
import StatusBadge from '../components/StatusBadge';

export const LandingPage = () => {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const reportDestination = isAuthenticated ? '/report' : '/login';

  const [stats, setStats] = useState({
    total_complaints: 0,
    resolved_complaints: 0,
    in_progress_complaints: 0,
    total_citizens: 0,
    resolution_rate: 100
  });
  const [recentResolved, setRecentResolved] = useState([]);
  const [trackerCode, setTrackerCode] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, recentRes] = await Promise.all([
          api.get('/complaints/public/stats'),
          api.get('/complaints/public/recent')
        ]);
        if (statsRes.data?.data) setStats(statsRes.data.data);
        if (recentRes.data?.data) setRecentResolved(recentRes.data.data);
      } catch (err) {
        console.warn("Public endpoints loading note:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const handleTrackSubmit = (e) => {
    e.preventDefault();
    if (trackerCode.trim()) {
      navigate(`/tracker?code=${encodeURIComponent(trackerCode.trim().toUpperCase())}`);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '4rem', paddingBottom: '4rem' }}>
      
      {/* Hero Section */}
      <section style={{ background: 'radial-gradient(circle at 50% 0%, #1e293b 0%, #0f172a 100%)', color: '#ffffff', padding: '5rem 0 6rem 0', position: 'relative', overflow: 'hidden' }}>
        <div className="container" style={{ position: 'relative', zIndex: 10 }}>
          <div style={{ maxWidth: '850px', margin: '0 auto', textAlign: 'center' }}>
            
            {/* Tagline Pill */}
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', backgroundColor: 'rgba(13, 148, 136, 0.2)', border: '1px solid rgba(20, 184, 166, 0.4)', padding: '0.35rem 1rem', borderRadius: '9999px', marginBottom: '1.75rem' }}>
              <Sparkles size={14} color="#14b8a6" />
              <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: '#ccfbf1' }}>
                Next-Gen Civic Problem Reporting & Resolution Tracking
              </span>
            </div>

            {/* Main Headline */}
            <h1 style={{ fontSize: 'clamp(2.25rem, 5vw, 3.75rem)', fontWeight: 800, color: '#ffffff', lineHeight: 1.15, marginBottom: '1.5rem', letterSpacing: '-0.03em' }}>
              Report Local Problems.<br />
              <span style={{ background: 'linear-gradient(to right, #14b8a6, #38bdf8)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
                Track Every Solution.
              </span>
            </h1>

            <p style={{ fontSize: '1.125rem', color: '#94a3b8', lineHeight: 1.6, marginBottom: '2.5rem', maxWidth: '680px', margin: '0 auto 2.5rem auto' }}>
              FixNear empowers neighborhood residents to report infrastructure bottlenecks—from broken roads and leaking mains to dark streetlights—with real-time lifecycle tracking and full municipal accountability.
            </p>

            {/* Call to Actions */}
            <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '1rem', marginBottom: '3.5rem' }}>
              <Link to="/report" className="btn btn-primary" style={{ padding: '0.875rem 1.75rem', fontSize: '1rem', borderRadius: '0.625rem' }}>
                <span>Report an Issue Now</span>
                <ArrowRight size={18} />
              </Link>
              <Link to="/login" className="btn btn-secondary" style={{ padding: '0.875rem 1.75rem', fontSize: '1rem', borderRadius: '0.625rem', backgroundColor: 'rgba(255,255,255,0.08)', color: '#ffffff', borderColor: 'rgba(255,255,255,0.2)' }}>
                <span>Sign In to Portal</span>
              </Link>
            </div>

            {/* Public Quick Tracker Bar */}
            <div style={{ maxWidth: '580px', margin: '0 auto', backgroundColor: '#ffffff', padding: '0.5rem', borderRadius: '0.75rem', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.3)', display: 'flex', gap: '0.5rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', paddingLeft: '0.75rem', color: '#64748b' }}>
                <Search size={18} />
              </div>
              <input
                type="text"
                placeholder="Track by Complaint ID (e.g. FN-2026-00001)..."
                value={trackerCode}
                onChange={(e) => setTrackerCode(e.target.value)}
                style={{ flex: 1, border: 'none', outline: 'none', fontSize: '0.875rem', color: '#0f172a', padding: '0.5rem' }}
              />
              <button
                type="button"
                onClick={handleTrackSubmit}
                className="btn btn-primary"
                style={{ padding: '0.5rem 1.25rem' }}
              >
                Track
              </button>
            </div>
          </div>

          {/* Real-time KPI Metric Counters */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1.5rem', marginTop: '4rem', maxWidth: '1000px', margin: '4rem auto 0 auto' }}>
            <div style={{ backgroundColor: 'rgba(30, 41, 59, 0.7)', backdropFilter: 'blur(10px)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '0.75rem', padding: '1.25rem', textAlign: 'center' }}>
              <div style={{ fontSize: '2rem', fontWeight: 800, color: '#38bdf8' }}>{stats.total_complaints}+</div>
              <div style={{ fontSize: '0.8125rem', color: '#94a3b8', fontWeight: 500 }}>Issues Registered</div>
            </div>
            <div style={{ backgroundColor: 'rgba(30, 41, 59, 0.7)', backdropFilter: 'blur(10px)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '0.75rem', padding: '1.25rem', textAlign: 'center' }}>
              <div style={{ fontSize: '2rem', fontWeight: 800, color: '#34d399' }}>{stats.resolved_complaints}</div>
              <div style={{ fontSize: '0.8125rem', color: '#94a3b8', fontWeight: 500 }}>Verified Resolutions</div>
            </div>
            <div style={{ backgroundColor: 'rgba(30, 41, 59, 0.7)', backdropFilter: 'blur(10px)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '0.75rem', padding: '1.25rem', textAlign: 'center' }}>
              <div style={{ fontSize: '2rem', fontWeight: 800, color: '#fbbf24' }}>{stats.in_progress_complaints}</div>
              <div style={{ fontSize: '0.8125rem', color: '#94a3b8', fontWeight: 500 }}>Under Active Repair</div>
            </div>
            <div style={{ backgroundColor: 'rgba(30, 41, 59, 0.7)', backdropFilter: 'blur(10px)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '0.75rem', padding: '1.25rem', textAlign: 'center' }}>
              <div style={{ fontSize: '2rem', fontWeight: 800, color: '#a78bfa' }}>{stats.resolution_rate}%</div>
              <div style={{ fontSize: '0.8125rem', color: '#94a3b8', fontWeight: 500 }}>Resolution Rate</div>
            </div>
          </div>
        </div>
      </section>

      {/* 4-Step Interactive Workflow Section */}
      <section className="container">
        <div style={{ textAlign: 'center', maxWidth: '650px', margin: '0 auto 3rem auto' }}>
          <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#0d9488', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
            CIVIC TRANSPARENCY
          </span>
          <h2 style={{ fontSize: '2rem', color: '#0f172a', marginTop: '0.5rem', marginBottom: '0.75rem' }}>
            How FixNear Works
          </h2>
          <p style={{ color: '#64748b', fontSize: '0.9375rem' }}>
            Every reported grievance follows a strict four-stage verification and resolution lifecycle.
          </p>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '1.5rem' }}>
          
          <div className="card" style={{ padding: '1.75rem', borderTop: '4px solid #0d9488' }}>
            <div style={{ width: '48px', height: '48px', borderRadius: '10px', backgroundColor: '#ccfbf1', color: '#0d9488', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1.25rem', fontWeight: 800, fontSize: '1.25rem' }}>
              1
            </div>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>Citizen Reports Issue</h3>
            <p style={{ color: '#64748b', fontSize: '0.875rem', lineHeight: 1.5 }}>
              Citizen logs problem with photo evidence, GPS coordinates, and address. Automated duplicate checks flag similar existing reports.
            </p>
          </div>

          <div className="card" style={{ padding: '1.75rem', borderTop: '4px solid #38bdf8' }}>
            <div style={{ width: '48px', height: '48px', borderRadius: '10px', backgroundColor: '#e0f2fe', color: '#0284c7', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1.25rem', fontWeight: 800, fontSize: '1.25rem' }}>
              2
            </div>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>Admin Verifies</h3>
            <p style={{ color: '#64748b', fontSize: '0.875rem', lineHeight: 1.5 }}>
              Municipal administrator evaluates validity and severity, rejects false reports with recorded reasoning, or marks as verified.
            </p>
          </div>

          <div className="card" style={{ padding: '1.75rem', borderTop: '4px solid #a855f7' }}>
            <div style={{ width: '48px', height: '48px', borderRadius: '10px', backgroundColor: '#f3e8ff', color: '#9333ea', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1.25rem', fontWeight: 800, fontSize: '1.25rem' }}>
              3
            </div>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>Staff Dispatched</h3>
            <p style={{ color: '#64748b', fontSize: '0.875rem', lineHeight: 1.5 }}>
              Appropriate departmental field crew (Roads, Water, Electric, Waste) is assigned with target priority for immediate mobilization.
            </p>
          </div>

          <div className="card" style={{ padding: '1.75rem', borderTop: '4px solid #10b981' }}>
            <div style={{ width: '48px', height: '48px', borderRadius: '10px', backgroundColor: '#d1fae5', color: '#059669', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1.25rem', fontWeight: 800, fontSize: '1.25rem' }}>
              4
            </div>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>Resolution & Closure</h3>
            <p style={{ color: '#64748b', fontSize: '0.875rem', lineHeight: 1.5 }}>
              Technician submits photographic proof of repair and remarks. Citizen reviews the resolution before final administrative closure.
            </p>
          </div>

        </div>
      </section>

      {/* Platform Features Grid */}
      <section style={{ backgroundColor: '#ffffff', padding: '4rem 0', borderTop: '1px solid #e2e8f0', borderBottom: '1px solid #e2e8f0' }}>
        <div className="container">
          <div style={{ textAlign: 'center', maxWidth: '650px', margin: '0 auto 3rem auto' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#0d9488', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
              ENGINEERED FOR SCALE
            </span>
            <h2 style={{ fontSize: '2rem', color: '#0f172a', marginTop: '0.5rem' }}>
              Core System Features
            </h2>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '2rem' }}>
            <div style={{ display: 'flex', gap: '1rem' }}>
              <div style={{ width: '42px', height: '42px', borderRadius: '8px', backgroundColor: '#ccfbf1', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#0d9488', flexShrink: 0 }}>
                <Layers size={22} />
              </div>
              <div>
                <h4 style={{ fontSize: '1rem', marginBottom: '0.25rem', color: '#0f172a' }}>Smart Duplicate Detection</h4>
                <p style={{ fontSize: '0.875rem', color: '#64748b', lineHeight: 1.5 }}>
                  Synthesizes geographic proximity, address token matching, and textual description similarity to prevent multiple redundant work orders.
                </p>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '1rem' }}>
              <div style={{ width: '42px', height: '42px', borderRadius: '8px', backgroundColor: '#e0f2fe', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#0284c7', flexShrink: 0 }}>
                <Shield size={22} />
              </div>
              <div>
                <h4 style={{ fontSize: '1rem', marginBottom: '0.25rem', color: '#0f172a' }}>Role-Based Access Control (RBAC)</h4>
                <p style={{ fontSize: '0.875rem', color: '#64748b', lineHeight: 1.5 }}>
                  Enforces strict server-side authorization separating Citizens, Field Technicians, and Municipal Administrators.
                </p>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '1rem' }}>
              <div style={{ width: '42px', height: '42px', borderRadius: '8px', backgroundColor: '#ede9fe', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#7c3aed', flexShrink: 0 }}>
                <Clock size={22} />
              </div>
              <div>
                <h4 style={{ fontSize: '1rem', marginBottom: '0.25rem', color: '#0f172a' }}>Immutable Status Audit Trail</h4>
                <p style={{ fontSize: '0.875rem', color: '#64748b', lineHeight: 1.5 }}>
                  Every transition is permanently written into a relational audit history table with timestamps, actor IDs, and inspection remarks.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Public Recent Resolutions Feed */}
      {recentResolved.length > 0 && (
        <section className="container">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: '2rem' }}>
            <div>
              <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#0d9488', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
                PUBLIC TRANSPARENCY FEED
              </span>
              <h2 style={{ fontSize: '1.75rem', color: '#0f172a', marginTop: '0.25rem' }}>
                Recently Resolved Issues
              </h2>
            </div>
            <Link to="/tracker" style={{ color: '#0d9488', fontWeight: 600, fontSize: '0.875rem', textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
              <span>Search All Complaints</span>
              <ArrowRight size={14} />
            </Link>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 280px), 1fr))', gap: '1.25rem' }}>
            {recentResolved.map((item) => (
              <div key={item.complaint_code} className="card card-hover" style={{ padding: '1.25rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.8125rem', fontWeight: 700, color: '#0d9488' }}>
                    {item.complaint_code}
                  </span>
                  <StatusBadge status={item.status} />
                </div>
                <div style={{ fontWeight: 700, fontSize: '0.9375rem', color: '#0f172a' }}>
                  {item.title}
                </div>
                <div style={{ fontSize: '0.8125rem', color: '#64748b' }}>
                  📍 {item.address}
                </div>
                {item.resolution_remarks && (
                  <div style={{ fontSize: '0.75rem', color: '#15803d', backgroundColor: '#f0fdf4', padding: '0.5rem', borderRadius: '0.375rem', marginTop: '0.25rem', border: '1px solid #bbf7d0' }}>
                    <strong>Action:</strong> {item.resolution_remarks}
                  </div>
                )}
                <div style={{ fontSize: '0.6875rem', color: '#94a3b8', marginTop: 'auto', paddingTop: '0.5rem', borderTop: '1px solid #f1f5f9' }}>
                  Resolved on: {item.resolved_at ? new Date(item.resolved_at).toLocaleDateString() : 'Recently'}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Civic Action Call to Action Section */}
      <section className="container" style={{ marginTop: '1rem', marginBottom: '3.5rem' }}>
        <div
          style={{
            background: 'linear-gradient(135deg, #0f766e 0%, #0d9488 55%, #14b8a6 100%)',
            color: '#ffffff',
            borderRadius: '1rem',
            padding: 'clamp(1.75rem, 4vw, 3rem)',
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '1.75rem',
            boxShadow: '0 10px 25px -5px rgba(13, 148, 136, 0.25), 0 8px 10px -6px rgba(13, 148, 136, 0.2)'
          }}
        >
          <div style={{ maxWidth: '600px', flex: '1 1 300px' }}>
            <h2
              style={{
                fontSize: 'clamp(1.5rem, 3.5vw, 2rem)',
                fontWeight: 800,
                color: '#ffffff',
                marginBottom: '0.625rem',
                lineHeight: 1.25
              }}
            >
              See a problem in your area?
            </h2>
            <p
              style={{
                color: '#ccfbf1',
                fontSize: 'clamp(0.9375rem, 1.8vw, 1.0625rem)',
                lineHeight: 1.6,
                margin: 0
              }}
            >
              Report it in a minute and follow every step until it is resolved.
            </p>
          </div>
          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              alignItems: 'center',
              gap: '0.875rem'
            }}
          >
            <Link
              to={reportDestination}
              className="btn"
              style={{
                backgroundColor: '#ffffff',
                color: '#0f766e',
                padding: '0.75rem 1.5rem',
                fontSize: '0.9375rem',
                fontWeight: 700,
                borderRadius: '0.5rem',
                textDecoration: 'none',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.5rem',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                transition: 'all 0.2s ease'
              }}
            >
              <span>Report an Issue</span>
              <ArrowRight size={16} />
            </Link>
            <Link
              to="/tracker"
              className="btn"
              style={{
                backgroundColor: 'rgba(255, 255, 255, 0.15)',
                color: '#ffffff',
                border: '1px solid rgba(255, 255, 255, 0.4)',
                padding: '0.75rem 1.5rem',
                fontSize: '0.9375rem',
                fontWeight: 600,
                borderRadius: '0.5rem',
                textDecoration: 'none',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.5rem',
                backdropFilter: 'blur(4px)',
                transition: 'all 0.2s ease'
              }}
            >
              <Search size={16} />
              <span>Track a Complaint</span>
            </Link>
          </div>
        </div>
      </section>

    </div>
  );
};

export default LandingPage;

