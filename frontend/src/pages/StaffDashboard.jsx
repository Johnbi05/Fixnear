import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import {
  Wrench,
  CheckCircle2,
  Clock,
  MapPin,
  Search,
  ExternalLink,
  Upload,
  AlertCircle,
  Calendar,
  Layers
} from 'lucide-react';
import StatusBadge, { PriorityBadge } from '../components/StatusBadge';

export const StaffDashboard = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [assignedComplaints, setAssignedComplaints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  // Quick update modal
  const [selectedComplaint, setSelectedComplaint] = useState(null);
  const [newStatus, setNewStatus] = useState('In Progress');
  const [remarks, setRemarks] = useState('');
  const [resolutionImage, setResolutionImage] = useState(null);
  const [updating, setUpdating] = useState(false);

  const fetchAssigned = async () => {
    try {
      setLoading(true);
      const params = { limit: 100 };
      if (searchQuery.trim()) params.q = searchQuery.trim();
      if (statusFilter !== 'all') params.status = statusFilter;

      const res = await api.get('/staff/complaints', { params });
      setAssignedComplaints(res.data?.data?.complaints || []);
    } catch (e) {
      console.error("Error fetching staff assignments:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAssigned();
  }, [statusFilter]);

  const handleSearch = (e) => {
    e.preventDefault();
    fetchAssigned();
  };

  const openUpdateModal = (complaint) => {
    setSelectedComplaint(complaint);
    setNewStatus(complaint.status === 'Assigned' ? 'In Progress' : 'Resolved');
    setRemarks('');
    setResolutionImage(null);
  };

  const handleUpdateSubmit = async (e) => {
    e.preventDefault();
    if (!selectedComplaint) return;

    if (newStatus === 'Resolved' && !remarks.trim()) {
      alert("Please provide resolution remarks explaining the work completed.");
      return;
    }

    try {
      setUpdating(true);
      const formData = new FormData();
      formData.append('status', newStatus);
      formData.append('remarks', remarks.trim());
      if (resolutionImage) {
        formData.append('resolution_image', resolutionImage);
      }

      await api.post(`/complaints/${selectedComplaint.id}/status`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      setSelectedComplaint(null);
      await fetchAssigned();
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to update task.');
    } finally {
      setUpdating(false);
    }
  };

  const totalAssigned = assignedComplaints.length;
  const inProgressCount = assignedComplaints.filter(c => c.status === 'In Progress').length;
  const pendingCount = assignedComplaints.filter(c => c.status === 'Assigned').length;
  const resolvedCount = assignedComplaints.filter(c => ['Resolved', 'Closed'].includes(c.status)).length;

  return (
    <div className="container" style={{ paddingTop: '2.5rem', paddingBottom: '4rem' }}>
      
      {/* Top Header */}
      <div style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', backgroundColor: '#e0f2fe', color: '#0369a1', padding: '0.25rem 0.75rem', borderRadius: '9999px', fontSize: '0.75rem', fontWeight: 700, marginBottom: '0.5rem' }}>
          <span>{user?.department || 'Field Services'} Department</span>
        </div>
        <h1 style={{ fontSize: '1.75rem', color: '#0f172a', marginBottom: '0.25rem' }}>
          Staff Field Operations Console
        </h1>
        <p style={{ color: '#64748b', fontSize: '0.875rem' }}>
          Assigned to <strong>{user?.full_name}</strong>. Update work progress and submit resolution evidence.
        </p>
      </div>

      {/* KPI Workload Summary */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1.25rem', marginBottom: '2rem' }}>
        <div className="card" style={{ padding: '1.25rem', borderLeft: '4px solid #0d9488' }}>
          <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: '#64748b' }}>Total Assigned Tasks</span>
          <div style={{ fontSize: '1.875rem', fontWeight: 800, color: '#0f172a', marginTop: '0.25rem' }}>{totalAssigned}</div>
        </div>
        <div className="card" style={{ padding: '1.25rem', borderLeft: '4px solid #a855f7' }}>
          <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: '#64748b' }}>Pending Start</span>
          <div style={{ fontSize: '1.875rem', fontWeight: 800, color: '#0f172a', marginTop: '0.25rem' }}>{pendingCount}</div>
        </div>
        <div className="card" style={{ padding: '1.25rem', borderLeft: '4px solid #0284c7' }}>
          <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: '#64748b' }}>Actively In Progress</span>
          <div style={{ fontSize: '1.875rem', fontWeight: 800, color: '#0f172a', marginTop: '0.25rem' }}>{inProgressCount}</div>
        </div>
        <div className="card" style={{ padding: '1.25rem', borderLeft: '4px solid #10b981' }}>
          <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: '#64748b' }}>Work Completed</span>
          <div style={{ fontSize: '1.875rem', fontWeight: 800, color: '#0f172a', marginTop: '0.25rem' }}>{resolvedCount}</div>
        </div>
      </div>

      {/* Filter and Search */}
      <div className="card" style={{ padding: '1.25rem', marginBottom: '1.5rem' }}>
        <form onSubmit={handleSearch} style={{ display: 'flex', flexWrap: 'wrap', gap: '1rem', alignItems: 'center' }}>
          <div style={{ flex: '1 1 260px', position: 'relative' }}>
            <input
              type="text"
              placeholder="Search assigned complaints by title, code, or address..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="form-input"
              style={{ paddingLeft: '2.5rem' }}
            />
            <Search size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
          </div>

          <div style={{ width: '180px' }}>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="form-select"
            >
              <option value="all">All Assigned</option>
              <option value="Assigned">Assigned (New)</option>
              <option value="In Progress">In Progress</option>
              <option value="Resolved">Resolved</option>
            </select>
          </div>

          <button type="submit" className="btn btn-secondary">
            Filter
          </button>
        </form>
      </div>

      {/* Task Cards */}
      {loading ? (
        <div style={{ padding: '3rem', textAlign: 'center', color: '#64748b' }}>
          Loading your assigned tasks...
        </div>
      ) : assignedComplaints.length === 0 ? (
        <div className="card" style={{ padding: '3.5rem', textAlign: 'center' }}>
          <CheckCircle2 size={40} color="#10b981" style={{ margin: '0 auto 1rem auto' }} />
          <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>No pending assigned tasks!</h3>
          <p style={{ color: '#64748b', fontSize: '0.875rem' }}>
            All assigned complaints in your queue are resolved or none have been assigned yet.
          </p>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '1.5rem' }}>
          {assignedComplaints.map((c) => (
            <div key={c.id} className="card card-hover" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 800, color: '#0d9488', fontSize: '0.875rem' }}>
                  {c.complaint_code}
                </span>
                <div style={{ display: 'flex', gap: '0.35rem' }}>
                  <PriorityBadge priority={c.priority} />
                  <StatusBadge status={c.status} />
                </div>
              </div>

              <h3
                onClick={() => navigate(`/complaints/${c.id}`)}
                style={{ fontSize: '1.0625rem', color: '#0f172a', cursor: 'pointer', lineHeight: 1.3 }}
              >
                {c.title}
              </h3>

              <div style={{ fontSize: '0.75rem', color: '#475569', backgroundColor: '#f8fafc', padding: '0.35rem 0.6rem', borderRadius: '4px', width: 'fit-content' }}>
                {c.category_name}
              </div>

              <div style={{ fontSize: '0.8125rem', color: '#64748b' }}>
                📍 {c.address}
              </div>

              <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                Citizen: <strong>{c.citizen_name}</strong> | Assigned: {c.assigned_at ? new Date(c.assigned_at).toLocaleDateString() : 'Recently'}
              </div>

              {/* Action Buttons */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 'auto', paddingTop: '1rem', borderTop: '1px solid #f1f5f9' }}>
                <button
                  type="button"
                  onClick={() => navigate(`/complaints/${c.id}`)}
                  className="btn btn-secondary"
                  style={{ padding: '0.35rem 0.75rem', fontSize: '0.75rem' }}
                >
                  <span>Full Details</span>
                  <ExternalLink size={12} />
                </button>

                {['Assigned', 'In Progress'].includes(c.status) && (
                  <button
                    type="button"
                    onClick={() => openUpdateModal(c)}
                    className="btn btn-primary"
                    style={{ padding: '0.35rem 0.875rem', fontSize: '0.75rem' }}
                  >
                    <Wrench size={13} />
                    <span>Update Status</span>
                  </button>
                )}
              </div>

            </div>
          ))}
        </div>
      )}

      {/* Quick Progress Update Modal */}
      {selectedComplaint && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ padding: '1.75rem' }}>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.25rem', color: '#0f172a' }}>
              Update Task: {selectedComplaint.complaint_code}
            </h3>
            <p style={{ fontSize: '0.8125rem', color: '#64748b', marginBottom: '1.25rem' }}>
              {selectedComplaint.title}
            </p>

            <form onSubmit={handleUpdateSubmit}>
              <div className="form-group">
                <label className="form-label">Workflow Progress</label>
                <select
                  value={newStatus}
                  onChange={(e) => setNewStatus(e.target.value)}
                  className="form-select"
                >
                  <option value="In Progress">In Progress (Crew Mobilized / Active Repair)</option>
                  <option value="Resolved">Resolved (Work Completed On-Site)</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">
                  Work Remarks {newStatus === 'Resolved' && <span style={{ color: '#ef4444' }}>*</span>}
                </label>
                <textarea
                  rows={3}
                  placeholder="Describe field action taken, repaired components, or schedule..."
                  value={remarks}
                  onChange={(e) => setRemarks(e.target.value)}
                  className="form-textarea"
                  required={newStatus === 'Resolved'}
                />
              </div>

              {newStatus === 'Resolved' && (
                <div className="form-group">
                  <label className="form-label">Attach Completion Proof Photo</label>
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => setResolutionImage(e.target.files[0])}
                    className="form-input"
                  />
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', borderTop: '1px solid #e2e8f0', paddingTop: '1rem' }}>
                <button
                  type="button"
                  onClick={() => setSelectedComplaint(null)}
                  className="btn btn-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updating}
                  className="btn btn-primary"
                >
                  {updating ? 'Saving...' : 'Save Update'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
};

export default StaffDashboard;

