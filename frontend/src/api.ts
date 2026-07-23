import axios from 'axios';

const API_URL = 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_URL,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  const tenantId = localStorage.getItem('tenantId');

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  if (tenantId) {
    config.headers['X-Tenant-ID'] = tenantId;
  }
  return config;
});

export const authAPI = {
  login: async (email: string, password: string) => {
    const formData = new URLSearchParams();
    formData.append('username', email); // OAuth2 expects username
    formData.append('password', password);
    const { data } = await api.post('/auth/token', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
    return data;
  },
  getTenants: async () => {
    const { data } = await api.get('/auth/tenants');
    return data; // returns list of { tenant_id, role, client_id, tenant: { id, name } }
  }
};

export const projectsAPI = {
  getProjects: async () => {
    const { data } = await api.get('/projects/');
    return data;
  },
  getDashboard: async (projectId: string) => {
    const { data } = await api.get(`/projects/${projectId}/dashboard`);
    return data;
  },
  createProject: async (project: any) => {
    const { data } = await api.post('/projects/', project);
    return data;
  },
  getClients: async () => {
    const { data } = await api.get('/projects/clients');
    return data;
  }
};

export const tasksAPI = {
  getTasks: async (projectId: string) => {
    const { data } = await api.get(`/tasks/?project_id=${projectId}`);
    return data;
  },
  createTask: async (task: any) => {
    const { data } = await api.post('/tasks/', task);
    return data;
  },
  updateTask: async (taskId: string, updates: any) => {
    const { data } = await api.put(`/tasks/${taskId}`, updates);
    return data;
  },
  getComments: async (taskId: string) => {
    const { data } = await api.get(`/tasks/${taskId}/comments`);
    return data;
  },
  createComment: async (taskId: string, comment: any) => {
    const { data } = await api.post(`/tasks/${taskId}/comments`, comment);
    return data;
  },
  getFiles: async (taskId: string) => {
    const { data } = await api.get(`/tasks/${taskId}/files`);
    return data;
  },
  uploadFile: async (taskId: string, file: any) => {
    const { data } = await api.post(`/tasks/${taskId}/files`, file);
    return data;
  },
  approveFile: async (taskId: string, fileId: string, status: string) => {
    const { data } = await api.put(`/tasks/${taskId}/files/${fileId}/approve`, { status });
    return data;
  },
  getTime: async (taskId: string) => {
    const { data } = await api.get(`/tasks/${taskId}/time`);
    return data;
  },
  logTime: async (taskId: string, entry: any) => {
    const { data } = await api.post(`/tasks/${taskId}/time`, entry);
    return data;
  }
};
