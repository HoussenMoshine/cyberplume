// Configuration statique du frontend.
// L'URL de l'API et l'authentification sont gérées par src/api/client.js :
// toutes les requêtes passent par /api et le cookie de session HttpOnly.
//
// Les fournisseurs sélectionnables ne sont PAS codés en dur ici : le
// catalogue vient de GET /api/providers (natifs + personnalisés saisis
// dans l'onglet Configuration, voir useProviders.js). Ce bloc ne sert
// qu'aux replis des fournisseurs natifs quand le catalogue est absent.
export const config = {
  defaultProvider: 'gemini',
  // Aucun modèle codé en dur : defaultModel null signifie « premier modèle
  // retourné par GET /api/models/{provider} » (voir useProviders.js pour
  // le modèle par défaut propre à chaque fournisseur personnalisé).
  providers: {
    gemini: { defaultModel: null },
    mistral: { defaultModel: null },
    openrouter: { defaultModel: null }
  }
};
