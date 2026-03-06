import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export default api;

// Auth
export const authAPI = {
  login: (username: string, password: string) =>
    api.post('/auth/login', new URLSearchParams({ username, password })),
  register: (data: { username: string; email: string; password: string; full_name: string }) =>
    api.post('/auth/register', data),
  getMe: () => api.get('/auth/me'),
};

// Projects
export const projectAPI = {
  list: (params?: { skip?: number; limit?: number; status?: string }) =>
    api.get('/projects', { params }),
  get: (id: number) => api.get(`/projects/${id}`),
  create: (data: { name: string; vehicle_model?: string; description?: string }) =>
    api.post('/projects', data),
  update: (id: number, data: Record<string, unknown>) => api.put(`/projects/${id}`, data),
  delete: (id: number) => api.delete(`/projects/${id}`),
};

// Documents
export const documentAPI = {
  list: (projectId: number, params?: { skip?: number; limit?: number }) =>
    api.get('/documents', { params: { project_id: projectId, ...params } }),
  upload: (projectId: number, file: File, version?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/documents/upload?project_id=${projectId}&version=${version || '1.0'}`, formData);
  },
  parse: (id: number) => api.post(`/documents/${id}/parse`),
  get: (id: number) => api.get(`/documents/${id}`),
  delete: (id: number) => api.delete(`/documents/${id}`),
};

// Requirements
export const requirementAPI = {
  list: (projectId: number, params?: Record<string, unknown>) =>
    api.get('/requirements', { params: { project_id: projectId, ...params } }),
  tree: (projectId: number) =>
    api.get('/requirements/tree', { params: { project_id: projectId } }),
  get: (id: number) => api.get(`/requirements/${id}`),
  create: (data: Record<string, unknown>) => api.post('/requirements', data),
  update: (id: number, data: Record<string, unknown>) => api.put(`/requirements/${id}`, data),
  delete: (id: number) => api.delete(`/requirements/${id}`),
};

// Test Cases
export const testcaseAPI = {
  list: (projectId: number, params?: Record<string, unknown>) =>
    api.get('/testcases', { params: { project_id: projectId, ...params } }),
  get: (id: number) => api.get(`/testcases/${id}`),
  create: (data: Record<string, unknown>) => api.post('/testcases', data),
  update: (id: number, data: Record<string, unknown>) => api.put(`/testcases/${id}`, data),
  delete: (id: number) => api.delete(`/testcases/${id}`),
  generate: (data: { requirement_ids: number[]; test_types?: string[]; include_signal_steps?: boolean }) =>
    api.post('/testcases/generate', data),
  trace: (id: number) => api.get(`/testcases/${id}/trace`),
};

// Signals
export const signalAPI = {
  list: (projectId: number, params?: Record<string, unknown>) =>
    api.get('/signals', { params: { project_id: projectId, ...params } }),
  get: (id: number) => api.get(`/signals/${id}`),
  create: (data: Record<string, unknown>) => api.post('/signals', data),
  batchCreate: (data: Record<string, unknown>[]) => api.post('/signals/batch', data),
  update: (id: number, data: Record<string, unknown>) => api.put(`/signals/${id}`, data),
  delete: (id: number) => api.delete(`/signals/${id}`),
};
