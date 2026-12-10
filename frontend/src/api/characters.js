/** Personnages. */
import { api } from './client.js';

export const charactersApi = {
  list: () => api.get('/characters/'),
  create: (character) => api.post('/characters/', character),
  update: (characterId, character) => api.put(`/characters/${characterId}`, character),
  remove: (characterId) => api.delete(`/characters/${characterId}`),
  generate: (payload) => api.post('/characters/generate', payload),
};
