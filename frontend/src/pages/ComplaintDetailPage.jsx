import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api, { API_BASE_URL } from '../services/api';
import {
  MapPin,
  Calendar,
  User,
  Phone,
  Mail,
  Wrench,
  CheckCircle2,
  XCircle,
  ExternalLink,
  ArrowLeft,
  AlertCircle,
  Upload,
  UserCheck,
  Shield,
  Layers,
  Copy,
  Check
} from 'lucide-react';
import StatusBadge, { PriorityBadge } from '../components/StatusBadge';
import ComplaintTimeline from '../components/ComplaintTimeline';

export const ComplaintDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, isCitizen, isStaff, isAdmin } = useAuth();

  const [complaint, setComplaint] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Modals
  const [showStatusModal, setShowStatusModal] = useState(false);
  const [showAssignModal, setShowAssignModal] = useState(false);
  const [showVerifyModal, setShowVerifyModal] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  // Status form state (for Staff & Admin)
  const [newStatus, setNewStatus] = useState('In Progress');
  const [statusRemarks, setStatusRemarks] = useState('');
  const [resolutionPhoto, setResolutionPhoto] = useState(null);

  // Staff assignment state (for Admin)
  const [staffList, setStaffList] = useState([]);
  const [selectedStaffId, setSelectedStaffId] = useState('');
  const [assignPriority, setAssignPriority] = useState('medium');
  const [assignNotes, setAssignNotes] = useState('');

  // Verification state (for Admin)
  const [verifyAction, setVerifyAction] = useState('verify');
  const [verifyRemarks, setVerifyRemarks] = useState('');

  // Reporter phone copy state & Call note state
  const [copySuccess, setCopySuccess] = useState(false);
  const [callNote, setCallNote] = useState('');
  const [submittingCallNote, setSubmittingCallNote] = useState(false);

  const handleCopyPhone = () => {
    if (!complaint?.contact_phone) return;
    navigator.clipboard.writeText(complaint.contact_phone);
    setCopySuccess(true);
    setTimeout(() => setCopySuccess(false), 2000);
  };

  const handleCallNoteSubmit = async (e) => {
    e.preventDefault();
    if (!callNote.trim() || callNote.trim().length < 3) {
      alert("Please enter a call note (at least 3 characters).");
      return;
    }
    try {
      setSubmittingCallNote(true);
      await api.post(`/complaints/${complaint.id}/call-note`, {
        call_note: callNote.trim()
      });
      setCallNote('');
      await fetchComplaintData();
    } catch (err) {
      alert(err.response?.data?.message || "Failed to save call note.");
    } finally {
      setSubmittingCallNote(false);
    }
  };

  const fetchComplaintData = async () => {
    try {
      setLoading(true);
      setError('');
      const res = await api.get(`/complaints/${id}`);
      const data = res.data?.data;
      setComplaint(data?.complaint);
      setHistory(data?.history || []);
      setAssignPriority(data?.complaint?.priority || 'medium');
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to load complaint details.');
    } finally {
      setLoading(false);
    }
  };

  const fetchStaffMembers = async () => {
    if (!isAdmin) return;
    try {
      const res = await api.get('/admin/users?role=staff');
      setStaffList(res.data?.data || []);
      if (res.data?.data?.length > 0) {
        setSelectedStaffId(res.data.data[0].id);
      }
    } catch (e) {
      console.error("Error loading staff list:", e);
    }
  };

  useEffect(() => {
    fetchComplaintData();
    if (isAdmin) {
      fetchStaffMembers();
    }
  }, [id, isAdmin]);

  const handleStatusSubmit = async (e) => {
    e.preventDefault();
    if (newStatus === 'Resolved' && !statusRemarks.trim()) {
      alert("Resolution remarks are required when marking a complaint as resolved.");
      return;
    }

    try {
      setActionLoading(true);
      const formData = new FormData();
      formData.append('status', newStatus);
      formData.append('remarks', statusRemarks.trim());
      if (resolutionPhoto) {
        formData.append('resolution_image', resolutionPhoto);
      }

      await api.post(`/complaints/${complaint.id}/status`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      setShowStatusModal(false);
      setStatusRemarks('');
      setResolutionPhoto(null);
      await fetchComplaintData();
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to update status.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleAssignSubmit = async (e) => {
    e.preventDefault();
    if (!selectedStaffId) {
      alert("Please select a staff technician.");
      return;
    }

    try {
      setActionLoading(true);
      await api.post(`/complaints/${complaint.id}/assign`, {
        staff_id: parseInt(selectedStaffId),
        priority: assignPriority,
        notes: assignNotes.trim()
      });

      setShowAssignModal(false);
      setAssignNotes('');
      await fetchComplaintData();
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to assign staff.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleVerifySubmit = async (e) => {
    e.preventDefault();
    if (verifyAction === 'reject' && !verifyRemarks.trim()) {
      alert("A reason is required when rejecting a complaint.");
      return;
    }

    try {
      setActionLoading(true);
      await api.post(`/complaints/${complaint.id}/verify`, {
        action: verifyAction,
        remarks: verifyRemarks.trim()
      });

      setShowVerifyModal(false);
      setVerifyRemarks('');
      await fetchComplaintData();
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to complete verification.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCloseComplaint = async () => {
    if (!window.confirm("Are you sure you want to officially close this complaint?")) return;
    try {
      setActionLoading(true);
      await api.post(`/complaints/${complaint.id}/close`, {
        remarks: 'Issue resolution verified and officially closed.'
      });
      await fetchComplaintData();
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to close complaint.');
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="container" style={{ paddingTop: '5rem', textAlign: 'center', color: '#64748b' }}>
        <div style={{ width: '36px', height: '36px', border: '3px solid #e2e8f0', borderTopColor: '#0d9488', borderRadius: '50%', animation: 'spin 1s linear infinite', margin: '0 auto 1rem auto' }} />
        Loading complaint details...
        <style>{`@keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }`}</style>
      </div>
    );
  }

  if (error || !complaint) {
    return (
      <div className="container" style={{ maxWidth: '600px', paddingTop: '4rem' }}>
        <div className="card" style={{ padding: '2.5rem', textAlign: 'center' }}>
          <AlertCircle size={40} color="#ef4444" style={{ margin: '0 auto 1rem auto' }} />
          <h2 style={{ fontSize: '1.25rem', marginBottom: '0.5rem' }}>Unable to access complaint</h2>
          <p style={{ color: '#64748b', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
            {error || 'Complaint record does not exist or you do not have permission to view it.'}
          </p>
          <button onClick={() => navigate(-1)} className="btn btn-secondary">
            <ArrowLeft size={16} />
            <span>Go Back</span>
          </button>
        </div>
      </div>
    );
  }

  const isAssignedTechnician = isStaff && complaint.assigned_staff_id === user?.id;
  const canUpdateStatus = (isAdmin || isAssignedTechnician) && ['Assigned', 'In Progress'].includes(complaint.status);
  const canVerify = isAdmin && complaint.status === 'Reported';
  const canAssign = isAdmin && ['Verified', 'Assigned', 'In Progress'].includes(complaint.status);
  const canClose = isAdmin && complaint.status === 'Resolved';

  const mapLink = (complaint.latitude && complaint.longitude)
    ? `https://www.google.com/maps?q=${complaint.latitude},${complaint.longitude}`
    : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(complaint.address)}`;

  return (
    <div className="container" style={{ paddingTop: '2.5rem', paddingBottom: '4rem' }}>
      
      {/* Top Breadcrumb & Action bar */}
      <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1rem', marginBottom: '1.75rem' }}>
        <button
          onClick={() => navigate(-1)}
          className="btn btn-secondary"
          style={{ padding: '0.4rem 0.875rem', fontSize: '0.8125rem' }}
        >
          <ArrowLeft size={15} />
          <span>Back to List</span>
        </button>

        {/* Contextual Action Buttons */}
        <div style={{ display: 'flex', gap: '0.75rem' }}>
          {canVerify && (
            <button
              onClick={() => setShowVerifyModal(true)}
              className="btn btn-primary"
              style={{ backgroundColor: '#0284c7' }}
            >
              <CheckCircle2 size={16} />
              <span>Verify / Reject</span>
            </button>
          )}

          {canAssign && (
            <button
              onClick={() => setShowAssignModal(true)}
              className="btn btn-secondary"
              style={{ borderColor: '#a855f7', color: '#7c3aed' }}
            >
              <UserCheck size={16} />
              <span>{complaint.assigned_staff_id ? 'Reassign Staff' : 'Assign Staff'}</span>
            </button>
          )}

          {canUpdateStatus && (
            <button
              onClick={() => setShowStatusModal(true)}
              className="btn btn-primary"
            >
              <Wrench size={16} />
              <span>Update Progress</span>
            </button>
          )}

          {canClose && (
            <button
              onClick={handleCloseComplaint}
              className="btn btn-primary"
              style={{ backgroundColor: '#0f172a' }}
            >
              <CheckCircle2 size={16} />
              <span>Officially Close Issue</span>
            </button>
          )}
        </div>
      </div>

      {/* Main Grid: Left Details & Right Timeline */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '2rem', alignItems: 'start' }}>
        
        {/* Left Column: Complaint Details */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          
          <div className="card" style={{ padding: '1.75rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.9375rem', fontWeight: 800, color: '#0d9488', letterSpacing: '0.025em' }}>
                {complaint.complaint_code}
              </span>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <PriorityBadge priority={complaint.priority} />
                <StatusBadge status={complaint.status} />
              </div>
            </div>

            <h1 style={{ fontSize: '1.5rem', color: '#0f172a', marginBottom: '0.5rem', lineHeight: 1.3 }}>
              {complaint.title}
            </h1>

            <div style={{ display: 'inline-block', backgroundColor: '#f1f5f9', color: '#475569', fontSize: '0.75rem', fontWeight: 600, padding: '0.2rem 0.6rem', borderRadius: '4px', marginBottom: '1.25rem' }}>
              Category: {complaint.category_name}
            </div>

            <div style={{ fontSize: '0.875rem', color: '#334155', lineHeight: 1.6, whiteSpace: 'pre-wrap', marginBottom: '1.5rem' }}>
              {complaint.description}
            </div>

            {/* Location Box */}
            <div style={{ backgroundColor: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '0.5rem', padding: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#64748b', textTransform: 'uppercase', marginBottom: '0.2rem' }}>
                  Location / Address
                </div>
                <div style={{ fontSize: '0.875rem', color: '#0f172a', fontWeight: 500 }}>
                  📍 {complaint.address}
                </div>
                {complaint.landmark && (
                  <div style={{ fontSize: '0.8125rem', color: '#475569', marginTop: '0.25rem' }}>
                    <strong>Landmark / Directions:</strong> {complaint.landmark}
                  </div>
                )}
                {complaint.latitude && (
                  <div style={{ fontSize: '0.75rem', color: '#0d9488', marginTop: '0.25rem' }}>
                    GPS: {complaint.latitude}, {complaint.longitude}
                  </div>
                )}
              </div>
              <a
                href={mapLink}
                target="_blank"
                rel="noreferrer"
                className="btn btn-secondary"
                style={{ padding: '0.35rem 0.75rem', fontSize: '0.75rem', gap: '0.25rem', flexShrink: 0 }}
              >
                <span>View Map</span>
                <ExternalLink size={12} />
              </a>
            </div>

            {/* Evidence Image */}
            {complaint.image_path && (
              <div style={{ marginTop: '1.5rem' }}>
                <h4 style={{ fontSize: '0.875rem', fontWeight: 700, color: '#0f172a', marginBottom: '0.5rem' }}>
                  Citizen Evidence Photo
                </h4>
                <img
                  src={`${API_BASE_URL}/uploads/${complaint.image_path}`}
                  alt="Citizen Evidence"
                  style={{ width: '100%', maxHeight: '320px', objectFit: 'cover', borderRadius: '0.5rem', border: '1px solid #e2e8f0' }}
                />
              </div>
            )}

            {/* Resolution Photo & Remarks */}
            {complaint.resolution_remarks && (
              <div style={{ marginTop: '1.5rem', backgroundColor: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: '0.5rem', padding: '1.25rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#15803d', fontWeight: 700, fontSize: '0.9375rem', marginBottom: '0.5rem' }}>
                  <CheckCircle2 size={18} />
                  <span>Resolution Details</span>
                </div>
                <p style={{ fontSize: '0.875rem', color: '#166534', lineHeight: 1.5, marginBottom: '0.75rem' }}>
                  {complaint.resolution_remarks}
                </p>
                {complaint.resolution_image_path && (
                  <div>
                    <div style={{ fontSize: '0.75rem', fontWeight: 600, color: '#15803d', marginBottom: '0.35rem' }}>
                      Work Completion Proof Photo:
                    </div>
                    <img
                      src={`${API_BASE_URL}/uploads/${complaint.resolution_image_path}`}
                      alt="Work Completion Proof"
                      style={{ width: '100%', maxHeight: '280px', objectFit: 'cover', borderRadius: '0.5rem', border: '1px solid #86efac' }}
                    />
                  </div>
                )}
              </div>
            )}

            {/* Rejection Reason */}
            {complaint.rejection_reason && (
              <div style={{ marginTop: '1.5rem', backgroundColor: '#fef2f2', border: '1px solid #fecaca', borderRadius: '0.5rem', padding: '1rem', color: '#b91c1c' }}>
                <div style={{ fontWeight: 700, fontSize: '0.875rem', marginBottom: '0.25rem' }}>
                  Rejection Reason:
                </div>
                <p style={{ fontSize: '0.8125rem' }}>{complaint.rejection_reason}</p>
              </div>
            )}
          </div>

          {/* Reporter Contact Information Card */}
          {complaint.contact_phone && (
            <div className="card" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
                <h4 style={{ fontSize: '0.9375rem', fontWeight: 700, color: '#0f172a', margin: 0, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <Phone size={16} color="#0d9488" />
                  <span>Reporter Contact Details</span>
                </h4>
                {complaint.call_consent ? (
                  <span style={{ fontSize: '0.75rem', backgroundColor: '#ccfbf1', color: '#0f766e', fontWeight: 600, padding: '0.2rem 0.5rem', borderRadius: '4px' }}>
                    Call Consent Granted
                  </span>
                ) : (
                  <span style={{ fontSize: '0.75rem', backgroundColor: '#f1f5f9', color: '#64748b', fontWeight: 600, padding: '0.2rem 0.5rem', borderRadius: '4px' }}>
                    No Call Consent
                  </span>
                )}
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '1rem', padding: '0.875rem', backgroundColor: '#f8fafc', borderRadius: '0.5rem', border: '1px solid #e2e8f0' }}>
                <div>
                  <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600, textTransform: 'uppercase', marginBottom: '0.2rem' }}>
                    Reporter phone
                  </div>
                  <div style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a', letterSpacing: '0.02em' }}>
                    {complaint.contact_phone}
                  </div>
                  {complaint.status === 'Closed' && isStaff && complaint.contact_phone.includes('*') && (
                    <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.2rem' }}>
                      Complaint closed: contact number masked for privacy.
                    </div>
                  )}
                </div>

                {complaint.call_consent && !complaint.contact_phone.includes('*') && (
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <a
                      href={`tel:${complaint.contact_phone}`}
                      className="btn btn-primary"
                      style={{ padding: '0.35rem 0.85rem', fontSize: '0.8125rem', display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}
                    >
                      <Phone size={14} />
                      <span>Call</span>
                    </a>
                    <button
                      type="button"
                      onClick={handleCopyPhone}
                      className="btn btn-secondary"
                      style={{ padding: '0.35rem 0.85rem', fontSize: '0.8125rem', display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}
                    >
                      {copySuccess ? <Check size={14} color="#0d9488" /> : <Copy size={14} />}
                      <span>{copySuccess ? 'Copied!' : 'Copy'}</span>
                    </button>
                  </div>
                )}
              </div>

              {/* Optional Call Note recording box for assigned staff or admin */}
              {(isAdmin || (isStaff && complaint.assigned_staff_id === user?.id)) && (
                <form onSubmit={handleCallNoteSubmit} style={{ marginTop: '1.25rem', borderTop: '1px solid #f1f5f9', paddingTop: '1rem' }}>
                  <label className="form-label" style={{ fontSize: '0.8125rem', fontWeight: 600, marginBottom: '0.35rem' }}>
                    Record Phone Call Note (Optional)
                  </label>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <input
                      type="text"
                      value={callNote}
                      onChange={(e) => setCallNote(e.target.value)}
                      placeholder="e.g. Exact address: behind the temple gate, reporter confirmed landmark..."
                      className="form-input"
                      style={{ fontSize: '0.8125rem', padding: '0.45rem 0.75rem', flex: 1 }}
                    />
                    <button
                      type="submit"
                      disabled={submittingCallNote || !callNote.trim()}
                      className="btn btn-primary"
                      style={{ padding: '0.45rem 1rem', fontSize: '0.8125rem', whiteSpace: 'nowrap' }}
                    >
                      {submittingCallNote ? 'Saving...' : 'Save Note'}
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}

          {/* Citizen & Staff Meta Card */}
          <div className="card" style={{ padding: '1.5rem' }}>
            <h4 style={{ fontSize: '0.9375rem', fontWeight: 700, color: '#0f172a', marginBottom: '1rem' }}>
              Assignment & Stakeholders
            </h4>
            
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.25rem', fontSize: '0.8125rem' }}>
              <div>
                <span style={{ color: '#64748b', display: 'block', marginBottom: '0.25rem' }}>Submitted By</span>
                <strong style={{ color: '#0f172a', display: 'block' }}>{complaint.citizen_name}</strong>
                {isAdmin && (
                  <span style={{ color: '#64748b', fontSize: '0.75rem' }}>
                    {complaint.citizen_phone || complaint.citizen_email}
                  </span>
                )}
              </div>

              <div>
                <span style={{ color: '#64748b', display: 'block', marginBottom: '0.25rem' }}>Assigned Technician</span>
                {complaint.assigned_staff_name ? (
                  <>
                    <strong style={{ color: '#0f172a', display: 'block' }}>{complaint.assigned_staff_name}</strong>
                    <span style={{ color: '#0d9488', fontSize: '0.75rem', fontWeight: 600 }}>
                      {complaint.staff_department}
                    </span>
                  </>
                ) : (
                  <span style={{ color: '#94a3b8', fontStyle: 'italic' }}>Pending assignment</span>
                )}
              </div>
            </div>
          </div>

        </div>

        {/* Right Column: Interactive Lifecycle Timeline Stepper & Audit Log */}
        <div>
          <ComplaintTimeline complaint={complaint} history={history} />
        </div>

      </div>

      {/* Modal: Staff Status Update */}
      {showStatusModal && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ padding: '1.75rem' }}>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem', color: '#0f172a' }}>
              Update Resolution Progress
            </h3>
            <p style={{ fontSize: '0.8125rem', color: '#64748b', marginBottom: '1.25rem' }}>
              Record on-site repair progress or submit completion proof.
            </p>

            <form onSubmit={handleStatusSubmit}>
              <div className="form-group">
                <label className="form-label">New Status</label>
                <select
                  value={newStatus}
                  onChange={(e) => setNewStatus(e.target.value)}
                  className="form-select"
                >
                  <option value="In Progress">In Progress (Active Work Underway)</option>
                  <option value="Resolved">Resolved (Repair Successfully Finished)</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">
                  Work Remarks {newStatus === 'Resolved' && <span style={{ color: '#ef4444' }}>*</span>}
                </label>
                <textarea
                  rows={3}
                  placeholder="Detail actions taken, materials replaced, or next steps..."
                  value={statusRemarks}
                  onChange={(e) => setStatusRemarks(e.target.value)}
                  className="form-textarea"
                  required={newStatus === 'Resolved'}
                />
              </div>

              {newStatus === 'Resolved' && (
                <div className="form-group">
                  <label className="form-label">Attach Completion Proof Photo (Optional)</label>
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => setResolutionPhoto(e.target.files[0])}
                    className="form-input"
                  />
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', borderTop: '1px solid #e2e8f0', paddingTop: '1rem' }}>
                <button
                  type="button"
                  onClick={() => setShowStatusModal(false)}
                  className="btn btn-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="btn btn-primary"
                >
                  {actionLoading ? 'Saving...' : 'Save Status Update'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal: Admin Staff Assignment */}
      {showAssignModal && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ padding: '1.75rem' }}>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem', color: '#0f172a' }}>
              Assign Municipal Staff Member
            </h3>
            <p style={{ fontSize: '0.8125rem', color: '#64748b', marginBottom: '1.25rem' }}>
              Route this issue to a verified field crew technician.
            </p>

            <form onSubmit={handleAssignSubmit}>
              <div className="form-group">
                <label className="form-label">Select Staff Technician</label>
                <select
                  value={selectedStaffId}
                  onChange={(e) => setSelectedStaffId(e.target.value)}
                  className="form-select"
                >
                  {staffList.map((st) => (
                    <option key={st.id} value={st.id}>
                      {st.full_name} — {st.department || 'Field Services'} ({st.email})
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Target Priority Level</label>
                <select
                  value={assignPriority}
                  onChange={(e) => setAssignPriority(e.target.value)}
                  className="form-select"
                >
                  <option value="low">Low Priority</option>
                  <option value="medium">Medium Priority</option>
                  <option value="high">High Priority</option>
                  <option value="urgent">Urgent</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Instructions / Notes for Staff (Optional)</label>
                <textarea
                  rows={3}
                  placeholder="e.g. Inspect storm drain blockage on east boundary..."
                  value={assignNotes}
                  onChange={(e) => setAssignNotes(e.target.value)}
                  className="form-textarea"
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', borderTop: '1px solid #e2e8f0', paddingTop: '1rem' }}>
                <button
                  type="button"
                  onClick={() => setShowAssignModal(false)}
                  className="btn btn-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="btn btn-primary"
                >
                  {actionLoading ? 'Assigning...' : 'Confirm Assignment'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal: Admin Verification */}
      {showVerifyModal && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ padding: '1.75rem' }}>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem', color: '#0f172a' }}>
              Administrative Complaint Verification
            </h3>
            <p style={{ fontSize: '0.8125rem', color: '#64748b', marginBottom: '1.25rem' }}>
              Confirm legitimacy or reject out-of-scope complaints.
            </p>

            <form onSubmit={handleVerifySubmit}>
              <div className="form-group">
                <label className="form-label">Decision</label>
                <select
                  value={verifyAction}
                  onChange={(e) => setVerifyAction(e.target.value)}
                  className="form-select"
                >
                  <option value="verify">Approve & Verify (Queue for Staff Assignment)</option>
                  <option value="reject">Reject Complaint (Provide Specific Reason)</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">
                  Remarks / Reason {verifyAction === 'reject' && <span style={{ color: '#ef4444' }}>*</span>}
                </label>
                <textarea
                  rows={3}
                  placeholder={verifyAction === 'reject' ? "e.g. Private society jurisdiction / insufficient location..." : "Optional verification comments..."}
                  value={verifyRemarks}
                  onChange={(e) => setVerifyRemarks(e.target.value)}
                  className="form-textarea"
                  required={verifyAction === 'reject'}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', borderTop: '1px solid #e2e8f0', paddingTop: '1rem' }}>
                <button
                  type="button"
                  onClick={() => setShowVerifyModal(false)}
                  className="btn btn-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className={verifyAction === 'reject' ? 'btn btn-danger' : 'btn btn-primary'}
                >
                  {actionLoading ? 'Processing...' : verifyAction === 'reject' ? 'Reject Complaint' : 'Verify Complaint'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
};

export default ComplaintDetailPage;

