import { api } from './client'

const data = (request) => request.then((r) => r.data)

export const authApi = {
  register: (body) => data(api.post('/auth/register', body)),
  login: (body) => data(api.post('/auth/login', body)),
  logout: () => api.post('/auth/logout'),
  activity: (params) => data(api.get('/auth/activity', { params })),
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

export const attachmentsApi = {
  list: (taskId) => data(api.get(`/tasks/${taskId}/attachments`)),
  upload: (taskId, file) => {
    const form = new FormData()
    form.append('file', file)
    return data(api.post(`/tasks/${taskId}/attachments`, form, { timeout: 120000 }))
  },
  download: (id) => data(api.get(`/attachments/${id}/download`, { responseType: 'blob' })),
  remove: (id) => api.delete(`/attachments/${id}`),
}

export const dashboardApi = {
  get: () => data(api.get('/dashboard/stats')),
}
