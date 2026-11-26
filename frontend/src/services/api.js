import axios from 'axios';

// In Vite development, requests to /api are proxied to http://localhost:5000/api
// When running unified on port 5000 in production, /api routes directly to Flask
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: attach bearer token
api.interceptors.request.use(
  (config) => {
    // Never attach authorization tokens to public requests
    const isPublicRequest = config.isPublic || 
                            config.url?.includes('/public/') || 
                            config.url?.includes('/track/');
    if (!isPublicRequest) {
      const token = localStorage.getItem('fixnear_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor: handle 401 unauthorized
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      const currentPath = window.location.pathname;
      const isPublicRequest = error.config?.isPublic || 
                              error.config?.url?.includes('/public/') || 
                              error.config?.url?.includes('/track/');
      
      // Never trigger session expired redirect on login, register, tracker, report, or public requests
      if (currentPath !== '/login' && currentPath !== '/register' && currentPath !== '/tracker' && currentPath !== '/report' && !isPublicRequest) {
        localStorage.removeItem('fixnear_token');
        localStorage.removeItem('fixnear_user');
        window.location.href = '/login?session_expired=true';
      }
    }
    return Promise.reject(error);
  }
);

export default api;
export { API_BASE_URL };
