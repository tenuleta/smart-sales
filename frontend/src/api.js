import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000';

// Create axios instance with default config
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Customers API
export const customersAPI = {
  getAll: () => api.get('/api/customers/'),
  getById: (id) => api.get(`/api/customers/${id}/`),
  create: (data) => api.post('/api/customers/', data),
  update: (id, data) => api.put(`/api/customers/${id}/`, data),
  delete: (id) => api.delete(`/api/customers/${id}/`),
};

// Products API
export const productsAPI = {
  getAll: () => api.get('/api/products/'),
  getById: (id) => api.get(`/api/products/${id}/`),
  create: (data) => api.post('/api/products/', data),
  update: (id, data) => api.put(`/api/products/${id}/`, data),
  delete: (id) => api.delete(`/api/products/${id}/`),
  getLowStock: () => api.get('/api/products/low_stock/'),
  getPerformance: (period = 'last_30_days') => api.get(`/api/products/performance/?period=${period}`),
  getRecommendations: (period = 'last_30_days') => api.get(`/api/products/recommendations/?period=${period}`),
};

// Sales API
export const salesAPI = {
  getAll: () => api.get('/api/sales/'),
  getById: (id) => api.get(`/api/sales/${id}/`),
  create: (data) => api.post('/api/sales/', data),
  update: (id, data) => api.put(`/api/sales/${id}/`, data),
  delete: (id) => api.delete(`/api/sales/${id}/`),
};

// Inventory API
export const inventoryAPI = {
  getAll: () => api.get('/api/inventory/'),
  getById: (id) => api.get(`/api/inventory/${id}/`),
  create: (data) => api.post('/api/inventory/', data),
  update: (id, data) => api.put(`/api/inventory/${id}/`, data),
  delete: (id) => api.delete(`/api/inventory/${id}/`),
};

// Forecasts API
export const forecastsAPI = {
  getAll: () => api.get('/api/forecasts/'),
  getById: (id) => api.get(`/api/forecasts/${id}/`),
  create: (data) => api.post('/api/forecasts/', data),
  update: (id, data) => api.put(`/api/forecasts/${id}/`, data),
  delete: (id) => api.delete(`/api/forecasts/${id}/`),
  generateForecast: (data) => api.post('/api/forecasts/generate_forecast/', data),
  autoGenerate: (data) => api.post('/api/forecasts/auto_generate/', data),
  getByProduct: (productId) => api.get(`/api/forecasts/by_product/?product_id=${productId}`),
  getAccuracyReport: () => api.get('/api/forecasts/accuracy_report/'),
  getDashboardSummary: () => api.get('/api/forecasts/dashboard_summary/'),
  getDashboard: (productId) => api.get(`/api/forecasts/dashboard/${productId}/`),
};

// Categories API
export const categoriesAPI = {
  getAll: () => api.get('/api/categories/'),
  getById: (id) => api.get(`/api/categories/${id}/`),
  create: (data) => api.post('/api/categories/', data),
  update: (id, data) => api.put(`/api/categories/${id}/`, data),
  delete: (id) => api.delete(`/api/categories/${id}/`),
  getWithCounts: () => api.get('/api/categories/with_counts/'),
  getProducts: (id) => api.get(`/api/categories/${id}/products/`),
};

// Notifications API
export const notificationsAPI = {
  getAll: () => api.get('/api/notifications/'),
  markAsRead: (id) => api.post(`/api/notifications/${id}/mark_read/`),
  markAllRead: () => api.post('/api/notifications/mark_all_read/'),
  getUnreadCount: () => api.get('/api/notifications/unread_count/'),
  generateInventoryNotifications: (data) => api.post('/api/notifications/generate_inventory_notifications/', data),
};

// Dashboard API
export const dashboardAPI = {
  getStats: () => api.get('/api/dashboard/'),
};

// Reports API
export const reportsAPI = {
  getSalesPerformance: (params = {}) => {
    const queryParams = new URLSearchParams(params).toString();
    return api.get(`/api/reports/sales-performance/?${queryParams}`);
  },
  getSalesRepPerformance: (params = {}) => {
    const queryParams = new URLSearchParams(params).toString();
    return api.get(`/api/reports/sales-rep-performance/?${queryParams}`);
  },
  getFinancialReport: (params = {}) => {
    const queryParams = new URLSearchParams(params).toString();
    return api.get(`/api/reports/financial/?${queryParams}`);
  },
  exportReport: (data) => api.post('/api/reports/export/', data, {
    responseType: 'blob' // For file downloads
  }),
};

export default api;
