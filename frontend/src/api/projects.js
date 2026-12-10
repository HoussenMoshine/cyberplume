/** Projets. */
import { api } from './client.js';

export const projectsApi = {
  list: () => api.get('/projects'),
  get: (projectId) => api.get(`/projects/${projectId}`),
  create: (project) => api.post('/projects', project),
  update: (projectId, project) => api.put(`/projects/${projectId}`, project),
  remove: (projectId) => api.delete(`/projects/${projectId}`),
  export: (projectId, format) =>
    api.download(`/projects/${projectId}/export/${format}`, `projet_${projectId}.${format}`),
};
