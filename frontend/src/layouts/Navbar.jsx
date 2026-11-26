import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import {
  MapPin,
  Bell,
  CheckCheck,
  User,
  LogOut,
  PlusCircle,
  LayoutDashboard,
  ShieldAlert,
  Wrench,
  Search,
  Menu,
  X
} from 'lucide-react';

export const Navbar = () => {
  const { user, isAuthenticated, isCitizen, isStaff, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [showNotifDropdown, setShowNotifDropdown] = useState(false);
  const [showMobileMenu, setShowMobileMenu] = useState(false);
  const [toast, setToast] = useState(null);
  const dropdownRef = useRef(null);
  const lastSeenIdRef = useRef(null);

  // Fetch notifications with AbortSignal and deduplication
  const fetchNotifications = async (signal) => {
    if (!isAuthenticated) return;
    try {
      const res = await api.get('/notifications?per_page=50', { signal });
      const incoming = res.data?.data?.notifications || [];
      const serverUnread = res.data?.data?.unread_count ?? 0;

      // 1. Deduplicate by notification id
      const seen = new Set();
      const deduped = [];
      for (const n of incoming) {
        if (!seen.has(n.id)) {
          seen.add(n.id);
          deduped.push(n);
        }
      }

      // 2. Trigger toast only for notifications newer than the highest seen ID
      if (deduped.length > 0) {
        const highestId = Math.max(...deduped.map(n => n.id));
        if (lastSeenIdRef.current !== null && highestId > lastSeenIdRef.current) {
          const newest = deduped.find(n => n.id === highestId);
          if (newest && !newest.is_read) {
            setToast({
              id: newest.id,
              title: newest.title || 'Notification',
              message: newest.message,
              complaint_id: newest.complaint_id
            });
          }
        }
        lastSeenIdRef.current = highestId;
      } else if (lastSeenIdRef.current === null) {
        lastSeenIdRef.current = 0;
      }

      // 3. Replace the list on every fetch - NEVER append
      setNotifications(deduped);
      setUnreadCount(serverUnread);
    } catch (err) {
      if (err.name === 'CanceledError' || err.code === 'ERR_CANCELED') {
        return; // Aborted cleanly on unmount
      }
      // Ignore background network polling errors
    }
  };

  useEffect(() => {
    if (!isAuthenticated) {
      setNotifications([]);
      setUnreadCount(0);
      lastSeenIdRef.current = null;
      return;
    }

    const controller = new AbortController();
    fetchNotifications(controller.signal);

    // Poll notifications every 30 seconds
    const intervalId = setInterval(() => {
      fetchNotifications(controller.signal);
    }, 30000);

    const handleRefresh = () => {
      fetchNotifications();
    };
    window.addEventListener('fixnear:refresh-notifications', handleRefresh);

    return () => {
      // Abort active HTTP request and clear polling timer on unmount
      controller.abort();
      clearInterval(intervalId);
      window.removeEventListener('fixnear:refresh-notifications', handleRefresh);
    };
  }, [isAuthenticated]);

  // Auto-dismiss toast after 5 seconds
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => {
      setToast(null);
    }, 5000);
    return () => clearTimeout(timer);
  }, [toast]);

  // Close notification dropdown when clicked outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setShowNotifDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const markAllRead = async () => {
    // Optimistically update list and unread badge immediately
    setNotifications(prev => prev.map(n => ({ ...n, is_read: 1 })));
    setUnreadCount(0);
    try {
      await api.put('/notifications/read-all');
    } catch (e) {
      console.error(e);
    }
  };

  const handleNotificationClick = async (notif) => {
    // Optimistically update list and unread badge immediately
    if (!notif.is_read) {
      setNotifications(prev =>
        prev.map(n => n.id === notif.id ? { ...n, is_read: 1 } : n)
      );
      setUnreadCount(prev => Math.max(0, prev - 1));
      try {
        await api.put(`/notifications/${notif.id}/read`);
      } catch (e) {
        console.error(e);
      }
    }
    setShowNotifDropdown(false);
    if (notif.complaint_id) {
      navigate(`/complaints/${notif.complaint_id}`);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const getDashboardLink = () => {
    if (isAdmin) return '/admin/dashboard';
    if (isStaff) return '/staff/dashboard';
    return '/citizen/dashboard';
  };

  return (
    <>
      <header style={{ backgroundColor: '#ffffff', borderBottom: '1px solid #e2e8f0', position: 'sticky', top: 0, zIndex: 40 }}>
      <div className="container" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', height: '4.25rem' }}>
        
        {/* Brand Logo */}
        <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: '0.625rem', textDecoration: 'none' }}>
          <div style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'linear-gradient(135deg, #0d9488 0%, #0f172a 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#ffffff' }}>
            <MapPin size={22} strokeWidth={2.4} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
              <span style={{ fontSize: '1.25rem', fontWeight: 800, color: '#0f172a', letterSpacing: '-0.03em' }}>
                Fix<span style={{ color: '#0d9488' }}>Near</span>
              </span>
              <span style={{ fontSize: '0.625rem', fontWeight: 700, backgroundColor: '#ccfbf1', color: '#0f766e', padding: '0.1rem 0.35rem', borderRadius: '4px' }}>
                CIVIC TECH
              </span>
            </div>
            <p className="navbar-tagline" style={{ fontSize: '0.6875rem', color: '#64748b', fontWeight: 500 }}>
              Report Local Problems. Track Every Solution.
            </p>
          </div>
        </Link>

        {/* Desktop Navigation Links */}
        <nav className="navbar-desktop" style={{ display: 'flex', alignItems: 'center', gap: '1.5rem' }}>
          <Link
            to="/"
            style={{
              textDecoration: 'none',
              fontSize: '0.875rem',
              fontWeight: 600,
              color: location.pathname === '/' ? '#0d9488' : '#334155',
              transition: 'color 0.15s'
            }}
          >
            Home
          </Link>

          <Link
            to="/tracker"
            style={{
              textDecoration: 'none',
              fontSize: '0.875rem',
              fontWeight: 600,
              color: location.pathname === '/tracker' ? '#0d9488' : '#334155',
              display: 'flex',
              alignItems: 'center',
              gap: '0.35rem'
            }}
          >
            <Search size={15} />
            <span>Public Tracker</span>
          </Link>

          {isAuthenticated ? (
            <>
              <Link
                to={getDashboardLink()}
                style={{
                  textDecoration: 'none',
                  fontSize: '0.875rem',
                  fontWeight: 600,
                  color: location.pathname.startsWith('/admin') || location.pathname.startsWith('/staff') || location.pathname.startsWith('/citizen') || location.pathname === '/dashboard' ? '#0d9488' : '#334155',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.35rem'
                }}
              >
                <LayoutDashboard size={15} />
                <span>
                  {isAdmin ? 'Admin Console' : isStaff ? 'Staff Portal' : 'My Dashboard'}
                </span>
              </Link>

              {isCitizen && (
                <Link
                  to="/report"
                  className="btn btn-primary"
                  style={{ padding: '0.45rem 0.875rem', fontSize: '0.8125rem' }}
                >
                  <PlusCircle size={15} />
                  <span>Report Problem</span>
                </Link>
              )}

              {/* In-App Notifications Dropdown */}
              <div style={{ position: 'relative' }} ref={dropdownRef}>
                <button
                  id="notifications-bell-btn"
                  aria-label="Notifications"
                  type="button"
                  onClick={() => setShowNotifDropdown(!showNotifDropdown)}
                  style={{
                    position: 'relative',
                    background: '#f8fafc',
                    border: '1px solid #e2e8f0',
                    borderRadius: '0.5rem',
                    padding: '0.5rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#334155'
                  }}
                  title="Notifications"
                >
                  <Bell size={18} />
                  {unreadCount > 0 && (
                    <span
                      id="notifications-unread-badge"
                      style={{
                        position: 'absolute',
                        top: '-4px',
                        right: '-4px',
                        backgroundColor: '#ef4444',
                        color: '#ffffff',
                        fontSize: '0.625rem',
                        fontWeight: 700,
                        width: '18px',
                        height: '18px',
                        borderRadius: '50%',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center'
                      }}
                    >
                      {unreadCount > 9 ? '9+' : unreadCount}
                    </span>
                  )}
                </button>

                {showNotifDropdown && (
                  <div
                    style={{
                      position: 'absolute',
                      right: 0,
                      top: '2.5rem',
                      width: '320px',
                      backgroundColor: '#ffffff',
                      borderRadius: '0.75rem',
                      boxShadow: '0 10px 25px -5px rgba(0,0,0,0.15)',
                      border: '1px solid #e2e8f0',
                      zIndex: 50,
                      overflow: 'hidden'
                    }}
                  >
                    <div style={{ padding: '0.75rem 1rem', borderBottom: '1px solid #f1f5f9', display: 'flex', justifyContent: 'space-between', alignItems: 'center', backgroundColor: '#f8fafc' }}>
                      <span style={{ fontWeight: 700, fontSize: '0.875rem', color: '#0f172a' }}>Notifications</span>
                      {unreadCount > 0 && (
                        <button
                          onClick={markAllRead}
                          style={{ background: 'none', border: 'none', color: '#0d9488', fontSize: '0.75rem', fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.25rem' }}
                        >
                          <CheckCheck size={14} />
                          <span>Mark all read</span>
                        </button>
                      )}
                    </div>

                    <div style={{ maxHeight: '300px', overflowY: 'auto' }}>
                      {notifications.length === 0 ? (
                        <div style={{ padding: '2rem 1rem', textAlign: 'center', color: '#94a3b8', fontSize: '0.8125rem' }}>
                          No notifications yet
                        </div>
                      ) : (
                        notifications.map((n) => (
                          <div
                            key={n.id}
                            onClick={() => handleNotificationClick(n)}
                            style={{
                              padding: '0.75rem 1rem',
                              borderBottom: '1px solid #f1f5f9',
                              backgroundColor: n.is_read ? '#ffffff' : '#f0fdfa',
                              cursor: 'pointer',
                              transition: 'background-color 0.15s'
                            }}
                          >
                            <div style={{ fontWeight: n.is_read ? 600 : 700, fontSize: '0.8125rem', color: '#0f172a', marginBottom: '0.2rem' }}>
                              {n.title}
                            </div>
                            <div style={{ fontSize: '0.75rem', color: '#64748b', lineHeight: 1.35 }}>
                              {n.message}
                            </div>
                            <div style={{ fontSize: '0.6875rem', color: '#94a3b8', marginTop: '0.25rem' }}>
                              {n.created_at ? new Date(n.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>

              {/* User Profile Pill & Logout */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.625rem', borderLeft: '1px solid #e2e8f0', paddingLeft: '1rem' }}>
                <Link
                  to="/profile"
                  style={{ textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '0.5rem' }}
                >
                  <div style={{ width: '34px', height: '34px', borderRadius: '50%', backgroundColor: '#0f172a', color: '#ffffff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.8125rem', fontWeight: 700 }}>
                    {user?.full_name?.charAt(0) || 'U'}
                  </div>
                  <div>
                    <div style={{ fontSize: '0.8125rem', fontWeight: 700, color: '#0f172a', lineHeight: 1.2 }}>
                      {user?.full_name?.split(' ')[0]}
                    </div>
                    <div style={{ fontSize: '0.6875rem', color: '#0d9488', fontWeight: 600, textTransform: 'capitalize' }}>
                      {user?.role}
                    </div>
                  </div>
                </Link>

                <button
                  type="button"
                  onClick={handleLogout}
                  title="Logout"
                  style={{
                    background: 'none',
                    border: 'none',
                    color: '#64748b',
                    cursor: 'pointer',
                    padding: '0.375rem',
                    borderRadius: '0.375rem',
                    display: 'flex',
                    alignItems: 'center'
                  }}
                >
                  <LogOut size={16} />
                </button>
              </div>
            </>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <Link to="/register" className="btn btn-secondary" style={{ padding: '0.45rem 1rem', fontSize: '0.875rem' }}>
                Register
              </Link>
              <Link to="/login" className="btn btn-primary" style={{ padding: '0.45rem 1rem', fontSize: '0.875rem' }}>
                Sign In
              </Link>
            </div>
          )}
        </nav>

        {/* Mobile Hamburger Button */}
        <div className="navbar-mobile" style={{ alignItems: 'center', gap: '0.5rem' }}>
          <button
            type="button"
            onClick={() => setShowMobileMenu(!showMobileMenu)}
            aria-label="Toggle navigation menu"
            style={{
              background: 'none',
              border: '1px solid #e2e8f0',
              borderRadius: '0.5rem',
              padding: '0.5rem',
              color: '#0f172a',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}
          >
            {showMobileMenu ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>

      {/* Mobile Dropdown Menu */}
      {showMobileMenu && (
        <div
          className="navbar-mobile"
          style={{
            flexDirection: 'column',
            backgroundColor: '#ffffff',
            borderTop: '1px solid #e2e8f0',
            padding: '1rem 1.5rem',
            gap: '0.625rem'
          }}
        >
          <Link
            to="/"
            onClick={() => setShowMobileMenu(false)}
            style={{ textDecoration: 'none', color: '#0f172a', fontWeight: 600, padding: '0.35rem 0' }}
          >
            Home
          </Link>
          <Link
            to="/tracker"
            onClick={() => setShowMobileMenu(false)}
            style={{ textDecoration: 'none', color: '#0f172a', fontWeight: 600, padding: '0.35rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem' }}
          >
            <Search size={15} />
            <span>Public Tracker</span>
          </Link>
          {isAuthenticated ? (
            <>
              <Link
                to={getDashboardLink()}
                onClick={() => setShowMobileMenu(false)}
                style={{ textDecoration: 'none', color: '#0d9488', fontWeight: 600, padding: '0.35rem 0' }}
              >
                Dashboard
              </Link>
              <Link
                to="/profile"
                onClick={() => setShowMobileMenu(false)}
                style={{ textDecoration: 'none', color: '#0f172a', fontWeight: 600, padding: '0.35rem 0' }}
              >
                Profile ({user?.role})
              </Link>
              <button
                type="button"
                onClick={() => { setShowMobileMenu(false); handleLogout(); }}
                className="btn btn-secondary"
                style={{ justifyContent: 'center', width: '100%', marginTop: '0.25rem' }}
              >
                Sign Out
              </button>
            </>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', width: '100%', marginTop: '0.25rem' }}>
              <Link
                to="/register"
                onClick={() => setShowMobileMenu(false)}
                className="btn btn-secondary"
                style={{ justifyContent: 'center', width: '100%' }}
              >
                Register
              </Link>
              <Link
                to="/login"
                onClick={() => setShowMobileMenu(false)}
                className="btn btn-primary"
                style={{ justifyContent: 'center', width: '100%' }}
              >
                Sign In
              </Link>
            </div>
          )}
        </div>
      )}
    </header>

    {/* Real-time Notification Toast */}
    {toast && (
      <div
        role="alert"
        aria-live="polite"
        className="notification-toast"
        style={{
          position: 'fixed',
          bottom: '1.5rem',
          right: '1.5rem',
          maxWidth: '380px',
          backgroundColor: '#ffffff',
          border: '1px solid #e2e8f0',
          borderLeft: '4px solid #0d9488',
          borderRadius: '0.625rem',
          padding: '1rem',
          boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.15)',
          zIndex: 9999,
          display: 'flex',
          alignItems: 'flex-start',
          gap: '0.75rem',
          cursor: toast.complaint_id ? 'pointer' : 'default',
          animation: 'fadeIn 0.2s ease'
        }}
        onClick={() => {
          if (toast.complaint_id) {
            navigate(`/complaints/${toast.complaint_id}`);
          }
          setToast(null);
        }}
      >
        <div style={{ color: '#0d9488', marginTop: '0.125rem' }}>
          <Bell size={18} />
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: '0.875rem', color: '#0f172a', marginBottom: '0.25rem' }}>
            {toast.title}
          </div>
          <div style={{ fontSize: '0.8125rem', color: '#475569', lineHeight: 1.4 }}>
            {toast.message}
          </div>
        </div>
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            setToast(null);
          }}
          aria-label="Close notification"
          style={{
            background: 'none',
            border: 'none',
            color: '#94a3b8',
            cursor: 'pointer',
            padding: '0.125rem',
            display: 'flex'
          }}
        >
          <X size={16} />
        </button>
      </div>
    )}
  </>
);
};

export default Navbar;

