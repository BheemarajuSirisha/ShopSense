import apiClient from './axios';

// Ensure baseURL defaults to '/api' for Vite reverse proxy routing
apiClient.defaults.baseURL = '/api';

export const authApi = {
  login: async (data) => {
    const res = await apiClient.post('/auth/login', data);
    return res.data;
  },
  registerVendor: async (data) => {
    const res = await apiClient.post('/auth/register/vendor', data);
    return res.data;
  },
  registerCustomer: async (data) => {
    const res = await apiClient.post('/auth/register/customer', data);
    return res.data;
  },
  getDemoTokens: async () => {
    const res = await apiClient.get('/auth/demo-tokens');
    return res.data;
  },
  getMe: async () => {
    const res = await apiClient.get('/auth/me');
    return res.data;
  },
};

export const vendorsApi = {
  getAll: async (params = {}) => {
    const res = await apiClient.get('/vendors', { params });
    return res.data || [];
  },
  getById: async (id) => {
    const res = await apiClient.get(`/vendors/${id}`);
    return res.data;
  },
  create: async (data) => {
    const res = await apiClient.post('/vendors', data);
    return res.data;
  },
  update: async (id, data) => {
    const res = await apiClient.put(`/vendors/${id}`, data);
    return res.data;
  },
  updateStatus: async (id, status) => {
    const res = await apiClient.patch(`/vendors/${id}/status`, { status });
    return res.data;
  },
};

export const productsApi = {
  getAll: async (params = {}) => {
    const res = await apiClient.get('/products', { params });
    return res.data || [];
  },
  getById: async (id) => {
    const res = await apiClient.get(`/products/${id}`);
    return res.data;
  },
  create: async (data) => {
    const res = await apiClient.post('/products', data);
    return res.data;
  },
  update: async (id, data) => {
    const res = await apiClient.put(`/products/${id}`, data);
    return res.data;
  },
  delete: async (id) => {
    const res = await apiClient.delete(`/products/${id}`);
    return res.data;
  },
};

export const inventoryApi = {
  getAll: async (params = {}) => {
    const res = await apiClient.get('/inventory', { params });
    return res.data || [];
  },
  getAlerts: async (params = {}) => {
    const res = await apiClient.get('/inventory/alerts', { params });
    return res.data || [];
  },
  getTurnover: async (params = {}) => {
    const res = await apiClient.get('/inventory/turnover', { params });
    return res.data || {};
  },
  getReplenishment: async (params = {}) => {
    const res = await apiClient.get('/inventory/replenishment', { params });
    return res.data || [];
  },
  confirmReplenishment: async (data) => {
    const res = await apiClient.post('/inventory/replenishment/confirm', data);
    return res.data;
  },
  getForecast: async (params = {}) => {
    const res = await apiClient.get('/inventory/forecast', { params });
    return res.data || {};
  },
  downloadForecastCsv: async (params = {}) => {
    const res = await apiClient.get('/inventory/forecast/csv', {
      params,
      responseType: 'blob'
    });
    return res.data;
  },
  getMovements: async (params = {}) => {
    const res = await apiClient.get('/inventory/movements', { params });
    return res.data || [];
  },
  getWarehouses: async () => {
    const res = await apiClient.get('/inventory/warehouses');
    return res.data || [];
  },
  update: async (id, data) => {
    const res = await apiClient.put(`/inventory/${id}`, data);
    return res.data;
  },
};

export const analyticsApi = {
  getRevenue: async () => {
    const res = await apiClient.get('/analytics/revenue');
    return res.data || {};
  },
  getVendorRevenue: async () => {
    const res = await apiClient.get('/analytics/vendor-revenue');
    return res.data || [];
  },
  getProductRevenue: async (params = {}) => {
    const res = await apiClient.get('/analytics/product-revenue', { params });
    return res.data || [];
  },
  getTopProducts: async (params = {}) => {
    const res = await apiClient.get('/analytics/top-product', { params });
    return res.data || [];
  },
  getMonthlyTrend: async () => {
    const res = await apiClient.get('/analytics/monthly-trend');
    return res.data || [];
  },
  getCategoryRevenue: async () => {
    const res = await apiClient.get('/analytics/category-revenue');
    return res.data || [];
  },
  getRecentActivity: async (limit = 8) => {
    const res = await apiClient.get('/analytics/recent-activity', { params: { limit } });
    return res.data || [];
  },
  getSalesOverview: async (period = '6m') => {
    const res = await apiClient.get('/analytics/sales-overview', { params: { period } });
    return res.data || [];
  },
  getCustomers: async (params = {}) => {
    const res = await apiClient.get('/analytics/customers', { params });
    return res.data || {};
  },
  getSegments: async (params = {}) => {
    const res = await apiClient.get('/analytics/segments', { params });
    return res.data || {};
  },
};

export const recommendationsApi = {
  get: async (params = {}) => {
    const res = await apiClient.get('/recommendations', { params });
    return res.data || [];
  },
  getEvaluation: async (params = {}) => {
    const res = await apiClient.get('/recommendations/evaluation', { params });
    return res.data || {};
  },
  trackInteraction: async (data) => {
    const res = await apiClient.post('/recommendations/interactions', data);
    return res.data;
  },
};

export const transactionsApi = {
  getAll: async (params = {}) => {
    const res = await apiClient.get('/transactions', { params });
    const items = Array.isArray(res.data) ? res.data : [];
    const total = parseInt(res.headers['x-total-count'] || items.length, 10);
    const pages = parseInt(res.headers['x-total-pages'] || Math.max(1, Math.ceil(total / (params.limit || 10))), 10);
    return { items, total, pages, data: items };
  },
  getRecent: async (limit = 8) => {
    const res = await apiClient.get('/transactions/recent', { params: { limit } });
    return res.data || [];
  },
  getById: async (id) => {
    const res = await apiClient.get(`/transactions/${id}`);
    return res.data;
  },
  create: async (data) => {
    const res = await apiClient.post('/transactions', data);
    return res.data;
  },
  cancel: async (id) => {
    const res = await apiClient.post(`/transactions/${id}/cancel`);
    return res.data;
  },
};
