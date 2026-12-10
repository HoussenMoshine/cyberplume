/** Appels IA : modèles et génération de texte. */
import { api } from './client.js';

export const aiApi = {
  models: (provider) => api.get(`/models/${provider}`),
  generate: (payload, signal) => api.post('/generate/text', payload, { signal }),
};
