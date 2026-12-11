<template>
  <div> <!-- Div racine -->
    <div class="ai-toolbar" role="toolbar" aria-label="Réglages du modèle IA">
      <v-select
        v-model="selectedProvider"
        :items="providers"
        label="Fournisseur d'IA"
        item-title="title"
        item-value="value"
        prepend-inner-icon="mdi-server-network-outline"
        :disabled="loadingModels || errorLoadingModels"
        :error="errorLoadingModels"
        class="provider-select" @update:model-value="handleProviderChange"
        hide-details
      >
        <template v-slot:selection="{ item }">
          {{ item.title }}
        </template>
      </v-select>

      <!-- Recherche Modèle -->
      <v-text-field
        v-if="models.length > 5"
        v-model="modelSearch"
        label="Rechercher…"
        prepend-inner-icon="mdi-magnify"
        variant="outlined"
        clearable
        hide-details
        class="model-search-field"
      ></v-text-field>

      <!-- Modèle -->
      <v-select
        v-if="models.length > 0"
        v-model="selectedModel"
        :items="filteredModels"
        :label="modelLabel"
        item-title="formattedName"
        item-value="id"
        prepend-inner-icon="mdi-chip"
        :disabled="loadingModels || errorLoadingModels"
        :error="errorLoadingModels"
        class="model-select"
        persistent-placeholder
        hide-details
        @update:model-value="handleModelOrStyleChange"
      >
      </v-select>

      <!-- Style d'Écriture -->
      <v-select
        v-model="selectedStyleObject"
        :items="processedWritingStyles"
        label="Style d'écriture"
        item-title="text"
        return-object
        prepend-inner-icon="mdi-palette-outline"
        :disabled="loadingModels || errorLoadingModels || isCustomStyleActive"
        class="style-select"
        hide-details
        @update:model-value="handleModelOrStyleChange"
      >
      </v-select>

      <!-- Switch pour activer/désactiver le style personnalisé -->
      <v-switch
        v-if="customStyleDescription"
        :model-value="isCustomStyleActive"
        @update:model-value="handleSwitchChange"
        color="success"
        label="Style Analysé"
        density="compact"
        hide-details
        class="custom-style-switch"
      ></v-switch>

       <!-- Bouton pour ouvrir le dialogue d'analyse de style -->
       <v-tooltip location="bottom" text="Analyser un document pour définir un style personnalisé">
         <template v-slot:activator="{ props }">
           <v-btn
             v-bind="props"
             variant="tonal"
             color="secondary"
             size="default"
             class="analyze-style-btn"
             :disabled="loadingModels"
             @click="showStyleAnalysisDialog = true"
           >
             <IconPalette size="18" class="mr-1" />
             Analyser un style
           </v-btn>
         </template>
       </v-tooltip>


    </div>

    <!-- Alerte persistante en cas d'erreur de chargement des modèles -->
    <v-alert
      v-if="errorLoadingModels"
      type="error"
      density="comfortable"
      variant="tonal"
      class="mt-3"
      closable
      @update:model-value="errorLoadingModels = false"
    >
      Impossible de charger les modèles pour {{ providerInfo[selectedProvider]?.title || selectedProvider }}. Vérifiez la configuration et l'état du serveur.
    </v-alert>

    <!-- Snackbar : globale, montée par App.vue (état partagé useSnackbar) -->

    <!-- Dialogue d'analyse de style -->
    <StyleAnalysisDialog
      v-model="showStyleAnalysisDialog"
      @style-applied="handleStyleApplied"
    />

  </div> <!-- Fin de la div racine -->
</template>

<script setup>
import { logger } from '@/utils/logger.js';
import { ref, computed, onMounted, watch, defineEmits } from 'vue';
import { config } from '../config.js';
import { handleApiError } from '../utils/errorHandler.js';
// Importer writingStyles directement
import { useAIModels, writingStyles } from '@/composables/useAIModels.js';
import { useCustomStyle } from '@/composables/useCustomStyle.js';
import StyleAnalysisDialog from './dialogs/StyleAnalysisDialog.vue';
import { IconPalette } from '@tabler/icons-vue';
import { useSnackbar } from '@/composables/useSnackbar.js';

// --- Événements émis ---
const emit = defineEmits(['model-selected']);

// --- Snackbar globale (App.vue, état partagé phase 6) ---
const { displaySnackbar } = useSnackbar();
const showSnackbarMessage = (message, color = 'error', timeout = 5000) =>
  displaySnackbar(message, color, timeout);

// --- Utilisation des Composables ---
const {
  providerInfo,
  providers,
  availableModels,
  loadingModels,
  errorLoadingModels,
  fetchModels,
  fetchProviders,
  firstConfiguredProvider,
  selectDefaultModel,
} = useAIModels(showSnackbarMessage);

const {
  customStyleDescription,
  isCustomStyleActive,
  activeCustomStyleDescription,
  activateCustomStyle, // Utiliser pour activer
  deactivateCustomStyle, // Utiliser pour désactiver
  clearCustomStyle,
} = useCustomStyle();

// --- State local ---
const selectedProvider = ref(config.defaultProvider);
const selectedModel = ref(null);
// Initialiser avec l'objet 'normal' ou null
const findInitialStyle = () => writingStyles.find(s => s.value === 'normal') || null;
const selectedStyleObject = ref(findInitialStyle()); // Utiliser l'objet pour le v-select
const modelSearch = ref('');
const showStyleAnalysisDialog = ref(false);

// --- Computed Properties ---
const models = computed(() => availableModels[selectedProvider.value] || []);

const modelLabel = computed(() => {
  const title = providerInfo[selectedProvider.value]?.title;
  return title ? `Modèle ${title}` : 'Modèle';
});

const filteredModels = computed(() => {
  if (!modelSearch.value) {
    return models.value;
  }
  const searchTerm = modelSearch.value.toLowerCase();
  return models.value.filter(model =>
    model.formattedName?.toLowerCase().includes(searchTerm) ||
    model.description?.toLowerCase().includes(searchTerm) ||
    model.id?.toLowerCase().includes(searchTerm)
  );
});

// La liste des styles est maintenant statique
const processedWritingStyles = computed(() => {
  return Array.isArray(writingStyles) ? writingStyles.map(s => ({ ...s })) : [];
});


// --- Methods ---

// Gère le changement de modèle OU de style standard
const handleModelOrStyleChange = () => {  
  if (selectedStyleObject.value && selectedStyleObject.value.value !== 'custom') {
    if (isCustomStyleActive.value) {
      deactivateCustomStyle();
    }
  }
  emitSelection();
};

// Gère le changement d'état du v-switch
const handleSwitchChange = (newValue) => {
  if (newValue) {
    activateCustomStyle(); // Active via le composable
    // Optionnel: réinitialiser le select de style standard si nécessaire
    // selectedStyleObject.value = findInitialStyle();
  } else {
    deactivateCustomStyle(); // Désactive via le composable
  }
  emitSelection(); // Émettre l'état mis à jour
};


// Émet l'événement 'model-selected' avec l'état complet
const emitSelection = () => {
    // Si le style personnalisé est actif, sa description est utilisée, sinon la valeur du style standard sélectionné
    const finalStyleValue = isCustomStyleActive.value ? 'custom' : (selectedStyleObject.value?.value ?? 'normal');
    const styleDescToSend = isCustomStyleActive.value ? activeCustomStyleDescription.value : null;

    emit('model-selected', {
        provider: selectedProvider.value,
        model: selectedModel.value,
        style: finalStyleValue, // Envoyer 'custom' ou la valeur standard
        customStyleDescription: styleDescToSend // Envoyer la description seulement si actif
    });
    logger.log("Emitted model-selected:", {
        provider: selectedProvider.value,
        model: selectedModel.value,
        style: finalStyleValue,
        customStyleDescription: styleDescToSend
    });
};

const handleProviderChange = async (newProvider) => {
  logger.log(`[handleProviderChange] Début - newProvider: ${newProvider}`);
  modelSearch.value = '';
  selectedModel.value = null;
  errorLoadingModels.value = false;
  // Désactiver le style personnalisé lors du changement de fournisseur
  if (isCustomStyleActive.value) {
      deactivateCustomStyle();
  }
  selectedStyleObject.value = findInitialStyle(); // Revenir à l'objet 'normal'

  logger.log(`[handleProviderChange] Appel de fetchModels pour ${newProvider}...`);
  const success = await fetchModels(newProvider);
  if (success) {
      selectedModel.value = selectDefaultModel(newProvider);
      logger.log(`[handleProviderChange] Modèle par défaut sélectionné: ${selectedModel.value}`);
  } else {
      console.warn(`[handleProviderChange] Échec du chargement des modèles pour ${newProvider}`);
  }
  emitSelection();
  logger.log(`[handleProviderChange] Fin.`);
};


// Gère l'événement émis par le dialogue lorsque le style est appliqué
const handleStyleApplied = (appliedStyleDescription) => {
    logger.log("Style applied from dialog:", appliedStyleDescription);
    // Le composable a déjà activé le style (isCustomStyleActive est true).
    // Le switch devrait se mettre à jour automatiquement via :model-value="isCustomStyleActive"
    // On peut optionnellement remettre le select de style standard à 'normal'
    selectedStyleObject.value = findInitialStyle();
    emitSelection(); // Émettre le nouvel état avec le style personnalisé actif
    showSnackbarMessage("Style personnalisé appliqué avec succès !", 'success', 3000);
};


// --- Lifecycle ---
onMounted(async () => {
  logger.log("[ai-toolbar] Mounted. Fetching initial models...");
  selectedStyleObject.value = findInitialStyle();
  // Quelques clics : si le fournisseur par défaut n'a pas de clé mais qu'un
  // autre (natif configuré ou personnalisé, ex. Ollama local) est prêt,
  // on démarre directement dessus au lieu d'échouer sur le listing.
  await fetchProviders();
  selectedProvider.value = firstConfiguredProvider(selectedProvider.value);
  const success = await fetchModels(selectedProvider.value);
  if (success) {
    selectedModel.value = selectDefaultModel(selectedProvider.value);
    logger.log(`[ai-toolbar] Initial default model selected: ${selectedModel.value}`);
  } else {
     console.error("[ai-toolbar] Failed to fetch initial models.");
  }
  // S'assurer que l'état initial du style personnalisé est correctement reflété
  if (isCustomStyleActive.value) {
      logger.log("[ai-toolbar] Custom style was active on mount.");
      // Le switch devrait être activé par :model-value
      // On remet le select standard à normal
      selectedStyleObject.value = findInitialStyle();
  }
  emitSelection(); // Émettre l'état initial
});

// --- Watchers ---
// Plus besoin de watcher isCustomStyleActive pour mettre à jour selectedStyleObject


</script>

<style scoped>
/* Carte « réglages IA » : les noms de modèles ont la place de s'afficher
   entiers (avant : selects plafonnés à 200 px, libellés tronqués). */
.ai-toolbar {
  display: flex;
  gap: 12px;
  padding: 14px 16px;
  flex-wrap: wrap;
  align-items: flex-start;
  background-color: rgb(var(--v-theme-surface));
  border: 1px solid rgba(var(--v-theme-on-surface), 0.1);
  border-radius: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.provider-select {
  flex: 1 1 190px;
  min-width: 0;
}
.model-select {
  flex: 2 1 280px;
  min-width: 0;
}
.style-select {
  flex: 1 1 200px;
  min-width: 0;
}
.model-search-field {
  flex: 1 1 190px;
  min-width: 0;
}

.custom-style-switch {
  flex: 0 0 auto;
  padding-top: 6px;
}
.analyze-style-btn {
  flex: 0 0 auto;
  margin-top: 6px;
}

@media (max-width: 760px) {
  .ai-toolbar {
    flex-direction: column;
    align-items: stretch;
    padding: 12px;
  }
  .provider-select,
  .model-select,
  .style-select,
  .model-search-field,
  .custom-style-switch,
  .analyze-style-btn {
    width: 100%;
    flex: none;
  }
}
</style>