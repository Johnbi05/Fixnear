import React from 'react';
import {
  FileText,
  CheckCircle,
  UserCheck,
  Wrench,
  Sparkles,
  Archive,
  XCircle,
  Clock
} from 'lucide-react';

export const ComplaintTimeline = ({ complaint, history = [] }) => {
  const currentStatus = complaint?.status;
  const isRejected = currentStatus === 'Rejected';

  const steps = isRejected
    ? [
        { key: 'Reported', label: 'Reported', icon: FileText, desc: 'Logged by citizen' },
        { key: 'Rejected', label: 'Rejected', icon: XCircle, desc: 'Declined with reason' }
      ]
    : [
        { key: 'Reported', label: 'Reported', icon: FileText, desc: 'Logged by citizen' },
        { key: 'Verified', label: 'Verified', icon: CheckCircle, desc: 'Reviewed by admin' },
        { key: 'Assigned', label: 'Assigned', icon: UserCheck, desc: 'Routed to technician' },
        { key: 'In Progress', label: 'In Progress', icon: Wrench, desc: 'On-site repair' },
        { key: 'Resolved', label: 'Resolved', icon: Sparkles, desc: 'Work completed' },
        { key: 'Closed', label: 'Closed', icon: Archive, desc: 'Officially closed' }
      ];

  const statusOrder = ['Reported', 'Verified', 'Assigned', 'In Progress', 'Resolved', 'Closed'];
  const currentIndex = isRejected ? 1 : statusOrder.indexOf(currentStatus);

  // Group history remarks by status
  const historyByStatus = {};
  history.forEach((h) => {
    historyByStatus[h.to_status] = h;
  });

  return (
    <div style={{ padding: '1.5rem', backgroundColor: '#ffffff', borderRadius: '0.75rem', border: '1px solid #e2e8f0' }}>
      <h3 style={{ fontSize: '1.125rem', marginBottom: '1.25rem', color: '#0f172a', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
        <Clock size={18} color="#0d9488" />
        <span>Resolution Workflow Tracker</span>
      </h3>

      {/* Stepper Bar */}
      <div style={{ display: 'grid', gridTemplateColumns: `repeat(${steps.length}, 1fr)`, gap: '0.5rem', marginBottom: '2rem', position: 'relative' }}>
        {steps.map((step, idx) => {
          const Icon = step.icon;
          const isCompleted = isRejected ? (idx <= currentIndex) : (idx <= currentIndex && currentIndex !== -1);
          const isCurrent = idx === currentIndex;

          let iconBg = '#f1f5f9';
          let iconColor = '#94a3b8';
          let borderColor = '#e2e8f0';

          if (isRejected && step.key === 'Rejected') {
            iconBg = '#fee2e2';
            iconColor = '#ef4444';
            borderColor = '#ef4444';
          } else if (isCurrent) {
            iconBg = '#0d9488';
            iconColor = '#ffffff';
            borderColor = '#0d9488';
          } else if (isCompleted) {
            iconBg = '#ccfbf1';
            iconColor = '#0f766e';
            borderColor = '#14b8a6';
          }

          return (
            <div key={step.key} style={{ textAlign: 'center', position: 'relative' }}>
              <div
                style={{
                  width: '38px',
                  height: '38px',
                  borderRadius: '50%',
                  backgroundColor: iconBg,
                  color: iconColor,
                  border: `2px solid ${borderColor}`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  margin: '0 auto 0.5rem auto',
                  transition: 'all 0.3s ease',
                  boxShadow: isCurrent ? '0 0 0 4px rgba(13, 148, 136, 0.2)' : 'none'
                }}
              >
                <Icon size={18} strokeWidth={2.2} />
              </div>

              <div style={{ fontSize: '0.8125rem', fontWeight: isCurrent ? 700 : 600, color: isCurrent ? '#0d9488' : isCompleted ? '#0f172a' : '#64748b' }}>
                {step.label}
              </div>
              <div style={{ fontSize: '0.6875rem', color: '#94a3b8' }}>
                {step.desc}
              </div>
            </div>
          );
        })}
      </div>

      {/* Audit History Timeline List */}
      <div style={{ borderTop: '1px solid #f1f5f9', paddingTop: '1.25rem' }}>
        <h4 style={{ fontSize: '0.9375rem', fontWeight: 600, color: '#334155', marginBottom: '0.875rem' }}>
          Detailed Activity & Remarks Log
        </h4>

        {history.length === 0 ? (
          <p style={{ color: '#94a3b8', fontSize: '0.875rem' }}>No activity records recorded yet.</p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.875rem' }}>
            {history.map((item, index) => (
              <div
                key={item.id || index}
                style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '0.75rem',
                  padding: '0.75rem 1rem',
                  backgroundColor: '#f8fafc',
                  borderRadius: '0.5rem',
                  borderLeft: `4px solid ${item.to_status === 'Rejected' ? '#ef4444' : item.to_status === 'Resolved' ? '#10b981' : '#0d9488'}`
                }}
              >
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.25rem' }}>
                    <span style={{ fontSize: '0.875rem', fontWeight: 600, color: '#0f172a' }}>
                      Status changed to <span style={{ color: '#0d9488' }}>{item.to_status}</span>
                    </span>
                    <span style={{ fontSize: '0.75rem', color: '#64748b' }}>
                      {item.created_at ? new Date(item.created_at).toLocaleString() : ''}
                    </span>
                  </div>

                  <div style={{ fontSize: '0.8125rem', color: '#475569', marginBottom: '0.25rem' }}>
                    {item.remarks || 'No additional remarks.'}
                  </div>

                  <div style={{ fontSize: '0.75rem', color: '#64748b', fontStyle: 'italic' }}>
                    Updated by: <strong>{item.changed_by_name}</strong> ({item.changed_by_role})
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default ComplaintTimeline;

