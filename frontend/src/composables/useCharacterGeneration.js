// frontend/src/composables/useCharacterGeneration.js
// Logique de génération IA d'un personnage (extraite de CharacterManager
// en phase 6, reprise verbatim), utilisée par GenerateCharacterDialog.
import { ref, reactive, computed } from 'vue';
import { logger } from '@/utils/logger.js';
import { config } from '@/config.js';
import { charactersApi } from '@/api/characters.js';
import { aiApi } from '@/api/ai.js';
import { handleApiError } from '@/utils/errorHandler.js';
import { useProviders } from '@/composables/useProviders.js';

const writingStyles = [
  { text: 'Normal', value: 'normal' }, { text: 'Formel', value: 'formel' },
  { text: 'Créatif', value: 'creatif' }, { text: 'Technique', value: 'technique' },
  { text: 'Humoristique', value: 'humoristique' }, { text: 'Poétique', value: 'poetique' },
  { text: 'Adulte', value: 'adulte' },
];

export function useCharacterGeneration(showSnackbar) {
  // --- State Génération IA ---
  const promptDetails = ref('');
  const isGenerating = ref(false);
  const generationError = ref(null);
  const generatedCharacter = ref(null);
  const isSavingCharacter = ref(false);

  const generationOptions = reactive({
    ethnicity: '',
    gender: null,
    approxAge: '',
    nationality: '',
    job: '',
    clothing: ''
  });

  // State Sélecteurs IA (catalogue dynamique natifs + personnalisés)
  const {
    providers,
    providerInfo,
    fetchProviders,
    providerTitle,
    defaultModelFor,
    firstConfiguredProvider,
  } = useProviders();
  const availableModels = reactive({});
  const loadingModels = ref(false);
  const errorLoadingModels = ref(false);
  const selectedProvider = ref(config.defaultProvider);
  const selectedModel = ref(null);
  const selectedStyle = ref('normal');
  const modelSearch = ref('');

  // --- Computed ---
  const filteredModels = computed(() => {
    const modelsForProvider = availableModels[selectedProvider.value] || [];
    if (!modelSearch.value) {
      return modelsForProvider;
    }
    const searchTerm = modelSearch.value.toLowerCase();
    return modelsForProvider.filter(model =>
      model.formattedName?.toLowerCase().includes(searchTerm) ||
      model.description?.toLowerCase().includes(searchTerm) ||
      model.id?.toLowerCase().includes(searchTerm)
    );
  });

  // --- Methods ---
  const fetchModels = async (provider = selectedProvider.value) => {
    if (!provider) return;
    logger.log(`[fetchModels] Début pour provider: ${provider}`);
    loadingModels.value = true;
    errorLoadingModels.value = false;

    try {
      const data = await aiApi.models(provider);
      if (data && data.models) {
         const normalizedModels = data.models.map(model => {
           try {
             const baseModel = typeof model === 'string' ? { id: model, name: model } : { ...model };
             const name = baseModel.name?.toString() ? baseModel.name.toString() : (baseModel.id?.toString() || '');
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
         logger.log(`Normalized models for ${provider}:`, availableModels[provider]);

         const currentModelIsValid = availableModels[provider].some(m => m.id === selectedModel.value);
         if (!currentModelIsValid || !selectedModel.value) {
             const defaultModelIdShort = defaultModelFor(provider);
             const foundDefault = defaultModelIdShort ? availableModels[provider].find(m => m.id === defaultModelIdShort || m.id.endsWith('/' + defaultModelIdShort)) : null;
             selectedModel.value = foundDefault ? foundDefault.id : (availableModels[provider].length > 0 ? availableModels[provider][0].id : null);
             logger.log(`Selected default/first model ID for ${provider}: ${selectedModel.value}`);
         } else {
             logger.log(`Current model ${selectedModel.value} is still valid for ${provider}.`);
         }

      } else {
         console.error('Réponse API invalide ou structure de données inattendue:', data);
         throw new Error('Réponse API invalide ou structure de données inattendue.');
      }
    } catch (error) {
      const userMessage = handleApiError(error, `chargement des modèles pour ${providerTitle(provider)}`);
      showSnackbar(userMessage, 'error', 6000);
      availableModels[provider] = [];
      selectedModel.value = null;
      errorLoadingModels.value = true;
    } finally {
      loadingModels.value = false;
      logger.log(`[fetchModels] Fin pour provider: ${provider}`);
    }
  };

  const handleProviderChange = async (newProvider) => {
    logger.log(`Provider changed to: ${newProvider}`);
    selectedProvider.value = newProvider;
    modelSearch.value = '';
    selectedModel.value = null;
    if (!availableModels[newProvider] || availableModels[newProvider].length === 0) {
      await fetchModels(newProvider);
    } else {
       const models = availableModels[newProvider];
       const defaultModelIdShort = defaultModelFor(newProvider);
       const foundDefault = defaultModelIdShort ? models.find(m => m.id === defaultModelIdShort || m.id.endsWith('/' + defaultModelIdShort)) : null;
       selectedModel.value = foundDefault ? foundDefault.id : (models.length > 0 ? models[0].id : null);
       logger.log(`Using cached models for ${newProvider}. Selected default/first model ID: ${selectedModel.value}`);
    }
  };

  const submitGeneration = async () => {
    isGenerating.value = true;
    generationError.value = null;
    generatedCharacter.value = null;
    isSavingCharacter.value = false;

    const provider = selectedProvider.value;
    const model = selectedModel.value;
    const style = selectedStyle.value;

    if (!provider || !model) {
        generationError.value = "Veuillez sélectionner un fournisseur et un modèle IA.";
        isGenerating.value = false;
        return;
    }

    try {
      const result = await charactersApi.generate({
        provider: provider,
        model: model,
        style: style,
        prompt_details: promptDetails.value || null,
        ethnicity: generationOptions.ethnicity || null,
        gender: generationOptions.gender || null,
        approx_age: generationOptions.approxAge || null,
        nationality: generationOptions.nationality || null,
        job: generationOptions.job || null,
        clothing: generationOptions.clothing || null,
      });
      generatedCharacter.value = result;

    } catch (error) {
      generationError.value = handleApiError(error, 'génération du personnage');
      console.error("Character generation error:", error);
    } finally {
      isGenerating.value = false;
    }
  };

  // Sauvegarde du personnage généré : true si succès (le dialogue ferme
  // et notifie le parent), false sinon (erreur affichée en snackbar).
  const saveGenerated = async () => {
     if (!generatedCharacter.value) return false;
     isSavingCharacter.value = true;
     try {
       await charactersApi.create({
         name: generatedCharacter.value.name,
         description: generatedCharacter.value.description,
         backstory: generatedCharacter.value.backstory,
       });
       showSnackbar('Personnage ajouté avec succès !', 'success');
       return true;
     } catch (error) {
       showSnackbar(handleApiError(error, 'ajout du personnage'), 'error');
       console.error("Save generated character error:", error);
       return false;
     } finally {
       isSavingCharacter.value = false;
     }
  };

  // Ouverture : réinitialiser puis charger les modèles si nécessaire
  // (reprend l'ancien openGenerateDialog).
  const prepareOpen = async () => {
    promptDetails.value = '';
    generationError.value = null;
    generatedCharacter.value = null;
    isSavingCharacter.value = false;
    generationOptions.ethnicity = '';
    generationOptions.gender = null;
    generationOptions.approxAge = '';
    generationOptions.nationality = '';
    generationOptions.job = '';
    generationOptions.clothing = '';

    // Catalogue à jour (fournisseurs ajoutés entre-temps) et bascule vers
    // le premier fournisseur configuré si celui courant n'a pas de clé.
    await fetchProviders();
    selectedProvider.value = firstConfiguredProvider(selectedProvider.value);

    if (!availableModels[selectedProvider.value] || availableModels[selectedProvider.value].length === 0) {
        fetchModels(selectedProvider.value);
    } else if (!selectedModel.value || !availableModels[selectedProvider.value].some(m => m.id === selectedModel.value)) {
        const models = availableModels[selectedProvider.value];
        const defaultModelIdShort = defaultModelFor(selectedProvider.value);
        const foundDefault = defaultModelIdShort ? models.find(m => m.id === defaultModelIdShort || m.id.endsWith('/' + defaultModelIdShort)) : null;
        selectedModel.value = foundDefault ? foundDefault.id : (models.length > 0 ? models[0].id : null);
    }
  };

  return {
    providerInfo,
    writingStyles,
    promptDetails,
    isGenerating,
    generationError,
    generatedCharacter,
    isSavingCharacter,
    generationOptions,
    providers,
    availableModels,
    loadingModels,
    errorLoadingModels,
    selectedProvider,
    selectedModel,
    selectedStyle,
    modelSearch,
    filteredModels,
    fetchModels,
    handleProviderChange,
    submitGeneration,
    saveGenerated,
    prepareOpen,
  };
}
