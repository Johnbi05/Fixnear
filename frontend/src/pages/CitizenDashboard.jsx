import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import {
  PlusCircle,
  Search,
  Filter,
  Clock,
  CheckCircle2,
  AlertCircle,
  Wrench,
  ChevronRight,
  MapPin,
  Calendar,
  Layers
} from 'lucide-react';
import StatusBadge, { PriorityBadge } from '../components/StatusBadge';

export const CitizenDashboard = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [complaints, setComplaints] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [pagination, setPagination] = useState({ page: 1, limit: 10, total: 0, total_pages: 1 });

  // Counts calculated from current citizen complaints
  const [kpis, setKpis] = useState({
    total: 0,
    pending: 0,
    in_progress: 0,
    resolved: 0
  });

  const fetchCategories = async () => {
    try {
      const res = await api.get('/complaints/categories');
      setCategories(res.data?.data || []);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchComplaints = async () => {
    try {
      setLoading(true);
      const params = {
        page: pagination.page,
        limit: pagination.limit
      };
      if (searchQuery.trim()) params.q = searchQuery.trim();
      if (statusFilter !== 'all') params.status = statusFilter;
      if (categoryFilter !== 'all') params.category_id = categoryFilter;

      const res = await api.get('/complaints', { params });
      const data = res.data?.data;
      setComplaints(data?.complaints || []);
      if (data?.pagination) {
        setPagination(prev => ({
          ...prev,
          total: data.pagination.total,
          total_pages: data.pagination.total_pages
        }));
      }

      // Calculate KPI overview from overall user list
      const allRes = await api.get('/complaints?limit=100');
      const allList = allRes.data?.data?.complaints || [];
      setKpis({
        total: allList.length,
        pending: allList.filter(c => ['Reported', 'Verified', 'Assigned'].includes(c.status)).length,
        in_progress: allList.filter(c => c.status === 'In Progress').length,
        resolved: allList.filter(c => ['Resolved', 'Closed'].includes(c.status)).length
      });

    } catch (err) {
      console.error("Error fetching citizen complaints:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCategories();
  }, []);

  useEffect(() => {
    fetchComplaints();
  }, [statusFilter, categoryFilter, pagination.page]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPagination(prev => ({ ...prev, page: 1 }));
    fetchComplaints();
  };

  return (
    <div className="container" style={{ paddingTop: '2.5rem', paddingBottom: '4rem' }}>
      
      {/* Top Welcome Header */}
      <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1rem', marginBottom: '2rem' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', color: '#0f172a', marginBottom: '0.25rem' }}>
            Welcome back, {user?.full_name}
          </h1>
          <p style={{ color: '#64748b', fontSize: '0.875rem' }}>
            Monitor and track your reported local grievances across municipal stages.
          </p>
        </div>

        <Link to="/report" className="btn btn-primary" style={{ padding: '0.625rem 1.25rem' }}>
          <PlusCircle size={18} />
          <span>Report a Problem</span>
        </Link>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1.25rem', marginBottom: '2.5rem' }}>
        <div className="card" style={{ padding: '1.25rem', borderLeft: '4px solid #0d9488' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: '#64748b' }}>Total Complaints</span>
            <Layers size={18} color="#0d9488" />
          </div>
          <div style={{ fontSize: '1.875rem', fontWeight: 800, color: '#0f172a' }}>{kpis.total}</div>
          <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Registered by your account</div>
        </div>

        <div className="card" style={{ padding: '1.25rem', borderLeft: '4px solid #f59e0b' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: '#64748b' }}>Under Review / Assigned</span>
            <Clock size={18} color="#f59e0b" />
          </div>
          <div style={{ fontSize: '1.875rem', fontWeight: 800, color: '#0f172a' }}>{kpis.pending}</div>
          <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Awaiting technician work</div>
        </div>

        <div className="card" style={{ padding: '1.25rem', borderLeft: '4px solid #0284c7' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: '#64748b' }}>In Progress</span>
            <Wrench size={18} color="#0284c7" />
          </div>
          <div style={{ fontSize: '1.875rem', fontWeight: 800, color: '#0f172a' }}>{kpis.in_progress}</div>
          <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Crews actively repairing</div>
        </div>

        <div className="card" style={{ padding: '1.25rem', borderLeft: '4px solid #10b981' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: '#64748b' }}>Resolved Issues</span>
            <CheckCircle2 size={18} color="#10b981" />
          </div>
          <div style={{ fontSize: '1.875rem', fontWeight: 800, color: '#0f172a' }}>{kpis.resolved}</div>
          <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Completed & approved</div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="card" style={{ padding: '1.25rem', marginBottom: '1.5rem' }}>
        <form onSubmit={handleSearchSubmit} style={{ display: 'flex', flexWrap: 'wrap', gap: '1rem', alignItems: 'center' }}>
          
          <div style={{ flex: '1 1 260px', position: 'relative' }}>
            <input
              type="text"
              placeholder="Search by ID, title, or address..."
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
              onChange={(e) => { setStatusFilter(e.target.value); setPagination(prev => ({ ...prev, page: 1 })); }}
              className="form-select"
            >
              <option value="all">All Statuses</option>
              <option value="Reported">Reported</option>
              <option value="Verified">Verified</option>
              <option value="Assigned">Assigned</option>
              <option value="In Progress">In Progress</option>
              <option value="Resolved">Resolved</option>
              <option value="Closed">Closed</option>
              <option value="Rejected">Rejected</option>
            </select>
          </div>

          <div style={{ width: '200px' }}>
            <select
              value={categoryFilter}
              onChange={(e) => { setCategoryFilter(e.target.value); setPagination(prev => ({ ...prev, page: 1 })); }}
              className="form-select"
            >
              <option value="all">All Categories</option>
              {categories.map(cat => (
                <option key={cat.id} value={cat.id}>{cat.name}</option>
              ))}
            </select>
          </div>

          <button type="submit" className="btn btn-secondary">
            Filter
          </button>
        </form>
      </div>

      {/* Complaints List / Table */}
      <div className="card" style={{ overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: '3rem', textAlign: 'center', color: '#64748b' }}>
            <div style={{ width: '32px', height: '32px', border: '3px solid #e2e8f0', borderTopColor: '#0d9488', borderRadius: '50%', animation: 'spin 1s linear infinite', margin: '0 auto 1rem auto' }} />
            Loading your complaints...
            <style>{`@keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }`}</style>
          </div>
        ) : complaints.length === 0 ? (
          <div style={{ padding: '4rem 2rem', textAlign: 'center' }}>
            <div style={{ width: '56px', height: '56px', borderRadius: '50%', backgroundColor: '#f1f5f9', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 1rem auto', color: '#94a3b8' }}>
              <AlertCircle size={28} />
            </div>
            <h3 style={{ fontSize: '1.25rem', color: '#0f172a', marginBottom: '0.5rem', fontWeight: 700 }}>
              {searchQuery || statusFilter !== 'all' || categoryFilter !== 'all'
                ? 'No complaints found'
                : 'Welcome to FixNear!'}
            </h3>
            <p style={{ color: '#64748b', fontSize: '0.875rem', maxWidth: '400px', margin: '0 auto 1.5rem auto' }}>
              {searchQuery || statusFilter !== 'all' || categoryFilter !== 'all'
                ? 'Try adjusting your search query or status filters.'
                : 'You have not submitted any complaints yet. Report an issue in your neighborhood!'}
            </p>
            <Link to="/report" className="btn btn-primary" style={{ padding: '0.625rem 1.25rem' }}>
              <PlusCircle size={16} />
              <span>Report your first problem</span>
            </Link>
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
              <thead style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontWeight: 600, fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                <tr>
                  <th style={{ padding: '0.875rem 1.25rem' }}>Complaint ID</th>
                  <th style={{ padding: '0.875rem 1.25rem' }}>Problem Title</th>
                  <th style={{ padding: '0.875rem 1.25rem' }}>Category</th>
                  <th style={{ padding: '0.875rem 1.25rem' }}>Location</th>
                  <th style={{ padding: '0.875rem 1.25rem' }}>Status</th>
                  <th style={{ padding: '0.875rem 1.25rem' }}>Reported Date</th>
                  <th style={{ padding: '0.875rem 1.25rem', textAlign: 'right' }}>Action</th>
                </tr>
              </thead>
              <tbody style={{ divideY: '1px solid #f1f5f9' }}>
                {complaints.map((c) => (
                  <tr
                    key={c.id}
                    onClick={() => navigate(`/complaints/${c.id}`)}
                    style={{ cursor: 'pointer', borderBottom: '1px solid #f1f5f9', transition: 'background-color 0.15s' }}
                    onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#f8fafc'}
                    onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#ffffff'}
                  >
                    <td style={{ padding: '1rem 1.25rem', fontWeight: 700, color: '#0d9488' }}>
                      {c.complaint_code}
                    </td>
                    <td style={{ padding: '1rem 1.25rem' }}>
                      <div style={{ fontWeight: 600, color: '#0f172a', marginBottom: '0.15rem' }}>
                        {c.title}
                      </div>
                      {c.is_potential_duplicate ? (
                        <span style={{ fontSize: '0.6875rem', color: '#d97706', backgroundColor: '#fef3c7', padding: '0.1rem 0.35rem', borderRadius: '4px' }}>
                          Similar report recorded
                        </span>
                      ) : null}
                    </td>
                    <td style={{ padding: '1rem 1.25rem', color: '#475569' }}>
                      {c.category_name}
                    </td>
                    <td style={{ padding: '1rem 1.25rem', color: '#64748b', maxWidth: '240px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {c.address}
                    </td>
                    <td style={{ padding: '1rem 1.25rem' }}>
                      <StatusBadge status={c.status} />
                    </td>
                    <td style={{ padding: '1rem 1.25rem', color: '#64748b', fontSize: '0.8125rem' }}>
                      {c.created_at ? new Date(c.created_at).toLocaleDateString() : ''}
                    </td>
                    <td style={{ padding: '1rem 1.25rem', textAlign: 'right', color: '#0d9488' }}>
                      <ChevronRight size={18} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination footer */}
        {pagination.total_pages > 1 && (
          <div style={{ padding: '1rem 1.25rem', borderTop: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '0.8125rem', color: '#64748b' }}>
              Showing {complaints.length} of {pagination.total} complaints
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
        )}
      </div>

    </div>
  );
};

export default CitizenDashboard;

