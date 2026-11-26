import React, { createContext, useContext, useState, useEffect } from 'react';
import api from '../services/api';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(() => {
    try {
      const savedUser = localStorage.getItem('fixnear_user');
      return savedUser ? JSON.parse(savedUser) : null;
    } catch {
      return null;
    }
  });

  const [token, setToken] = useState(() => localStorage.getItem('fixnear_token') || null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // If token exists, refresh current user details from /auth/profile
    if (token) {
      api.get('/auth/profile')
        .then((res) => {
          if (res.data?.data?.user) {
            setUser(res.data.data.user);
            localStorage.setItem('fixnear_user', JSON.stringify(res.data.data.user));
          }
        })
        .catch(() => {
          // Token is likely invalid/expired
          logout();
        })
        .finally(() => {
          setLoading(false);
        });
    } else {
      setLoading(false);
    }
  }, [token]);

  const login = async (email, password, expected_role = null) => {
    const payload = { email, password };
    if (expected_role) {
      payload.expected_role = expected_role;
    }
    const res = await api.post('/auth/login', payload);
    const { token: receivedToken, user: receivedUser } = res.data.data;

    setToken(receivedToken);
    setUser(receivedUser);
    localStorage.setItem('fixnear_token', receivedToken);
    localStorage.setItem('fixnear_user', JSON.stringify(receivedUser));
    return receivedUser;
  };

  const register = async (userData, role = 'citizen') => {
    let endpoint = '/auth/register/citizen';
    if (role === 'staff') endpoint = '/auth/register/staff';
    else if (role === 'admin') endpoint = '/auth/register/admin';

    const res = await api.post(endpoint, userData);
    const data = res.data?.data;
    if (data?.token && data?.user) {
      setToken(data.token);
      setUser(data.user);
      localStorage.setItem('fixnear_token', data.token);
      localStorage.setItem('fixnear_user', JSON.stringify(data.user));
    }
    return res.data;
  };

  const logout = async () => {
    try {
      if (token) {
        await api.post('/auth/logout');
      }
    } catch (e) {
      console.warn("Logout endpoint error:", e);
    } finally {
      setToken(null);
      setUser(null);
      localStorage.removeItem('fixnear_token');
      localStorage.removeItem('fixnear_user');
    }
  };

  const updateProfile = async (profileData) => {
    const res = await api.put('/auth/profile', profileData);
    const updated = res.data.data.user;
    setUser(updated);
    localStorage.setItem('fixnear_user', JSON.stringify(updated));
    return updated;
  };

  const value = {
    user,
    token,
    loading,
    isAuthenticated: !!user,
    isCitizen: (user?.role || '').toLowerCase() === 'citizen',
    isStaff: (user?.role || '').toLowerCase() === 'staff',
    isAdmin: (user?.role || '').toLowerCase() === 'admin',
    login,
    register,
    logout,
    updateProfile,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

