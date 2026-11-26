import React from 'react';
import { Link } from 'react-router-dom';
import { MapPin, Home, ArrowLeft } from 'lucide-react';

export const NotFoundPage = () => {
  return (
    <div style={{
      minHeight: '80vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '2rem',
      backgroundColor: '#f8fafc'
    }}>
      <div style={{
        maxWidth: '520px',
        width: '100%',
        backgroundColor: '#ffffff',
        padding: '3rem 2rem',
        borderRadius: '1rem',
        boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.01)',
        textAlign: 'center',
        border: '1px solid #e2e8f0'
      }}>
        <div style={{
          width: '72px',
          height: '72px',
          backgroundColor: '#ccfbf1',
          borderRadius: '50%',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          margin: '0 auto 1.5rem',
          color: '#0d9488'
        }}>
          <MapPin size={36} />
        </div>

        <h1 style={{ fontSize: '3.5rem', fontWeight: 800, color: '#0f172a', margin: '0 0 0.5rem', lineHeight: 1 }}>
          404
        </h1>

        <h2 style={{ fontSize: '1.25rem', fontWeight: 600, color: '#334155', margin: '0 0 1rem' }}>
          Civic Location Not Found
        </h2>

        <p style={{ color: '#64748b', fontSize: '0.95rem', margin: '0 0 2rem', lineHeight: 1.6 }}>
          The page or civic resource you are trying to reach does not exist or may have been relocated.
          Please check the URL or return to the FixNear home portal.
        </p>

        <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'center', flexWrap: 'wrap' }}>
          <Link
            to="/"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.5rem',
              backgroundColor: '#0d9488',
              color: '#ffffff',
              padding: '0.75rem 1.5rem',
              borderRadius: '0.5rem',
              textDecoration: 'none',
              fontWeight: 600,
              fontSize: '0.95rem'
            }}
          >
            <Home size={18} />
            Back to Home
          </Link>

          <button
            onClick={() => window.history.back()}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.5rem',
              backgroundColor: '#f1f5f9',
              color: '#475569',
              padding: '0.75rem 1.25rem',
              borderRadius: '0.5rem',
              border: '1px solid #cbd5e1',
              fontWeight: 600,
              fontSize: '0.95rem',
              cursor: 'pointer'
            }}
          >
            <ArrowLeft size={18} />
            Go Back
          </button>
        </div>
      </div>
    </div>
  );
};

export default NotFoundPage;

