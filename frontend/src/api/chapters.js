/** Chapitres. */
import { api } from './client.js';

export const chaptersApi = {
  list: (projectId) => api.get(`/projects/${projectId}/chapters`),
  get: (chapterId) => api.get(`/chapters/${chapterId}`),
  create: (projectId, chapter) => api.post(`/projects/${projectId}/chapters`, chapter),
  update: (chapterId, chapter) => api.put(`/chapters/${chapterId}`, chapter),
  remove: (chapterId) => api.delete(`/chapters/${chapterId}`),
  reorder: (projectId, orderedIds) =>
    api.post(`/projects/${projectId}/chapters/reorder`, { ordered_ids: orderedIds }),
  generateSummary: (chapterId, aiSettings) =>
    api.post(`/chapters/${chapterId}/generate-summary`, {
      provider: aiSettings.provider,
      model: aiSettings.model,
    }),
  export: (chapterId, format) =>
    api.download(`/chapters/${chapterId}/export/${format}`, `chapitre_${chapterId}.${format}`),
};
