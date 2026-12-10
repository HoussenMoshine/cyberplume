// Configuration statique du frontend.
// L'URL de l'API et l'authentification sont gérées par src/api/client.js :
// toutes les requêtes passent par /api et le cookie de session HttpOnly.
export const config = {
  defaultProvider: 'gemini',
  providers: {
    gemini: {
      defaultModel: 'gemini-1.5-flash-latest' // Mis à jour vers un modèle plus récent et recommandé
    },
    mistral: {
      defaultModel: 'mistral-medium'
    },
    openrouter: {
      defaultModel: 'anthropic/claude-3-opus-20240229'
    }
  }
};
