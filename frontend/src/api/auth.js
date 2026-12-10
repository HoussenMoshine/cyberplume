/** Authentification par cookie de session. */
import { api } from './client.js';

export const authApi = {
  session: () => api.get('/auth/session'),
  login: (apiKey) => api.post('/auth/login', { api_key: apiKey }),
  logout: () => api.post('/auth/logout'),
};
