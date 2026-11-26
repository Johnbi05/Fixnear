import React from 'react';
import {
  Clock,
  CheckCircle2,
  UserCheck,
  Wrench,
  CheckCircle,
  Archive,
  XCircle,
  AlertTriangle,
  AlertCircle
} from 'lucide-react';

export const StatusBadge = ({ status }) => {
  const configs = {
    Reported: {
      bg: '#fef3c7',
      text: '#92400e',
      border: '#fde68a',
      icon: Clock,
      label: 'Reported'
    },
    Verified: {
      bg: '#e0f2fe',
      text: '#0369a1',
      border: '#bae6fd',
      icon: CheckCircle2,
      label: 'Verified'
    },
    Assigned: {
      bg: '#ede9fe',
      text: '#6d28d9',
      border: '#ddd6fe',
      icon: UserCheck,
      label: 'Assigned'
    },
    'In Progress': {
      bg: '#ccfbf1',
      text: '#0f766e',
      border: '#99f6e4',
      icon: Wrench,
      label: 'In Progress'
    },
    Resolved: {
      bg: '#dcfce7',
      text: '#15803d',
      border: '#bbf7d0',
      icon: CheckCircle,
      label: 'Resolved'
    },
    Closed: {
      bg: '#f1f5f9',
      text: '#334155',
      border: '#cbd5e1',
      icon: Archive,
      label: 'Closed'
    },
    Rejected: {
      bg: '#fee2e2',
      text: '#b91c1c',
      border: '#fecaca',
      icon: XCircle,
      label: 'Rejected'
    }
  };

  const config = configs[status] || {
    bg: '#f1f5f9',
    text: '#475569',
    border: '#e2e8f0',
    icon: Clock,
    label: status || 'Unknown'
  };

  const IconComponent = config.icon;

  return (
    <span
      className="badge"
      style={{
        backgroundColor: config.bg,
        color: config.text,
        border: `1px solid ${config.border}`,
      }}
    >
      <IconComponent size={13} strokeWidth={2.5} />
      <span>{config.label}</span>
    </span>
  );
};

export const PriorityBadge = ({ priority }) => {
  const configs = {
    low: { bg: '#f1f5f9', text: '#475569', border: '#e2e8f0', label: 'Low Priority' },
    medium: { bg: '#e0f2fe', text: '#0369a1', border: '#bae6fd', label: 'Medium Priority' },
    high: { bg: '#ffedd5', text: '#c2410c', border: '#fed7aa', label: 'High Priority' },
    urgent: { bg: '#fee2e2', text: '#b91c1c', border: '#fecaca', label: 'Urgent' }
  };

  const config = configs[priority?.toLowerCase()] || configs.medium;

  return (
    <span
      className="badge"
      style={{
        backgroundColor: config.bg,
        color: config.text,
        border: `1px solid ${config.border}`,
      }}
    >
      {priority?.toLowerCase() === 'urgent' && <AlertTriangle size={12} />}
      {priority?.toLowerCase() === 'high' && <AlertCircle size={12} />}
      <span>{config.label}</span>
    </span>
  );
};

export default StatusBadge;

