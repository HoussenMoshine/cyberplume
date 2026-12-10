<template>
  <v-dialog v-model="isOpen" persistent max-width="700px">
    <v-card style="position: relative;">
      <!-- NOUVEAU : Div pour l'image de fond -->
      <div :style="characterBackgroundImageStyle"></div>

      <!-- Contenu existant du dialogue, enveloppé -->
      <div class="character-dialog-content-overlay">
        <v-card-title>
          <span class="text-h5">Générer un Personnage par IA</span>
        </v-card-title>
        <v-card-text>
          <v-container>
             <!-- Indicateur chargement modèles -->
             <v-progress-linear v-if="loadingModels" indeterminate color="secondary" class="mb-2"></v-progress-linear>
             <v-alert v-if="errorLoadingModels" type="error" density="compact" class="mb-2">
               Impossible de charger les modèles pour {{ providerInfo[selectedProvider]?.title || selectedProvider }}.
             </v-alert>

            <v-row>
              <!-- Sélecteurs Provider/Modèle/Style -->
              <v-col cols="12" sm="4">
                 <v-select
                   v-model="selectedProvider"
                   :items="providers"
                   label="Fournisseur d'IA"
                   item-title="title"
                   item-value="value"
                   :disabled="loadingModels || isGenerating"
                   density="compact"
                   hide-details
                   @update:model-value="handleProviderChange"
                 ></v-select>
              </v-col>
              <v-col cols="12" sm="4">
                 <!-- Champ de recherche pour les modèles -->
                 <v-text-field
                   v-if="availableModels[selectedProvider]?.length > 5"
                   v-model="modelSearch"
                   label="Rechercher modèle..."
                   density="compact"
                   variant="outlined"
                   clearable
                   hide-details
                   class="mb-2"
                 ></v-text-field>
                 <v-select
                   v-model="selectedModel"
                   :items="filteredModels"
                   label="Modèle"
                   item-title="formattedName"
                   item-value="id"
                   :disabled="loadingModels || isGenerating || !selectedProvider || availableModels[selectedProvider]?.length === 0"
                   :no-data-text="loadingModels ? 'Chargement...' : 'Aucun modèle disponible'"
                   density="compact"
                   hide-details
                 ></v-select>
              </v-col>
              <v-col cols="12" sm="4">
                 <v-select
                   v-model="selectedStyle"
                   :items="writingStyles"
                   label="Style d'écriture"
                   item-title="text"
                   item-value="value"
                   :disabled="loadingModels || isGenerating"
                   density="compact"
                   hide-details
                 ></v-select>
              </v-col>

              <!-- Champs pour caractéristiques -->
              <v-col cols="12" sm="6" md="4">
                <v-text-field
                  v-model="generationOptions.ethnicity"
                  label="Ethnie (optionnel)"
                  density="compact"
                  clearable
                  :disabled="isGenerating"
                  hide-details
                ></v-text-field>
              </v-col>
              <v-col cols="12" sm="6" md="4">
                <v-select
                  v-model="generationOptions.gender"
                  :items="['Homme', 'Femme', 'Autre', 'Non spécifié']"
                  label="Sexe (optionnel)"
                  density="compact"
                  clearable
                  :disabled="isGenerating"
                  hide-details
                ></v-select>
              </v-col>
              <v-col cols="12" sm="6" md="4">
                <v-text-field
                  v-model="generationOptions.approxAge"
                  label="Âge approximatif (optionnel)"
                  placeholder="Ex: 30 ans, Adolescent"
                  density="compact"
                  clearable
                  :disabled="isGenerating"
                  hide-details
                ></v-text-field>
              </v-col>
              <v-col cols="12" sm="6" md="4">
                <v-text-field
                  v-model="generationOptions.nationality"
                  label="Nationalité (optionnel)"
                  density="compact"
                  clearable
                  :disabled="isGenerating"
                  hide-details
                ></v-text-field>
              </v-col>
              <!-- NOUVEAU: Champs Métier et Vêtements -->
              <v-col cols="12" sm="6" md="4">
                <v-text-field
                  v-model="generationOptions.job"
                  label="Métier (optionnel)"
                  placeholder="Ex: Ingénieur, Artiste"
                  density="compact"
                  clearable
                  :disabled="isGenerating"
                  hide-details
                ></v-text-field>
              </v-col>
              <v-col cols="12" sm="6" md="4">
                <v-text-field
                  v-model="generationOptions.clothing"
                  label="Vêtements (optionnel)"
                  placeholder="Ex: Costume sombre, Robe légère"
                  density="compact"
                  clearable
                  :disabled="isGenerating"
                  hide-details
                ></v-text-field>
              </v-col>


              <!-- Champ pour les indications utilisateur -->
              <v-col cols="12">
                <v-textarea
                  v-model="promptDetails"
                  label="Autres indications (optionnel)"
                  placeholder="Ex: Traits de caractère spécifiques, tics, secrets..."
                  rows="3"
                  auto-grow
                  clearable
                  :disabled="isGenerating"
                ></v-textarea>
              </v-col>

              <!-- Zone pour afficher le résultat -->
              <v-col cols="12" v-if="generatedCharacter || generationError || isGenerating">
                 <v-divider class="my-3"></v-divider>
                 <v-progress-linear v-if="isGenerating" indeterminate color="primary" class="mb-3"></v-progress-linear>
                 <v-alert v-if="generationError && !isGenerating" type="error" density="compact" class="mb-3">
                    {{ generationError }}
                 </v-alert>
                 <div v-if="generatedCharacter && !isGenerating">
                    <h3 class="mb-2">Résultat :</h3>
                    <v-card variant="outlined" class="pa-3">
                       <p><strong>Nom:</strong> {{ generatedCharacter.name }}</p>
                       <p><strong>Description:</strong> {{ generatedCharacter.description || 'N/A' }}</p>
                       <p><strong>Backstory:</strong> {{ generatedCharacter.backstory || 'N/A' }}</p>
                    </v-card>
                    <v-btn color="success" class="mt-3" @click="saveGeneratedCharacter" :loading="isSavingCharacter">
                       Sauvegarder ce personnage
                    </v-btn>
                 </div>
              </v-col>

            </v-row>
          </v-container>
        </v-card-text>
        <v-card-actions>
          <v-spacer></v-spacer>
          <v-btn color="grey darken-1" text @click="closeGenerateDialog" :disabled="isGenerating">
            Fermer
          </v-btn>
          <v-btn
            color="primary"
            @click="submitGeneration"
            :loading="isGenerating"
            :disabled="isGenerating || loadingModels || !selectedProvider || !selectedModel"
          >
            Générer
          </v-btn>
        </v-card-actions>
      </div> <!-- Fin de .character-dialog-content-overlay -->
    </v-card>
  </v-dialog>
</template>

<script setup>
import { computed, watch } from 'vue';
import { useSnackbar } from '@/composables/useSnackbar.js';
import { useCharacterGeneration } from '@/composables/useCharacterGeneration.js';
import {
  VContainer, VSpacer, VBtn, VDivider, VRow, VCol,
  VDialog, VCard, VCardTitle, VCardText, VTextarea, VCardActions, VAlert,
  VProgressLinear, VSelect, VTextField
} from 'vuetify/components';
import CharacterBackgroundURL from '@/assets/character2.svg';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
});
const emit = defineEmits(['update:modelValue', 'saved']);
const isOpen = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
});
const { displaySnackbar: showSnackbar } = useSnackbar();

const {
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
  handleProviderChange,
  submitGeneration,
  saveGenerated,
  prepareOpen,
} = useCharacterGeneration(showSnackbar);

const characterBackgroundImageStyle = computed(() => ({
  backgroundImage: `url(${CharacterBackgroundURL})`,
  opacity: 0.060,
  position: 'absolute',
  top: 0,
  left: 0,
  right: 0,
  bottom: 0,
  zIndex: 0,
  backgroundSize: 'cover',
  backgroundPosition: 'center center',
  pointerEvents: 'none',
}));

const closeGenerateDialog = () => {
  isOpen.value = false;
};

const saveGeneratedCharacter = async () => {
  if (await saveGenerated()) {
    emit('saved');
    isOpen.value = false;
  }
};

watch(() => props.modelValue, (open) => {
  if (open) prepareOpen();
});
</script>

<style scoped>
.character-dialog-content-overlay {
  position: relative;
  z-index: 1;
  background-color: transparent;
}
</style>
