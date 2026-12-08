import React, { createContext, useState, useContext, useEffect } from 'react';
import axios from 'axios';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  // API base URL
  const API_BASE_URL = 'http://127.0.0.1:8000';

  // Create axios instance with interceptors
  const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // Request interceptor to add token
  api.interceptors.request.use(
    (config) => {
      const token = localStorage.getItem('access_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    },
    (error) => {
      return Promise.reject(error);
    }
  );

  // Response interceptor to handle token refresh
  api.interceptors.response.use(
    (response) => response,
    async (error) => {
      const originalRequest = error.config;

      if (error.response?.status === 401 && !originalRequest._retry) {
        originalRequest._retry = true;

        try {
          const refreshToken = localStorage.getItem('refresh_token');
          if (refreshToken) {
            const response = await axios.post(`${API_BASE_URL}/api/auth/token/refresh/`, {
              refresh: refreshToken,
            });

            const { access } = response.data;
            localStorage.setItem('access_token', access);

            // Retry original request with new token
            originalRequest.headers.Authorization = `Bearer ${access}`;
            return api(originalRequest);
          }
        } catch (refreshError) {
          // Refresh failed, logout user
          logout();
        }
      }

      return Promise.reject(error);
    }
  );

  // Check if user is logged in on app start
  useEffect(() => {
    const checkAuth = async () => {
      const token = localStorage.getItem('access_token');
      if (token) {
        try {
          const response = await api.get('/api/auth/profile/');
          const userData = response.data.user;
          const profileData = response.data.profile;

          // Flatten the structure to include role directly in user object
          const userWithRole = {
            ...userData,
            role: profileData?.role || null,
            profile: profileData
          };

          setUser(userWithRole);
          setIsAuthenticated(true);
        } catch (error) {
          // Token is invalid, remove it
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          setIsAuthenticated(false);
        }
      }
      setLoading(false);
    };

    checkAuth();
  }, []);

  const login = async (username, password) => {
    try {
      const response = await api.post('/api/auth/login/', {
        username,
        password,
      });

      const { success, user, access, refresh, message } = response.data;

      if (success) {
        // Store tokens
        localStorage.setItem('access_token', access);
        localStorage.setItem('refresh_token', refresh);

        // Set user state
        setUser(user);
        setIsAuthenticated(true);

        return { success: true, user: user, message };
      } else {
        return { success: false, error: message || 'Login failed' };
      }
    } catch (error) {
      console.error('Login error:', error);
      const errorMessage = error.response?.data?.error ||
                          error.response?.data?.message ||
                          error.message ||
                          'Network error - please check if backend server is running';
      return { success: false, error: errorMessage };
    }
  };

  const register = async (userData) => {
    try {
      const response = await api.post('/api/auth/register/', userData);

      const { success, user, access, refresh, message } = response.data;

      if (success) {
        // Store tokens
        localStorage.setItem('access_token', access);
        localStorage.setItem('refresh_token', refresh);

        // Set user state
        setUser(user);
        setIsAuthenticated(true);

        return { success: true, user: user, message };
      } else {
        return { success: false, error: message || 'Registration failed' };
      }
    } catch (error) {
      console.error('Registration error:', error);
      const errorMessage = error.response?.data?.error ||
                          error.response?.data?.message ||
                          error.message ||
                          'Registration failed';
      return { success: false, error: errorMessage };
    }
  };

  const logout = async () => {
    try {
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        const response = await api.post('/api/auth/logout/', {
          refresh_token: refreshToken,
        });
        console.log('Logout response:', response.data);
      }
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      // Clear tokens and user state
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setUser(null);
      setIsAuthenticated(false);
    }
  };

  const checkAuthStatus = async () => {
    const token = localStorage.getItem('access_token');
    if (!token) {
      setIsAuthenticated(false);
      setLoading(false);
      return;
    }

    try {
      const response = await api.get('/api/auth/profile/');
      const userData = response.data.user;
      const profileData = response.data.profile;

      if (userData) {
        // Flatten the structure to include role directly in user object
        const userWithRole = {
          ...userData,
          role: profileData?.role || null,
          profile: profileData
        };

        setUser(userWithRole);
        setIsAuthenticated(true);
      } else {
        throw new Error('Invalid user response');
      }
    } catch (error) {
      console.error('Auth check failed:', error);
      // Token might be expired, try to refresh
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        try {
          const refreshResponse = await axios.post(`${API_BASE_URL}/api/auth/token/refresh/`, {
            refresh: refreshToken,
          });

          localStorage.setItem('access_token', refreshResponse.data.access);

          // Try getting user data again
          const userResponse = await api.get('/api/auth/profile/');
          const userData = userResponse.data.user;
          const profileData = userResponse.data.profile;

          if (userData) {
            // Flatten the structure to include role directly in user object
            const userWithRole = {
              ...userData,
              role: profileData?.role || null,
              profile: profileData
            };

            setUser(userWithRole);
            setIsAuthenticated(true);
          } else {
            throw new Error('Invalid user response after refresh');
          }
        } catch (refreshError) {
          console.error('Token refresh failed:', refreshError);
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          setIsAuthenticated(false);
        }
      } else {
        setIsAuthenticated(false);
      }
    } finally {
      setLoading(false);
    }
  };

  // Check authentication status on mount
  useEffect(() => {
    checkAuthStatus();
  }, []);

  const updateProfile = async (profileData) => {
    try {
      const response = await api.put('/api/auth/profile/', profileData);
      const userData = response.data.user;
      const profileDataResponse = response.data.profile;

      if (userData) {
        // Flatten the structure to include role directly in user object
        const userWithRole = {
          ...userData,
          role: profileDataResponse?.role || null,
          profile: profileDataResponse
        };

        setUser(userWithRole);
        return { success: true, user: userWithRole };
      } else {
        return { success: false, error: 'Profile update failed' };
      }
    } catch (error) {
      console.error('Profile update error:', error);
      const errorMessage = error.response?.data?.error ||
                          error.response?.data?.message ||
                          'Profile update failed';
      return { success: false, error: errorMessage };
    }
  };

  const changePassword = async (passwordData) => {
    try {
      const response = await api.post('/api/auth/change-password/', passwordData);

      if (response.data.success) {
        return { success: true, message: response.data.message };
      } else {
        return { success: false, error: response.data.error || 'Password change failed' };
      }
    } catch (error) {
      console.error('Password change error:', error);
      const errorMessage = error.response?.data?.error ||
                          error.response?.data?.message ||
                          error.message ||
                          'Password change failed';

      // Handle validation errors
      if (error.response?.data?.details) {
        const details = Array.isArray(error.response.data.details)
          ? error.response.data.details.join(', ')
          : error.response.data.details;
        return { success: false, error: `${errorMessage}: ${details}` };
      }

      return { success: false, error: errorMessage };
    }
  };

  // Password reset functions
  const requestPasswordReset = async (email) => {
    try {
      console.log('🔄 Requesting password reset for:', email);
      console.log('🌐 API Base URL:', API_BASE_URL);

      const response = await api.post('/api/auth/request-password-reset/', {
        email: email.trim().toLowerCase()
      });

      console.log('✅ Password reset request successful:', response.data);

      return {
        success: true,
        message: response.data.message || 'Password reset link sent to your email'
      };
    } catch (error) {
      console.error('❌ Password reset request failed:', error);
      console.error('Error details:', {
        message: error.message,
        response: error.response?.data,
        status: error.response?.status,
        url: error.config?.url
      });

      if (error.code === 'NETWORK_ERROR' || error.message.includes('Network Error')) {
        return {
          success: false,
          error: 'Cannot connect to server. Please make sure the backend is running on http://127.0.0.1:8000'
        };
      }

      const errorMessage = error.response?.data?.error || error.response?.data?.details || 'Failed to send password reset email';
      return { success: false, error: errorMessage };
    }
  };

  const resetPassword = async (token, newPassword, confirmPassword) => {
    try {
      const response = await api.post('/api/auth/reset-password-confirm/', {
        token: token.trim(),
        new_password: newPassword,
        confirm_password: confirmPassword
      });

      return {
        success: true,
        message: response.data.message || 'Password reset successfully'
      };
    } catch (error) {
      console.error('Password reset failed:', error);

      const errorMessage = error.response?.data?.error || 'Failed to reset password';

      // Handle validation errors
      if (error.response?.data?.details) {
        const details = Array.isArray(error.response.data.details)
          ? error.response.data.details.join(', ')
          : error.response.data.details;
        return { success: false, error: `${errorMessage}: ${details}` };
      }

      return { success: false, error: errorMessage };
    }
  };

  const value = {
    user,
    isAuthenticated,
    loading,
    login,
    register,
    logout,
    updateProfile,
    changePassword,
    requestPasswordReset,
    resetPassword,
    api, // Expose the configured axios instance
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};
