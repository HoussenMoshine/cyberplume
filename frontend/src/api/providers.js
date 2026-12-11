/** Fournisseurs IA : catalogue commun et fournisseurs personnalisés. */
import { api } from './client.js';

export const providersApi = {
  // GET /providers : natifs + personnalisés, avec état de configuration.
  catalog: () => api.get('/providers'),
  customList: () => api.get('/custom-providers'),
  createCustom: (payload) => api.post('/custom-providers', payload),
  updateCustom: (providerId, payload) => api.put(`/custom-providers/${providerId}`, payload),
  removeCustom: (providerId) => api.delete(`/custom-providers/${providerId}`),
};
