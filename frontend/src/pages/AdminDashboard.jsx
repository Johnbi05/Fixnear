import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import api from '../services/api';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid
} from 'recharts';
import {
  LayoutDashboard,
  FileText,
  Users,
  Tag,
  Download,
  PlusCircle,
  Search,
  CheckCircle2,
  XCircle,
  UserCheck,
  AlertTriangle,
  ExternalLink,
  ChevronRight,
  ShieldAlert,
  Clock,
  Sparkles
} from 'lucide-react';
import StatusBadge, { PriorityBadge } from '../components/StatusBadge';

const COLORS = ['#0d9488', '#0284c7', '#8b5cf6', '#f59e0b', '#10b981', '#64748b', '#ef4444'];

export const AdminDashboard = () => {
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState('analytics'); // 'analytics', 'complaints', 'users', 'categories'
  const [kpis, setKpis] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [complaints, setComplaints] = useState([]);
  const [users, setUsers] = useState([]);
  const [pendingStaff, setPendingStaff] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters for complaints tab
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [priorityFilter, setPriorityFilter] = useState('all');
  const [pagination, setPagination] = useState({ page: 1, limit: 12, total: 0, total_pages: 1 });

  // Modals
  const [showCreateStaffModal, setShowCreateStaffModal] = useState(false);
  const [showAddCategoryModal, setShowAddCategoryModal] = useState(false);
  const [showVerifyModal, setShowVerifyModal] = useState(false);
  const [showAssignModal, setShowAssignModal] = useState(false);
  const [activeComplaint, setActiveComplaint] = useState(null);

  // Form states
  const [newStaffData, setNewStaffData] = useState({
    full_name: '',
    email: '',
    password: '',
    phone: '',
    department: 'Roads & Infrastructure'
  });
  const [newCategoryData, setNewCategoryData] = useState({
    name: '',
    description: '',
    default_priority: 'medium'
  });
  const [verifyDecision, setVerifyDecision] = useState({ action: 'verify', remarks: '' });
  const [assignData, setAssignData] = useState({ staff_id: '', priority: 'medium', notes: '' });

  const fetchKpisAndAnalytics = async () => {
    try {
      const [kpiRes, anaRes] = await Promise.all([
        api.get('/admin/dashboard'),
        api.get('/admin/analytics')
      ]);
      setKpis(kpiRes.data?.data);
      setAnalytics(anaRes.data?.data);
    } catch (e) {
      console.error("Error fetching analytics:", e);
    }
  };

  const fetchComplaints = async () => {
    try {
      const params = {
        page: pagination.page,
        limit: pagination.limit
      };
      if (searchQuery.trim()) params.q = searchQuery.trim();
      if (statusFilter !== 'all') params.status = statusFilter;
      if (categoryFilter !== 'all') params.category_id = categoryFilter;
      if (priorityFilter !== 'all') params.priority = priorityFilter;

      const res = await api.get('/complaints', { params });
      setComplaints(res.data?.data?.complaints || []);
      if (res.data?.data?.pagination) {
        setPagination(prev => ({
          ...prev,
          total: res.data.data.pagination.total,
          total_pages: res.data.data.pagination.total_pages
        }));
      }
    } catch (e) {
      console.error("Error fetching complaints table:", e);
    }
  };

  const fetchUsers = async () => {
    try {
      const res = await api.get('/admin/users');
      setUsers(res.data?.data || []);
    } catch (e) {
      console.error("Error fetching users:", e);
    }
  };

  const fetchPendingStaff = async () => {
    try {
      const res = await api.get('/admin/staff/pending');
      setPendingStaff(res.data?.data?.pending_staff || []);
    } catch (e) {
      console.error("Error fetching pending staff:", e);
    }
  };

  const handleApproveStaff = async (uid) => {
    try {
      await api.put(`/admin/staff/${uid}/approve`);
      await Promise.all([fetchUsers(), fetchPendingStaff()]);
      alert("Staff account approved and activated.");
    } catch (err) {
      alert(err.response?.data?.message || "Failed to approve staff.");
    }
  };

  const handleRejectStaff = async (uid) => {
    if (!window.confirm("Are you sure you want to reject this staff request?")) return;
    try {
      await api.put(`/admin/staff/${uid}/reject`);
      await Promise.all([fetchUsers(), fetchPendingStaff()]);
      alert("Staff request has been rejected.");
    } catch (err) {
      alert(err.response?.data?.message || "Failed to reject staff.");
    }
  };

  const fetchCategories = async () => {
    try {
      const res = await api.get('/admin/categories');
      setCategories(res.data?.data || []);
    } catch (e) {
      console.error("Error fetching categories:", e);
    }
  };

  const loadAllData = async () => {
    setLoading(true);
    await Promise.all([
      fetchKpisAndAnalytics(),
      fetchComplaints(),
      fetchUsers(),
      fetchPendingStaff(),
      fetchCategories()
    ]);
    setLoading(false);
  };

  useEffect(() => {
    loadAllData();
  }, []);

  useEffect(() => {
    if (activeTab === 'complaints') {
      fetchComplaints();
    }
  }, [statusFilter, categoryFilter, priorityFilter, pagination.page]);

  const handleExportCsv = () => {
    window.open(`${api.defaults.baseURL}/admin/export/csv`, '_blank');
  };

  const handleCreateStaff = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/users', {
        ...newStaffData,
        role: 'staff'
      });
      setShowCreateStaffModal(false);
      setNewStaffData({ full_name: '', email: '', password: '', phone: '', department: 'Roads & Infrastructure' });
      await fetchUsers();
      alert("New municipal staff member registered successfully.");
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to create staff account.');
    }
  };

  const handleAddCategory = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/categories', newCategoryData);
      setShowAddCategoryModal(false);
      setNewCategoryData({ name: '', description: '', default_priority: 'medium' });
      await fetchCategories();
      alert("New complaint category created.");
    } catch (err) {
      alert(err.response?.data?.message || 'Failed to create category.');
    }
  };

  const toggleUserActive = async (uid) => {
    try {
      await api.put(`/admin/users/${uid}/toggle-active`);
      await fetchUsers();
    } catch (err) {
      alert("Failed to toggle status.");
    }
  };

  const openVerifyModal = (comp) => {
    setActiveComplaint(comp);
    setVerifyDecision({ action: 'verify', remarks: '' });
    setShowVerifyModal(true);
  };

  const handleVerifySubmit = async (e) => {
    e.preventDefault();
    if (verifyDecision.action === 'reject' && !verifyDecision.remarks.trim()) {
      alert("A reason is required when rejecting a complaint.");
      return;
    }
    try {
      await api.post(`/complaints/${activeComplaint.id}/verify`, verifyDecision);
      setShowVerifyModal(false);
      await loadAllData();
    } catch (err) {
      alert(err.response?.data?.message || 'Verification failed.');
    }
  };

  const openAssignModal = (comp) => {
    setActiveComplaint(comp);
    const staffMembers = users.filter(u => u.role === 'staff' && u.is_active);
    setAssignData({
      staff_id: staffMembers[0]?.id || '',
      priority: comp.priority || 'medium',
      notes: ''
    });
    setShowAssignModal(true);
  };

  const handleAssignSubmit = async (e) => {
    e.preventDefault();
    if (!assignData.staff_id) {
      alert("Please select a staff member.");
      return;
    }
    try {
      await api.post(`/complaints/${activeComplaint.id}/assign`, {
        staff_id: parseInt(assignData.staff_id),
        priority: assignData.priority,
        notes: assignData.notes.trim()
      });
      setShowAssignModal(false);
      await loadAllData();
    } catch (err) {
      alert(err.response?.data?.message || 'Assignment failed.');
    }
  };

  const staffUsers = users.filter(u => u.role === 'staff' && u.is_active);

  return (
    <div className="container" style={{ paddingTop: '2.5rem', paddingBottom: '4rem' }}>
      
      {/* Header & Quick Actions */}
      <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1rem', marginBottom: '2rem' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', color: '#0f172a', marginBottom: '0.25rem' }}>
            Municipal Administrator Console
          </h1>
          <p style={{ color: '#64748b', fontSize: '0.875rem' }}>
            City-wide grievance workflow orchestration, verification, staff allocation, and civic analytics.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.75rem' }}>
          <button
            onClick={handleExportCsv}
            className="btn btn-secondary"
            style={{ padding: '0.5rem 1rem', fontSize: '0.8125rem' }}
          >
            <Download size={15} />
            <span>Export CSV Report</span>
          </button>
          <button
            onClick={() => setShowCreateStaffModal(true)}
            className="btn btn-primary"
            style={{ padding: '0.5rem 1rem', fontSize: '0.8125rem' }}
          >
            <PlusCircle size={15} />
            <span>Create Staff User</span>
          </button>
        </div>
      </div>

      {/* Primary KPI Ribbon */}
      {kpis && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
          <div className="card" style={{ padding: '1rem', borderLeft: '4px solid #0d9488' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>Total Complaints</span>
            <div style={{ fontSize: '1.625rem', fontWeight: 800, color: '#0f172a' }}>{kpis.total}</div>
          </div>
          <div className="card" style={{ padding: '1rem', borderLeft: '4px solid #f59e0b' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>Reported (Unverified)</span>
            <div style={{ fontSize: '1.625rem', fontWeight: 800, color: '#d97706' }}>{kpis.reported}</div>
          </div>
          <div className="card" style={{ padding: '1rem', borderLeft: '4px solid #0284c7' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>Verified</span>
            <div style={{ fontSize: '1.625rem', fontWeight: 800, color: '#0284c7' }}>{kpis.verified}</div>
          </div>
          <div className="card" style={{ padding: '1rem', borderLeft: '4px solid #8b5cf6' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>Assigned</span>
            <div style={{ fontSize: '1.625rem', fontWeight: 800, color: '#7c3aed' }}>{kpis.assigned}</div>
          </div>
          <div className="card" style={{ padding: '1rem', borderLeft: '4px solid #06b6d4' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>In Progress</span>
            <div style={{ fontSize: '1.625rem', fontWeight: 800, color: '#0891b2' }}>{kpis.in_progress}</div>
          </div>
          <div className="card" style={{ padding: '1rem', borderLeft: '4px solid #10b981' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>Resolved / Closed</span>
            <div style={{ fontSize: '1.625rem', fontWeight: 800, color: '#059669' }}>{kpis.resolved + kpis.closed}</div>
          </div>
        </div>
      )}

      {/* Tabs Navigation */}
      <div style={{ display: 'flex', gap: '0.5rem', borderBottom: '1px solid #e2e8f0', marginBottom: '2rem' }}>
        <button
          onClick={() => setActiveTab('analytics')}
          style={{
            padding: '0.75rem 1.25rem',
            border: 'none',
            background: 'none',
            fontSize: '0.875rem',
            fontWeight: activeTab === 'analytics' ? 700 : 500,
            color: activeTab === 'analytics' ? '#0d9488' : '#64748b',
            borderBottom: activeTab === 'analytics' ? '2px solid #0d9488' : 'none',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem'
          }}
        >
          <LayoutDashboard size={16} />
          <span>Operational Analytics</span>
        </button>

        <button
          onClick={() => setActiveTab('complaints')}
          style={{
            padding: '0.75rem 1.25rem',
            border: 'none',
            background: 'none',
            fontSize: '0.875rem',
            fontWeight: activeTab === 'complaints' ? 700 : 500,
            color: activeTab === 'complaints' ? '#0d9488' : '#64748b',
            borderBottom: activeTab === 'complaints' ? '2px solid #0d9488' : 'none',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem'
          }}
        >
          <FileText size={16} />
          <span>Complaints Master Table</span>
        </button>

        <button
          onClick={() => setActiveTab('users')}
          style={{
            padding: '0.75rem 1.25rem',
            border: 'none',
            background: 'none',
            fontSize: '0.875rem',
            fontWeight: activeTab === 'users' ? 700 : 500,
            color: activeTab === 'users' ? '#0d9488' : '#64748b',
            borderBottom: activeTab === 'users' ? '2px solid #0d9488' : 'none',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem'
          }}
        >
          <Users size={16} />
          <span>User Directory</span>
          {pendingStaff.length > 0 && (
            <span
              style={{
                backgroundColor: '#ef4444',
                color: '#ffffff',
                borderRadius: '9999px',
                padding: '0.1rem 0.45rem',
                fontSize: '0.6875rem',
                fontWeight: 700
              }}
            >
              {pendingStaff.length}
            </span>
          )}
        </button>

        <button
          onClick={() => setActiveTab('categories')}
          style={{
            padding: '0.75rem 1.25rem',
            border: 'none',
            background: 'none',
            fontSize: '0.875rem',
            fontWeight: activeTab === 'categories' ? 700 : 500,
            color: activeTab === 'categories' ? '#0d9488' : '#64748b',
            borderBottom: activeTab === 'categories' ? '2px solid #0d9488' : 'none',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem'
          }}
        >
          <Tag size={16} />
          <span>Civic Categories</span>
        </button>
      </div>

      {/* TAB 1: ANALYTICS (Recharts) */}
      {activeTab === 'analytics' && analytics && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
          
          {/* Charts Row 1: 7-Day Trend & Category Breakdown */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))', gap: '1.5rem' }}>
            
            {/* 7-Day Ingestion Trend */}
            <div className="card" style={{ padding: '1.5rem' }}>
              <h3 style={{ fontSize: '1rem', color: '#0f172a', marginBottom: '1rem' }}>
                7-Day Complaint Volume Trend
              </h3>
              <div style={{ height: '260px' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={analytics.trend_7_days}>
                    <defs>
                      <linearGradient id="colorTrend" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#0d9488" stopOpacity={0.4}/>
                        <stop offset="95%" stopColor="#0d9488" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis dataKey="date" stroke="#64748b" fontSize={12} />
                    <YAxis allowDecimals={false} stroke="#64748b" fontSize={12} />
                    <Tooltip />
                    <Area type="monotone" dataKey="complaints" stroke="#0d9488" strokeWidth={2.5} fillOpacity={1} fill="url(#colorTrend)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Complaints by Civic Category */}
            <div className="card" style={{ padding: '1.5rem' }}>
              <h3 style={{ fontSize: '1rem', color: '#0f172a', marginBottom: '1rem' }}>
                Complaints by Category Distribution
              </h3>
              <div style={{ height: '260px' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.by_category} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis type="number" allowDecimals={false} stroke="#64748b" fontSize={12} />
                    <YAxis dataKey="category" type="category" width={110} stroke="#64748b" fontSize={11} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#0284c7" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

          </div>

          {/* Charts Row 2: Staff Workload Allocation & Status Distribution */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))', gap: '1.5rem' }}>
            
            {/* Staff Workload */}
            <div className="card" style={{ padding: '1.5rem' }}>
              <h3 style={{ fontSize: '1rem', color: '#0f172a', marginBottom: '1rem' }}>
                Staff Workload & Performance
              </h3>
              <div style={{ height: '260px' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.staff_workload}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis dataKey="staff_name" stroke="#64748b" fontSize={11} />
                    <YAxis allowDecimals={false} stroke="#64748b" fontSize={12} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="total_assigned" fill="#a855f7" name="Total Assigned" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="resolved" fill="#10b981" name="Completed" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Status Breakdown Pie */}
            <div className="card" style={{ padding: '1.5rem' }}>
              <h3 style={{ fontSize: '1rem', color: '#0f172a', marginBottom: '1rem' }}>
                Complaint Status Breakdown
              </h3>
              <div style={{ height: '260px' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={analytics.by_status}
                      dataKey="count"
                      nameKey="status"
                      cx="50%"
                      cy="50%"
                      outerRadius={85}
                      label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                      fontSize={11}
                    >
                      {analytics.by_status.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

          </div>

        </div>
      )}

      {/* TAB 2: COMPLAINTS MASTER TABLE */}
      {activeTab === 'complaints' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          
          {/* Filter Bar */}
          <div className="card" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1rem', alignItems: 'center' }}>
              
              <div style={{ flex: '1 1 240px', position: 'relative' }}>
                <input
                  type="text"
                  placeholder="Search code, title, address..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="form-input"
                  style={{ paddingLeft: '2.5rem' }}
                />
                <Search size={16} style={{ position: 'absolute', left: '0.875rem', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
              </div>

              <div style={{ width: '160px' }}>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="form-select"
                >
                  <option value="all">All Statuses</option>
                  <option value="Reported">Reported (Unverified)</option>
                  <option value="Verified">Verified</option>
                  <option value="Assigned">Assigned</option>
                  <option value="In Progress">In Progress</option>
                  <option value="Resolved">Resolved</option>
                  <option value="Closed">Closed</option>
                  <option value="Rejected">Rejected</option>
                </select>
              </div>

              <div style={{ width: '170px' }}>
                <select
                  value={categoryFilter}
                  onChange={(e) => setCategoryFilter(e.target.value)}
                  className="form-select"
                >
                  <option value="all">All Categories</option>
                  {categories.map(cat => (
                    <option key={cat.id} value={cat.id}>{cat.name}</option>
                  ))}
                </select>
              </div>

              <button onClick={fetchComplaints} className="btn btn-secondary">
                Filter
              </button>
            </div>
          </div>

          {/* Master Table */}
          <div className="card" style={{ overflow: 'hidden' }}>
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
                <thead style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontWeight: 600, fontSize: '0.75rem', textTransform: 'uppercase' }}>
                  <tr>
                    <th style={{ padding: '0.875rem 1rem' }}>Code</th>
                    <th style={{ padding: '0.875rem 1rem' }}>Title & Citizen</th>
                    <th style={{ padding: '0.875rem 1rem' }}>Category</th>
                    <th style={{ padding: '0.875rem 1rem' }}>Status</th>
                    <th style={{ padding: '0.875rem 1rem' }}>Assigned Staff</th>
                    <th style={{ padding: '0.875rem 1rem', textAlign: 'right' }}>Workflow Action</th>
                  </tr>
                </thead>
                <tbody>
                  {complaints.map((c) => (
                    <tr key={c.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                      <td style={{ padding: '1rem', fontWeight: 700, color: '#0d9488' }}>
                        <Link to={`/complaints/${c.id}`} style={{ color: '#0d9488', textDecoration: 'none' }}>
                          {c.complaint_code}
                        </Link>
                      </td>
                      <td style={{ padding: '1rem' }}>
                        <div style={{ fontWeight: 600, color: '#0f172a' }}>{c.title}</div>
                        <div style={{ fontSize: '0.75rem', color: '#64748b' }}>By: {c.citizen_name}</div>
                      </td>
                      <td style={{ padding: '1rem', color: '#475569' }}>
                        {c.category_name}
                      </td>
                      <td style={{ padding: '1rem' }}>
                        <StatusBadge status={c.status} />
                      </td>
                      <td style={{ padding: '1rem', fontSize: '0.8125rem' }}>
                        {c.assigned_staff_name ? (
                          <span style={{ fontWeight: 600, color: '#0f172a' }}>{c.assigned_staff_name}</span>
                        ) : (
                          <span style={{ color: '#94a3b8', fontStyle: 'italic' }}>Unassigned</span>
                        )}
                      </td>
                      <td style={{ padding: '1rem', textAlign: 'right' }}>
                        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem' }}>
                          {c.status === 'Reported' && (
                            <button
                              onClick={() => openVerifyModal(c)}
                              className="btn btn-secondary"
                              style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem', color: '#0284c7' }}
                            >
                              Verify
                            </button>
                          )}
                          {['Verified', 'Assigned'].includes(c.status) && (
                            <button
                              onClick={() => openAssignModal(c)}
                              className="btn btn-secondary"
                              style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem', color: '#7c3aed' }}
                            >
                              Assign
                            </button>
                          )}
                          <Link
                            to={`/complaints/${c.id}`}
                            className="btn btn-secondary"
                            style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem' }}
                          >
                            Details
                          </Link>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination footer */}
            <div style={{ padding: '1rem', borderTop: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '0.8125rem', color: '#64748b' }}>
                Total: {pagination.total} complaints
              </span>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button
                  disabled={pagination.page <= 1}
                  onClick={() => setPagination(prev => ({ ...prev, page: prev.page - 1 }))}
                  className="btn btn-secondary"
                  style={{ padding: '0.35rem 0.75rem', fontSize: '0.75rem' }}
                >
                  Previous
                </button>
                <button
                  disabled={pagination.page >= pagination.total_pages}
                  onClick={() => setPagination(prev => ({ ...prev, page: prev.page + 1 }))}
                  className="btn btn-secondary"
                  style={{ padding: '0.35rem 0.75rem', fontSize: '0.75rem' }}
                >
                  Next
                </button>
              </div>
            </div>
          </div>

        </div>
      )}

      {/* TAB 3: USER MANAGEMENT */}
      {activeTab === 'users' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          
          {/* Pending Staff Requests Section */}
          <div className="card" style={{ padding: '1.25rem', borderLeft: pendingStaff.length > 0 ? '4px solid #f59e0b' : '1px solid #e2e8f0' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: pendingStaff.length > 0 ? '1rem' : 0 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <UserCheck size={18} color={pendingStaff.length > 0 ? '#d97706' : '#64748b'} />
                <h3 style={{ fontSize: '1rem', color: '#0f172a', fontWeight: 700 }}>
                  Pending Staff Registration Requests
                </h3>
                <span
                  style={{
                    backgroundColor: pendingStaff.length > 0 ? '#fef3c7' : '#f1f5f9',
                    color: pendingStaff.length > 0 ? '#b45309' : '#64748b',
                    fontSize: '0.75rem',
                    fontWeight: 700,
                    padding: '0.15rem 0.5rem',
                    borderRadius: '9999px'
                  }}
                >
                  {pendingStaff.length} Pending
                </span>
              </div>
            </div>

            {pendingStaff.length === 0 ? (
              <p style={{ color: '#64748b', fontSize: '0.8125rem', margin: 0 }}>
                No pending staff applications awaiting review.
              </p>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8125rem' }}>
                  <thead style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontSize: '0.75rem', textTransform: 'uppercase' }}>
                    <tr>
                      <th style={{ padding: '0.625rem 0.875rem' }}>Applicant Name</th>
                      <th style={{ padding: '0.625rem 0.875rem' }}>Email Address</th>
                      <th style={{ padding: '0.625rem 0.875rem' }}>Phone</th>
                      <th style={{ padding: '0.625rem 0.875rem' }}>Department</th>
                      <th style={{ padding: '0.625rem 0.875rem' }}>Requested On</th>
                      <th style={{ padding: '0.625rem 0.875rem', textAlign: 'right' }}>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pendingStaff.map((req) => (
                      <tr key={req.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                        <td style={{ padding: '0.75rem 0.875rem', fontWeight: 600, color: '#0f172a' }}>
                          {req.full_name || req.name}
                        </td>
                        <td style={{ padding: '0.75rem 0.875rem', color: '#475569' }}>
                          {req.email}
                        </td>
                        <td style={{ padding: '0.75rem 0.875rem', color: '#64748b' }}>
                          {req.phone || '—'}
                        </td>
                        <td style={{ padding: '0.75rem 0.875rem' }}>
                          <span style={{ backgroundColor: '#e0f2fe', color: '#0369a1', padding: '0.15rem 0.45rem', borderRadius: '4px', fontWeight: 600, fontSize: '0.75rem' }}>
                            {req.department || 'General'}
                          </span>
                        </td>
                        <td style={{ padding: '0.75rem 0.875rem', color: '#64748b' }}>
                          {req.created_at ? new Date(req.created_at).toLocaleDateString() : 'Recent'}
                        </td>
                        <td style={{ padding: '0.75rem 0.875rem', textAlign: 'right' }}>
                          <div style={{ display: 'flex', gap: '0.4rem', justifyContent: 'flex-end' }}>
                            <button
                              type="button"
                              onClick={() => handleApproveStaff(req.id)}
                              className="btn btn-primary"
                              style={{ padding: '0.25rem 0.625rem', fontSize: '0.75rem', backgroundColor: '#16a34a', borderColor: '#16a34a' }}
                            >
                              Approve
                            </button>
                            <button
                              type="button"
                              onClick={() => handleRejectStaff(req.id)}
                              className="btn btn-secondary"
                              style={{ padding: '0.25rem 0.625rem', fontSize: '0.75rem', color: '#b91c1c', borderColor: '#fca5a5' }}
                            >
                              Reject
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Main User Directory */}
          <div className="card" style={{ overflow: 'hidden' }}>
            <div style={{ padding: '1.25rem', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ fontSize: '1rem', color: '#0f172a' }}>Platform User Directory</h3>
              <button
                onClick={() => setShowCreateStaffModal(true)}
                className="btn btn-primary"
                style={{ padding: '0.4rem 0.875rem', fontSize: '0.8125rem' }}
              >
                <PlusCircle size={15} />
                <span>New Staff Account</span>
              </button>
            </div>

            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
                <thead style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontSize: '0.75rem', textTransform: 'uppercase' }}>
                  <tr>
                    <th style={{ padding: '0.875rem 1rem' }}>User Name</th>
                    <th style={{ padding: '0.875rem 1rem' }}>Email Address</th>
                    <th style={{ padding: '0.875rem 1rem' }}>Role</th>
                    <th style={{ padding: '0.875rem 1rem' }}>Department</th>
                    <th style={{ padding: '0.875rem 1rem' }}>Approval</th>
                    <th style={{ padding: '0.875rem 1rem' }}>Status</th>
                    <th style={{ padding: '0.875rem 1rem', textAlign: 'right' }}>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                      <td style={{ padding: '1rem', fontWeight: 600, color: '#0f172a' }}>
                        {u.full_name}
                      </td>
                      <td style={{ padding: '1rem', color: '#475569' }}>
                        {u.email}
                      </td>
                      <td style={{ padding: '1rem' }}>
                        <span
                          style={{
                            fontSize: '0.75rem',
                            fontWeight: 700,
                            padding: '0.2rem 0.5rem',
                            borderRadius: '4px',
                            textTransform: 'capitalize',
                            backgroundColor: u.role === 'admin' ? '#ede9fe' : u.role === 'staff' ? '#e0f2fe' : '#f1f5f9',
                            color: u.role === 'admin' ? '#6d28d9' : u.role === 'staff' ? '#0369a1' : '#475569'
                          }}
                        >
                          {u.role}
                        </span>
                      </td>
                      <td style={{ padding: '1rem', color: '#64748b' }}>
                        {u.department || '—'}
                      </td>
                      <td style={{ padding: '1rem' }}>
                        <span
                          style={{
                            fontSize: '0.75rem',
                            fontWeight: 600,
                            padding: '0.15rem 0.45rem',
                            borderRadius: '4px',
                            backgroundColor:
                              u.approval_status === 'pending'
                                ? '#fef3c7'
                                : u.approval_status === 'rejected'
                                ? '#fee2e2'
                                : '#f0fdf4',
                            color:
                              u.approval_status === 'pending'
                                ? '#b45309'
                                : u.approval_status === 'rejected'
                                ? '#b91c1c'
                                : '#15803d'
                          }}
                        >
                          {u.approval_status ? u.approval_status.charAt(0).toUpperCase() + u.approval_status.slice(1) : 'Approved'}
                        </span>
                      </td>
                      <td style={{ padding: '1rem' }}>
                        <span style={{ fontSize: '0.75rem', fontWeight: 600, color: u.is_active ? '#15803d' : '#b91c1c' }}>
                          {u.is_active ? '● Active' : '○ Inactive'}
                        </span>
                      </td>
                      <td style={{ padding: '1rem', textAlign: 'right' }}>
                        {u.role !== 'admin' && (
                          <button
                            onClick={() => toggleUserActive(u.id)}
                            className="btn btn-secondary"
                            style={{ padding: '0.25rem 0.625rem', fontSize: '0.75rem' }}
                          >
                            {u.is_active ? 'Deactivate' : 'Activate'}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: CIVIC CATEGORIES */}
      {activeTab === 'categories' && (
        <div className="card" style={{ overflow: 'hidden' }}>
          <div style={{ padding: '1.25rem', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ fontSize: '1rem', color: '#0f172a' }}>Municipal Issue Categories</h3>
            <button
              onClick={() => setShowAddCategoryModal(true)}
              className="btn btn-primary"
              style={{ padding: '0.4rem 0.875rem', fontSize: '0.8125rem' }}
            >
              <PlusCircle size={15} />
              <span>Add New Category</span>
            </button>
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
              <thead style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontSize: '0.75rem', textTransform: 'uppercase' }}>
                <tr>
                  <th style={{ padding: '0.875rem 1rem' }}>Category Name</th>
                  <th style={{ padding: '0.875rem 1rem' }}>Scope / Description</th>
                  <th style={{ padding: '0.875rem 1rem' }}>Default Priority</th>
                  <th style={{ padding: '0.875rem 1rem' }}>Total Complaints</th>
                  <th style={{ padding: '0.875rem 1rem' }}>Status</th>
                </tr>
              </thead>
              <tbody>
                {categories.map((cat) => (
                  <tr key={cat.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                    <td style={{ padding: '1rem', fontWeight: 700, color: '#0f172a' }}>
                      {cat.name}
                    </td>
                    <td style={{ padding: '1rem', color: '#64748b' }}>
                      {cat.description || 'General civic maintenance'}
                    </td>
                    <td style={{ padding: '1rem' }}>
                      <PriorityBadge priority={cat.default_priority} />
                    </td>
                    <td style={{ padding: '1rem', fontWeight: 600, color: '#0d9488' }}>
                      {cat.complaint_count || 0} issues
                    </td>
                    <td style={{ padding: '1rem' }}>
                      <span style={{ fontSize: '0.75rem', fontWeight: 600, color: cat.is_active ? '#15803d' : '#94a3b8' }}>
                        {cat.is_active ? 'Active' : 'Disabled'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Modal: Create Staff Account */}
      {showCreateStaffModal && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ padding: '1.75rem' }}>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>
              Create Municipal Staff Account
            </h3>
            <p style={{ fontSize: '0.8125rem', color: '#64748b', marginBottom: '1.25rem' }}>
              Add a department field technician or engineer eligible for task allocation.
            </p>

            <form onSubmit={handleCreateStaff}>
              <div className="form-group">
                <label className="form-label">Full Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Ramesh Kumar"
                  value={newStaffData.full_name}
                  onChange={(e) => setNewStaffData({ ...newStaffData, full_name: e.target.value })}
                  className="form-input"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Official Email</label>
                <input
                  type="email"
                  required
                  placeholder="ramesh.roads@fixnear.gov.in"
                  value={newStaffData.email}
                  onChange={(e) => setNewStaffData({ ...newStaffData, email: e.target.value })}
                  className="form-input"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Initial Password</label>
                <input
                  type="password"
                  required
                  placeholder="Minimum 6 characters"
                  value={newStaffData.password}
                  onChange={(e) => setNewStaffData({ ...newStaffData, password: e.target.value })}
                  className="form-input"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Department</label>
                <select
                  value={newStaffData.department}
                  onChange={(e) => setNewStaffData({ ...newStaffData, department: e.target.value })}
                  className="form-select"
                >
                  <option value="Roads & Infrastructure">Roads & Infrastructure</option>
                  <option value="Sanitation & Waste Management">Sanitation & Waste Management</option>
                  <option value="Electrical & Streetlights">Electrical & Streetlights</option>
                  <option value="Water Supply & Drainage">Water Supply & Drainage</option>
                  <option value="Horticulture & Parks">Horticulture & Parks</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Phone Number</label>
                <input
                  type="tel"
                  placeholder="+91 98765 00000"
                  value={newStaffData.phone}
                  onChange={(e) => setNewStaffData({ ...newStaffData, phone: e.target.value })}
                  className="form-input"
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', borderTop: '1px solid #e2e8f0', paddingTop: '1rem' }}>
                <button
                  type="button"
                  onClick={() => setShowCreateStaffModal(false)}
                  className="btn btn-secondary"
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Create Staff Account
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal: Add Category */}
      {showAddCategoryModal && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ padding: '1.75rem' }}>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>
              Add Complaint Category
            </h3>
            <p style={{ fontSize: '0.8125rem', color: '#64748b', marginBottom: '1.25rem' }}>
              Define a new category of civic problems.
            </p>

            <form onSubmit={handleAddCategory}>
              <div className="form-group">
                <label className="form-label">Category Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Encroached Footpath"
                  value={newCategoryData.name}
                  onChange={(e) => setNewCategoryData({ ...newCategoryData, name: e.target.value })}
                  className="form-input"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Description / Scope</label>
                <input
                  type="text"
                  placeholder="Brief guidance for citizens reporting this issue"
                  value={newCategoryData.description}
                  onChange={(e) => setNewCategoryData({ ...newCategoryData, description: e.target.value })}
                  className="form-input"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Default Priority</label>
                <select
                  value={newCategoryData.default_priority}
                  onChange={(e) => setNewCategoryData({ ...newCategoryData, default_priority: e.target.value })}
                  className="form-select"
                >
                  <option value="low">Low Priority</option>
                  <option value="medium">Medium Priority</option>
                  <option value="high">High Priority</option>
                  <option value="urgent">Urgent</option>
                </select>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', borderTop: '1px solid #e2e8f0', paddingTop: '1rem' }}>
                <button
                  type="button"
                  onClick={() => setShowAddCategoryModal(false)}
                  className="btn btn-secondary"
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Category
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Verification Modal for Table Row */}
      {showVerifyModal && activeComplaint && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ padding: '1.75rem' }}>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>
              Verify Complaint: {activeComplaint.complaint_code}
            </h3>
            <p style={{ fontSize: '0.8125rem', color: '#64748b', marginBottom: '1.25rem' }}>
              {activeComplaint.title}
            </p>

            <form onSubmit={handleVerifySubmit}>
              <div className="form-group">
                <label className="form-label">Action</label>
                <select
                  value={verifyDecision.action}
                  onChange={(e) => setVerifyDecision({ ...verifyDecision, action: e.target.value })}
                  className="form-select"
                >
                  <option value="verify">Verify & Queue for Staff Allocation</option>
                  <option value="reject">Reject Complaint</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">
                  Remarks {verifyDecision.action === 'reject' && <span style={{ color: '#ef4444' }}>*</span>}
                </label>
                <textarea
                  rows={3}
                  placeholder={verifyDecision.action === 'reject' ? "Specific reason for rejection..." : "Verification inspection comments..."}
                  value={verifyDecision.remarks}
                  onChange={(e) => setVerifyDecision({ ...verifyDecision, remarks: e.target.value })}
                  className="form-textarea"
                  required={verifyDecision.action === 'reject'}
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
                  className={verifyDecision.action === 'reject' ? 'btn btn-danger' : 'btn btn-primary'}
                >
                  Confirm Decision
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Staff Assignment Modal for Table Row */}
      {showAssignModal && activeComplaint && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ padding: '1.75rem' }}>
            <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>
              Assign Staff: {activeComplaint.complaint_code}
            </h3>
            <p style={{ fontSize: '0.8125rem', color: '#64748b', marginBottom: '1.25rem' }}>
              {activeComplaint.title}
            </p>

            <form onSubmit={handleAssignSubmit}>
              <div className="form-group">
                <label className="form-label">Select Staff Member</label>
                <select
                  value={assignData.staff_id}
                  onChange={(e) => setAssignData({ ...assignData, staff_id: e.target.value })}
                  className="form-select"
                >
                  {staffUsers.map(st => (
                    <option key={st.id} value={st.id}>
                      {st.full_name} ({st.department || 'Field Staff'})
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Priority</label>
                <select
                  value={assignData.priority}
                  onChange={(e) => setAssignData({ ...assignData, priority: e.target.value })}
                  className="form-select"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="urgent">Urgent</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Instructions / Notes</label>
                <textarea
                  rows={2}
                  placeholder="Optional field notes for technician..."
                  value={assignData.notes}
                  onChange={(e) => setAssignData({ ...assignData, notes: e.target.value })}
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
                <button type="submit" className="btn btn-primary">
                  Assign Staff
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
};

export default AdminDashboard;

