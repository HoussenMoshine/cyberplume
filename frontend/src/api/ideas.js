/** Scènes générées par IA. */
import { api } from './client.js';

export const ideasApi = {
  // `signal` (AbortSignal) permet d'arrêter une génération en cours.
  generateSceneIdeas: (requestData, signal) =>
    api.post('/ideas/scene/generate', requestData, { signal }),
};
