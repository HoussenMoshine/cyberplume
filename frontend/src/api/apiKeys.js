/** Clés API des fournisseurs IA (stockées chiffrées côté serveur). */
import { api } from './client.js';

export const apiKeysApi = {
  status: () => api.get('/api-keys-config/status'),
  save: (provider, apiKey) => api.post(`/api-keys-config/${provider}`, { api_key: apiKey }),
  remove: (provider) => api.delete(`/api-keys-config/${provider}`),
};
