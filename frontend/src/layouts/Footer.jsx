import React from 'react';
import { Link } from 'react-router-dom';
import { MapPin, Phone, Mail, Shield, CheckCircle2, Code2 } from 'lucide-react';

export const Footer = () => {
  return (
    <footer style={{ backgroundColor: '#0f172a', color: '#94a3b8', borderTop: '1px solid #1e293b', marginTop: 'auto' }}>
      <div className="container" style={{ paddingTop: '3.5rem', paddingBottom: '2.5rem' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '2.5rem', marginBottom: '3rem' }}>
          
          {/* Brand & Mission */}
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.625rem', marginBottom: '1rem' }}>
              <div style={{ width: '36px', height: '36px', borderRadius: '8px', backgroundColor: '#0d9488', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#ffffff' }}>
                <MapPin size={20} />
              </div>
              <span style={{ fontSize: '1.25rem', fontWeight: 800, color: '#ffffff', letterSpacing: '-0.02em' }}>
                Fix<span style={{ color: '#14b8a6' }}>Near</span>
              </span>
            </div>
            <p style={{ fontSize: '0.875rem', lineHeight: 1.6, color: '#94a3b8', marginBottom: '1.25rem' }}>
              A high-transparency civic problem reporting and complaint tracking system bridging citizens and municipal field departments.
            </p>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#14b8a6', fontSize: '0.8125rem', fontWeight: 600 }}>
              <Shield size={16} />
              <span>Verified Municipal Resolution Workflow</span>
            </div>
          </div>

          {/* Quick Links */}
          <div>
            <h4 style={{ color: '#ffffff', fontSize: '0.9375rem', fontWeight: 700, marginBottom: '1rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Platform Links
            </h4>
            <ul style={{ listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '0.625rem', fontSize: '0.875rem' }}>
              <li>
                <Link to="/" style={{ color: '#94a3b8', textDecoration: 'none', transition: 'color 0.15s' }}>
                  Home & Public Overview
                </Link>
              </li>
              <li>
                <Link to="/tracker" style={{ color: '#94a3b8', textDecoration: 'none' }}>
                  Public Complaint Tracker
                </Link>
              </li>
              <li>
                <Link to="/report" style={{ color: '#94a3b8', textDecoration: 'none' }}>
                  Report an Issue
                </Link>
              </li>
              <li>
                <Link to="/login" style={{ color: '#94a3b8', textDecoration: 'none' }}>
                  Staff & Admin Portal
                </Link>
              </li>
            </ul>
          </div>

          {/* Civic Categories */}
          <div>
            <h4 style={{ color: '#ffffff', fontSize: '0.9375rem', fontWeight: 700, marginBottom: '1rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Supported Issues
            </h4>
            <ul style={{ listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '0.625rem', fontSize: '0.875rem' }}>
              <li style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <CheckCircle2 size={14} color="#0d9488" /> Potholes & Road Damage
              </li>
              <li style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <CheckCircle2 size={14} color="#0d9488" /> Broken Streetlights
              </li>
              <li style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <CheckCircle2 size={14} color="#0d9488" /> Garbage Accumulation
              </li>
              <li style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <CheckCircle2 size={14} color="#0d9488" /> Water & Drainage Leaks
              </li>
            </ul>
          </div>

          {/* Platform Architecture Info */}
          <div>
            <h4 style={{ color: '#ffffff', fontSize: '0.9375rem', fontWeight: 700, marginBottom: '1rem', textTransform: 'uppercase', letterSpacing: '0.05em', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Code2 size={16} color="#14b8a6" />
              <span>Platform Specifications</span>
            </h4>
            <div style={{ backgroundColor: '#1e293b', padding: '1rem', borderRadius: '0.5rem', border: '1px solid #334155' }}>
              <p style={{ fontSize: '0.8125rem', color: '#e2e8f0', fontWeight: 600, marginBottom: '0.25rem' }}>
                FixNear Civic Platform
              </p>
              <p style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '0.75rem' }}>
                Municipal Grievance Redressal
              </p>
              <div style={{ fontSize: '0.75rem', color: '#cbd5e1', lineHeight: 1.5 }}>
                Stack: React (Vite), Flask REST API, MySQL Relational Database, JWT RBAC Auth.
              </div>
            </div>
          </div>
        </div>

        {/* Bottom Bar */}
        <div style={{ borderTop: '1px solid #1e293b', paddingTop: '1.5rem', display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1rem', fontSize: '0.8125rem' }}>
          <div>
            &copy; {new Date().getFullYear()} FixNear Civic Technologies. All rights reserved.
          </div>
          <div style={{ display: 'flex', gap: '1.5rem' }}>
            <span>Civic Engagement</span>
            <span>Duplicate Detection Protocol</span>
            <span>Audit Trail Logged</span>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;

