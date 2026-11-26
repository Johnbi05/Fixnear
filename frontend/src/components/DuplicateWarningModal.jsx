import React from 'react';
import { AlertTriangle, ExternalLink, ArrowRight, X } from 'lucide-react';
import StatusBadge from './StatusBadge';

export const DuplicateWarningModal = ({
  isOpen,
  candidates = [],
  onProceedAnyway,
  onCancel,
  onViewCandidate
}) => {
  if (!isOpen || candidates.length === 0) return null;

  return (
    <div className="modal-overlay">
      <div className="modal-content" style={{ padding: '1.75rem', maxWidth: '640px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{ width: '40px', height: '40px', borderRadius: '50%', backgroundColor: '#fef3c7', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <AlertTriangle size={22} color="#d97706" />
            </div>
            <div>
              <h3 style={{ fontSize: '1.125rem', color: '#0f172a' }}>Similar Complaint Detected</h3>
              <p style={{ fontSize: '0.8125rem', color: '#64748b' }}>
                FixNear identified existing active reports matching this location and description.
              </p>
            </div>
          </div>
          <button
            onClick={onCancel}
            style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#94a3b8' }}
          >
            <X size={20} />
          </button>
        </div>

        <div style={{ backgroundColor: '#fffbeb', border: '1px solid #fde68a', borderRadius: '0.5rem', padding: '0.875rem', marginBottom: '1.25rem', fontSize: '0.8125rem', color: '#92400e' }}>
          <strong>Duplicate Prevention Notice:</strong> Submitting duplicate reports can slow down municipal field resolution. Please review the similar complaints below before proceeding.
        </div>

        <div style={{ maxHeight: '280px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '0.75rem', marginBottom: '1.5rem' }}>
          {candidates.map((cand) => (
            <div
              key={cand.id}
              style={{
                border: '1px solid #e2e8f0',
                borderRadius: '0.5rem',
                padding: '0.875rem',
                backgroundColor: '#ffffff',
                display: 'flex',
                flexDirection: 'column',
                gap: '0.375rem'
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 700, fontSize: '0.875rem', color: '#0d9488' }}>
                  {cand.complaint_code}
                </span>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#d97706', backgroundColor: '#fef3c7', padding: '0.15rem 0.5rem', borderRadius: '9999px' }}>
                    {cand.similarity_score}% Match
                  </span>
                  <StatusBadge status={cand.status} />
                </div>
              </div>

              <div style={{ fontWeight: 600, fontSize: '0.875rem', color: '#1e293b' }}>
                {cand.title}
              </div>

              <div style={{ fontSize: '0.75rem', color: '#64748b' }}>
                📍 {cand.address}
              </div>

              <div style={{ fontSize: '0.75rem', color: '#0369a1', fontStyle: 'italic' }}>
                {cand.match_reason}
              </div>

              {onViewCandidate && (
                <div style={{ marginTop: '0.25rem', textAlign: 'right' }}>
                  <button
                    type="button"
                    onClick={() => onViewCandidate(cand.id)}
                    className="btn btn-secondary"
                    style={{ padding: '0.25rem 0.625rem', fontSize: '0.75rem' }}
                  >
                    <span>View Report</span>
                    <ExternalLink size={12} />
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', borderTop: '1px solid #e2e8f0', paddingTop: '1rem' }}>
          <button
            type="button"
            onClick={onCancel}
            className="btn btn-secondary"
          >
            Review My Form
          </button>
          <button
            type="button"
            onClick={() => onProceedAnyway(candidates[0]?.id)}
            className="btn btn-primary"
          >
            <span>This is a Different Problem (Submit Anyway)</span>
            <ArrowRight size={15} />
          </button>
        </div>
      </div>
    </div>
  );
};

export default DuplicateWarningModal;

