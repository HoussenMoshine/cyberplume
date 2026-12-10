/** Idées de scènes. */
import { api } from './client.js';

export const ideasApi = {
  generateSceneIdeas: (requestData) => api.post('/ideas/scene/generate', requestData),
};
