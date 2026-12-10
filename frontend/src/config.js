// Configuration statique du frontend.
// L'URL de l'API et l'authentification sont gérées par src/api/client.js :
// toutes les requêtes passent par /api et le cookie de session HttpOnly.
export const config = {
  defaultProvider: 'gemini',
  // Aucun modèle codé en dur : defaultModel null signifie « premier modèle
  // retourné par GET /api/models/{provider} » (voir les replis dans
  // useAIModels.js, CharacterManager.vue, GenerateSceneIdeasDialog.vue).
  providers: {
    gemini: { defaultModel: null },
    mistral: { defaultModel: null },
    openrouter: { defaultModel: null }
  }
};
