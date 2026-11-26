import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import {
  MapPin,
  Upload,
  AlertCircle,
  CheckCircle2,
  Navigation,
  Image as ImageIcon,
  X,
  ArrowRight,
  ShieldAlert,
  Phone
} from 'lucide-react';
import DuplicateWarningModal from '../components/DuplicateWarningModal';

export const ReportComplaintPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();

  const [categories, setCategories] = useState([]);
  const [formData, setFormData] = useState({
    title: '',
    category_id: '',
    description: '',
    address: '',
    landmark: '',
    contact_phone: '',
    call_consent: false,
    latitude: '',
    longitude: ''
  });

  const [selectedImage, setSelectedImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [locating, setLocating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [formErrors, setFormErrors] = useState({});
  const [generalError, setGeneralError] = useState('');

  // Duplicate detection state
  const [duplicateCandidates, setDuplicateCandidates] = useState([]);
  const [showDuplicateModal, setShowDuplicateModal] = useState(false);
  const [duplicateConfirmed, setDuplicateConfirmed] = useState(false);
  const [duplicateOfId, setDuplicateOfId] = useState(null);

  // Success state
  const [createdComplaint, setCreatedComplaint] = useState(null);

  useEffect(() => {
    const loadCategories = async () => {
      try {
        const res = await api.get('/complaints/categories');
        setCategories(res.data?.data || []);
        if (res.data?.data?.length > 0) {
          setFormData(prev => ({ ...prev, category_id: res.data.data[0].id }));
        }
      } catch (e) {
        console.error("Error loading categories:", e);
      }
    };
    loadCategories();
  }, []);

  // Prefill phone from authenticated citizen profile
  useEffect(() => {
    if (user?.phone) {
      setFormData(prev => ({
        ...prev,
        contact_phone: prev.contact_phone || user.phone
      }));
    }
  }, [user]);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));
    if (formErrors[name]) {
      setFormErrors(prev => ({ ...prev, [name]: null }));
    }
  };

  const handleImageChange = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const allowed = ['image/jpeg', 'image/png', 'image/webp'];
    if (!allowed.includes(file.type)) {
      setFormErrors(prev => ({ ...prev, image: 'Only JPG, PNG, or WEBP images are allowed.' }));
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setFormErrors(prev => ({ ...prev, image: 'Image size exceeds maximum limit of 5MB.' }));
      return;
    }

    setSelectedImage(file);
    setImagePreview(URL.createObjectURL(file));
    setFormErrors(prev => ({ ...prev, image: null }));
  };

  const removeImage = () => {
    setSelectedImage(null);
    setImagePreview(null);
  };

  const detectLocation = () => {
    if (!navigator.geolocation) {
      alert("Geolocation is not supported by your browser.");
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setFormData(prev => ({
          ...prev,
          latitude: pos.coords.latitude.toFixed(6),
          longitude: pos.coords.longitude.toFixed(6)
        }));
        setLocating(false);
      },
      (err) => {
        console.warn("Geolocation error:", err);
        alert("Unable to detect GPS location. You may enter the location manually.");
        setLocating(false);
      },
      { timeout: 10000, enableHighAccuracy: true }
    );
  };

  const validateForm = () => {
    const errors = {};
    if (!formData.title || formData.title.trim().length < 5) {
      errors.title = 'Title must be at least 5 characters.';
    }
    if (!formData.category_id) {
      errors.category_id = 'Please select a complaint category.';
    }
    if (!formData.description || formData.description.trim().length < 10) {
      errors.description = 'Description must be at least 10 characters.';
    }
    if (!formData.address || formData.address.trim().length < 5) {
      errors.address = 'Street location or address is required.';
    }

    // Phone number validation: required for guest, optional for citizen
    const rawPhone = (formData.contact_phone || '').trim();
    if (!user && !rawPhone) {
      errors.contact_phone = 'Phone number is required for guest complaints.';
    } else if (rawPhone) {
      if (/[a-zA-Z]/.test(rawPhone)) {
        errors.contact_phone = 'Phone number cannot contain letters.';
      } else {
        const digits = rawPhone.replace(/\D/g, '');
        let d = digits;
        if (d.length === 12 && d.startsWith('91')) d = d.slice(2);
        else if (d.length === 11 && d.startsWith('0')) d = d.slice(1);

        if (d.length !== 10) {
          errors.contact_phone = 'Please enter a valid 10-digit Indian mobile number.';
        } else if (!['6', '7', '8', '9'].includes(d[0])) {
          errors.contact_phone = 'Indian mobile numbers must start with 6, 7, 8, or 9.';
        } else if (['0000000000', '1234567890', '0123456789'].includes(d) || new Set(d.split('')).size === 1) {
          errors.contact_phone = 'Please enter a valid, active phone number.';
        }
      }
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    setGeneralError('');

    if (!validateForm()) return;

    // Run duplicate pre-check if not already confirmed by citizen
    if (!duplicateConfirmed) {
      try {
        const dupCheckRes = await api.post('/complaints/check-duplicate', {
          category_id: formData.category_id,
          title: formData.title,
          description: formData.description,
          address: formData.address,
          latitude: formData.latitude || null,
          longitude: formData.longitude || null
        });

        const checkData = dupCheckRes.data?.data;
        if (checkData?.has_potential_duplicates && checkData?.candidates?.length > 0) {
          setDuplicateCandidates(checkData.candidates);
          setShowDuplicateModal(true);
          return;
        }
      } catch (err) {
        console.warn("Duplicate pre-check skipped due to network/error:", err);
      }
    }

    // Proceed to create complaint
    submitComplaint(false, null);
  };

  const submitComplaint = async (isDuplicate, dupId) => {
    try {
      setSubmitting(true);
      setShowDuplicateModal(false);

      const payload = new FormData();
      payload.append('title', formData.title.trim());
      payload.append('category_id', formData.category_id);
      payload.append('description', formData.description.trim());
      payload.append('address', formData.address.trim());
      if (formData.landmark?.trim()) payload.append('landmark', formData.landmark.trim());
      if (formData.contact_phone?.trim()) payload.append('contact_phone', formData.contact_phone.trim());
      payload.append('call_consent', formData.call_consent ? '1' : '0');
      if (formData.latitude) payload.append('latitude', formData.latitude);
      if (formData.longitude) payload.append('longitude', formData.longitude);
      if (selectedImage) payload.append('image', selectedImage);

      if (isDuplicate) {
        payload.append('is_potential_duplicate', '1');
        if (dupId) payload.append('duplicate_of_id', dupId);
      }

      const res = await api.post('/complaints', payload, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      setCreatedComplaint(res.data?.data);
    } catch (err) {
      setGeneralError(err.response?.data?.message || 'Failed to submit complaint. Please check your inputs.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleProceedDuplicate = (matchedId) => {
    setDuplicateConfirmed(true);
    setDuplicateOfId(matchedId);
    submitComplaint(true, matchedId);
  };

  // Render Success Screen after successful database insertion
  if (createdComplaint) {
    return (
      <div className="container" style={{ maxWidth: '640px', paddingTop: '4rem', paddingBottom: '4rem' }}>
        <div className="card" style={{ padding: '2.5rem', textAlign: 'center', boxShadow: 'var(--shadow-lg)' }}>
          <div style={{ width: '64px', height: '64px', borderRadius: '50%', backgroundColor: '#ccfbf1', color: '#0d9488', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 1.5rem auto' }}>
            <CheckCircle2 size={36} strokeWidth={2.5} />
          </div>

          <h2 style={{ fontSize: '1.75rem', color: '#0f172a', marginBottom: '0.5rem' }}>
            Complaint Successfully Registered!
          </h2>
          <p style={{ color: '#64748b', fontSize: '0.9375rem', marginBottom: '2rem' }}>
            Your civic issue has been logged into the municipal database and routed to the verification queue.
          </p>

          <div style={{ backgroundColor: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '0.75rem', padding: '1.25rem', marginBottom: '2rem' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '0.35rem' }}>
              Official Tracking Code
            </div>
            <div style={{ fontSize: '1.75rem', fontWeight: 800, color: '#0d9488', letterSpacing: '0.05em' }}>
              {createdComplaint.complaint_code}
            </div>
            <div style={{ fontSize: '0.8125rem', color: '#475569', marginTop: '0.5rem' }}>
              Keep this ID to track real-time resolution updates.
            </div>
          </div>

          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
            <Link to={`/complaints/${createdComplaint.id}`} className="btn btn-primary" style={{ padding: '0.75rem 1.5rem' }}>
              <span>View Complaint Details</span>
              <ArrowRight size={16} />
            </Link>
            <Link to="/dashboard" className="btn btn-secondary" style={{ padding: '0.75rem 1.5rem' }}>
              Go to Dashboard
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ maxWidth: '780px', paddingTop: '2.5rem', paddingBottom: '4rem' }}>
      
      {/* Header */}
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', color: '#0f172a', marginBottom: '0.5rem' }}>
          Report a Local Problem
        </h1>
        <p style={{ color: '#64748b', fontSize: '0.9375rem' }}>
          Fill in the details below. Our smart verification system will route the report to the responsible municipal department.
        </p>
      </div>

      {generalError && (
        <div style={{ backgroundColor: '#fef2f2', border: '1px solid #fecaca', color: '#b91c1c', padding: '0.875rem', borderRadius: '0.5rem', fontSize: '0.875rem', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <AlertCircle size={18} />
          <span>{generalError}</span>
        </div>
      )}

      <div className="card" style={{ padding: '2rem' }}>
        <form onSubmit={handleSubmit}>
          
          {/* Category Selection */}
          <div className="form-group">
            <label className="form-label">
              Problem Category <span style={{ color: '#ef4444' }}>*</span>
            </label>
            <select
              name="category_id"
              value={formData.category_id}
              onChange={handleChange}
              className="form-select"
            >
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name} — {cat.description}
                </option>
              ))}
            </select>
            {formErrors.category_id && <div className="form-error">{formErrors.category_id}</div>}
          </div>

          {/* Problem Title */}
          <div className="form-group">
            <label className="form-label">
              Complaint Title <span style={{ color: '#ef4444' }}>*</span>
            </label>
            <input
              type="text"
              name="title"
              placeholder="e.g. Deep pothole near Sector 4 market crossing"
              value={formData.title}
              onChange={handleChange}
              className="form-input"
            />
            {formErrors.title && <div className="form-error">{formErrors.title}</div>}
          </div>

          {/* Problem Description */}
          <div className="form-group">
            <label className="form-label">
              Detailed Description <span style={{ color: '#ef4444' }}>*</span>
            </label>
            <textarea
              name="description"
              rows={4}
              placeholder="Provide specific details about the issue, severity, duration, and any hazards to pedestrians or vehicular traffic..."
              value={formData.description}
              onChange={handleChange}
              className="form-textarea"
            />
            {formErrors.description && <div className="form-error">{formErrors.description}</div>}
          </div>

          {/* Location / Address */}
          <div className="form-group">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.375rem' }}>
              <label className="form-label" style={{ marginBottom: 0 }}>
                Location / Address <span style={{ color: '#ef4444' }}>*</span>
              </label>
              <button
                type="button"
                onClick={detectLocation}
                disabled={locating}
                className="btn btn-secondary"
                style={{ padding: '0.25rem 0.625rem', fontSize: '0.75rem', gap: '0.35rem' }}
              >
                <Navigation size={13} color="#0d9488" />
                <span>{locating ? 'Detecting GPS...' : 'Use Current GPS'}</span>
              </button>
            </div>
            <input
              type="text"
              name="address"
              placeholder="Street name, house/building number, locality..."
              value={formData.address}
              onChange={handleChange}
              className="form-input"
            />
            {formErrors.address && <div className="form-error">{formErrors.address}</div>}
          </div>

          {/* Landmark or Address Details (Optional) */}
          <div className="form-group">
            <label className="form-label">
              Landmark or address details (Optional)
            </label>
            <input
              type="text"
              name="landmark"
              placeholder="Explain the place in words (e.g. Behind Shiva Temple, near blue water tank, gate 2)..."
              value={formData.landmark}
              onChange={handleChange}
              className="form-input"
            />
          </div>

          {/* Optional GPS Coordinates Preview */}
          {(formData.latitude || formData.longitude) && (
            <div style={{ backgroundColor: '#f0fdfa', border: '1px solid #ccfbf1', borderRadius: '0.5rem', padding: '0.625rem 0.875rem', marginBottom: '1.25rem', fontSize: '0.8125rem', color: '#0f766e', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <MapPin size={16} />
              <span>
                Coordinates Captured: <strong>{formData.latitude}, {formData.longitude}</strong>
              </span>
            </div>
          )}

          {/* Phone Number Field */}
          <div className="form-group">
            <label className="form-label">
              Phone number {!user && <span style={{ color: '#ef4444' }}>*</span>}
            </label>
            <input
              type="tel"
              name="contact_phone"
              placeholder="e.g. +91 98765 43210 or 9876543210"
              value={formData.contact_phone}
              onChange={handleChange}
              className="form-input"
            />
            <p style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.35rem', lineHeight: 1.4 }}>
              Your number is shared only with the staff handling your complaint, so they can call you if they need the exact address.
            </p>
            {formErrors.contact_phone && <div className="form-error">{formErrors.contact_phone}</div>}
          </div>

          {/* Call Consent Checkbox */}
          <div className="form-group" style={{ marginBottom: '1.25rem' }}>
            <label style={{ display: 'flex', alignItems: 'flex-start', gap: '0.625rem', cursor: 'pointer', fontSize: '0.875rem', color: '#1e293b' }}>
              <input
                type="checkbox"
                name="call_consent"
                checked={formData.call_consent}
                onChange={handleChange}
                style={{ marginTop: '0.2rem', accentColor: '#0d9488', width: '1.1rem', height: '1.1rem' }}
              />
              <span>
                I agree that staff may call me about this complaint.
              </span>
            </label>
          </div>

          {/* Supporting Evidence Image Upload */}
          <div className="form-group">
            <label className="form-label">
              Supporting Photo / Evidence (Optional, max 5MB)
            </label>
            
            {!imagePreview ? (
              <label
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                  padding: '2rem 1rem',
                  border: '2px dashed #cbd5e1',
                  borderRadius: '0.75rem',
                  backgroundColor: '#f8fafc',
                  cursor: 'pointer',
                  transition: 'border-color 0.15s'
                }}
              >
                <div style={{ width: '42px', height: '42px', borderRadius: '50%', backgroundColor: '#e2e8f0', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748b', marginBottom: '0.5rem' }}>
                  <Upload size={20} />
                </div>
                <span style={{ fontSize: '0.875rem', fontWeight: 600, color: '#0f172a' }}>
                  Click to upload photo
                </span>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.25rem' }}>
                  Supported formats: JPG, PNG, WEBP (Max 5MB)
                </span>
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={handleImageChange}
                  style={{ display: 'none' }}
                />
              </label>
            ) : (
              <div style={{ position: 'relative', width: 'fit-content' }}>
                <img
                  src={imagePreview}
                  alt="Preview"
                  style={{ width: '220px', height: '140px', objectFit: 'cover', borderRadius: '0.5rem', border: '1px solid #e2e8f0' }}
                />
                <button
                  type="button"
                  onClick={removeImage}
                  style={{
                    position: 'absolute',
                    top: '-8px',
                    right: '-8px',
                    backgroundColor: '#ef4444',
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: '50%',
                    width: '24px',
                    height: '24px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    boxShadow: '0 2px 4px rgba(0,0,0,0.2)'
                  }}
                >
                  <X size={14} />
                </button>
              </div>
            )}
            {formErrors.image && <div className="form-error">{formErrors.image}</div>}
          </div>

          {/* Form Actions */}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '1rem', borderTop: '1px solid #e2e8f0', paddingTop: '1.5rem', marginTop: '2rem' }}>
            <Link to="/dashboard" className="btn btn-secondary">
              Cancel
            </Link>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
              style={{ padding: '0.625rem 1.75rem' }}
            >
              {submitting ? 'Submitting...' : 'Submit Complaint'}
            </button>
          </div>

        </form>
      </div>

      {/* Duplicate Warning Modal */}
      <DuplicateWarningModal
        isOpen={showDuplicateModal}
        candidates={duplicateCandidates}
        onCancel={() => setShowDuplicateModal(false)}
        onProceedAnyway={handleProceedDuplicate}
        onViewCandidate={(id) => window.open(`/complaints/${id}`, '_blank')}
      />

    </div>
  );
};

export default ReportComplaintPage;

