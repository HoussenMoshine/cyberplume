/** Authentification par cookie de session. */
import { api } from './client.js';

export const authApi = {
  session: () => api.get('/auth/session'),
  login: (apiKey) => api.post('/auth/login', { api_key: apiKey }),
  // Mode invité : cookie de session posé sans saisir la clé API de l'app.
  guest: () => api.post('/auth/guest'),
  logout: () => api.post('/auth/logout'),
};
