import { api } from './client'

const data = (request) => request.then((r) => r.data)

export const authApi = {
  register: (body) => data(api.post('/auth/register', body)),
  login: (body) => data(api.post('/auth/login', body)),
  logout: () => api.post('/auth/logout'),
}

export const projectsApi = {
  list: (params) => data(api.get('/projects', { params })),
  get: (id) => data(api.get(`/projects/${id}`)),
  create: (body) => data(api.post('/projects', body)),
  update: (id, body) => data(api.put(`/projects/${id}`, body)),
  remove: (id) => api.delete(`/projects/${id}`),
  addMember: (id, email) => data(api.post(`/projects/${id}/members`, { email })),
  removeMember: (id, userId) => api.delete(`/projects/${id}/members/${userId}`),
  activity: (id, params) => data(api.get(`/projects/${id}/activity`, { params })),
}

export const tasksApi = {
  list: (params) => data(api.get('/tasks', { params })),
  get: (id) => data(api.get(`/tasks/${id}`)),
  create: (projectId, body) => data(api.post(`/projects/${projectId}/tasks`, body)),
  update: (id, body) => data(api.patch(`/tasks/${id}`, body)),
  remove: (id) => api.delete(`/tasks/${id}`),
}

export const dashboardApi = {
  get: () => data(api.get('/dashboard/stats')),
}
