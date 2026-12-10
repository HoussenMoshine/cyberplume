/** Analyse de style et analyses de contenu. */
import { api } from './client.js';

export const styleApi = {
  analyzeUpload: (formData) => api.post('/style/analyze-upload', formData),
};

export const analysisApi = {
  consistency: (projectId) => api.post('/analyze/consistency', { project_id: projectId }),
  chapterContent: (chapterId, payload) =>
    api.post(`/chapters/${chapterId}/analyze-content`, payload),
};
