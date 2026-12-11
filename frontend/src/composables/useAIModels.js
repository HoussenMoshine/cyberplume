import { ref, reactive } from 'vue';
import { aiApi } from '@/api/ai.js';
import { handleApiError } from '@/utils/errorHandler.js';
import { logger } from '@/utils/logger.js';
import { useProviders } from '@/composables/useProviders.js';

// Données statiques (peuvent rester ici ou être importées si définies ailleurs)
export const writingStyles = [
  { text: 'Normal', value: 'normal' }, { text: 'Formel', value: 'formel' },
  { text: 'Créatif', value: 'creatif' }, { text: 'Technique', value: 'technique' },
  { text: 'Humoristique', value: 'humoristique' }, { text: 'Poétique', value: 'poetique' },
  { text: 'Sarcastique', value: 'sarcastique' }, // NOUVEAU
  { text: 'Adulte', value: 'adulte' },
  { text: 'Langage cru', value: 'langage_cru' }, // NOUVEAU
];


export function useAIModels(showSnackbar) {
  // Catalogue dynamique (natifs + fournisseurs personnalisés) partagé.
  const {
    providers,
    providerInfo,
    fetchProviders,
    providerTitle,
    defaultModelFor,
    firstConfiguredProvider,
  } = useProviders();
  // Charge le catalogue sans attendre : les sélecteurs se mettent à jour
  // dès qu'il arrive, le repli natif couvre l'intervalle.
  fetchProviders();

  const availableModels = reactive({}); // { provider: [models] }
  const loadingModels = ref(false);
  const errorLoadingModels = ref(false);

  const fetchModels = async (provider) => {
    if (!provider || availableModels[provider]?.length > 0) { // Ne recharge pas si déjà chargé
        // Si déjà chargé, s'assurer que l'état de chargement est correct
        const isLoading = loadingModels.value;
        // Ne pas remettre loadingModels à false ici, car un autre fetch pourrait être en cours pour un autre provider
        // loadingModels.value = false;
        return !isLoading; // Retourne true si ce n'était pas déjà en chargement pour ce provider
    }

    loadingModels.value = true;
    errorLoadingModels.value = false; // Reset l'erreur globale avant de fetch
    logger.log(`useAIModels: Fetching models for ${provider}...`);
    try {
      const data = await aiApi.models(provider);
      if (data && data.models) {
        const normalizedModels = data.models.map(model => {
          try {
            const baseModel = typeof model === 'string' ? { id: model, name: model } : { ...model };
            const name = baseModel.name?.toString() || baseModel.id?.toString() || '';
            const formattedName = name.replace(/^models\//, '');
            const normalized = {
              id: baseModel.id?.toString() || '',
              name: name,
              description: baseModel.description?.toString() || 'Aucune description',
              formattedName: formattedName
            };
            return normalized.id ? normalized : null;
          } catch (e) { console.error("Erreur normalisation modèle:", e, model); return null; }
        }).filter(m => m !== null);
        availableModels[provider] = normalizedModels;
        logger.log(`useAIModels: Models fetched for ${provider}:`, normalizedModels.length);
        return true; // Succès
      } else {
        throw new Error('Réponse API invalide.');
      }
    } catch (error) {
      if (showSnackbar) showSnackbar(handleApiError(error, `chargement des modèles pour ${providerTitle(provider)}`), 'error', 6000);
      availableModels[provider] = []; // Vide en cas d'erreur
      errorLoadingModels.value = true; // Indique une erreur globale de chargement
      return false; // Échec
    } finally {
      loadingModels.value = false; // Mettre à false seulement à la fin du fetch
    }
  };

  const selectDefaultModel = (provider) => {
    const models = availableModels[provider] || [];
    const defaultModelIdShort = defaultModelFor(provider);
    const foundDefault = defaultModelIdShort ? models.find(m => m.id === defaultModelIdShort || m.id.endsWith('/' + defaultModelIdShort)) : null;
    return foundDefault ? foundDefault.id : (models.length > 0 ? models[0].id : null);
  };

  return {
    // Catalogue dynamique (natifs + personnalisés) et repli statique inclus.
    providerInfo,
    // État réactif
    providers, // La liste formatée pour les selects
    availableModels,
    loadingModels,
    errorLoadingModels,

    // Méthodes
    fetchModels,
    fetchProviders,
    firstConfiguredProvider,
    selectDefaultModel,
  };
}
