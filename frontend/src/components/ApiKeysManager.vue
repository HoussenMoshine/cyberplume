<template>
  <v-container class="config-page">
    <!-- Section pour les Clés API -->
    <v-card class="pa-5 pa-sm-6 mb-6 config-card" elevation="1">
      <v-card-title class="text-h5 mb-4">
        Gestion des Clés API des Fournisseurs IA
      </v-card-title>
      <v-card-subtitle class="mb-4">
        Configurez ici vos clés API personnelles pour accéder aux services d'IA. Ces clés sont stockées localement et chiffrées.
      </v-card-subtitle>

      <v-alert v-if="errorLoadingStatus" type="error" density="comfortable" variant="tonal" class="mb-4">
        Erreur lors du chargement du statut des clés API: {{ errorLoadingStatus }}
      </v-alert>
      <v-alert v-if="successMessage" type="success" density="comfortable" variant="tonal" class="mb-4">
        {{ successMessage }}
      </v-alert>
      <v-alert v-if="errorMessage" type="error" density="comfortable" variant="tonal" class="mb-4">
        {{ errorMessage }}
      </v-alert>

      <v-row v-if="isLoadingStatus">
        <v-col cols="12" class="text-center">
          <v-progress-circular indeterminate color="primary"></v-progress-circular>
          <p>Chargement du statut des clés...</p>
        </v-col>
      </v-row>

      <v-form v-else @submit.prevent="() => {}">
        <div v-for="provider in providers" :key="provider.name" class="mb-6">
          <v-row align="center">
            <v-col cols="12" md="3">
              <span class="text-subtitle-1 font-weight-bold">{{ provider.displayName }}</span>
              <v-chip size="small" variant="tonal" :color="provider.isSet ? 'success' : 'default'" class="ml-2">
                {{ provider.isSet ? 'Configurée' : 'Non configurée' }}
              </v-chip>
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                v-model="provider.apiKeyInput"
                :label="`Clé API pour ${provider.displayName}`"
                :placeholder="provider.isSet ? 'Clé configurée (laisser vide pour ne pas changer)' : 'Entrez votre clé API'"
                :type="provider.showKey ? 'text' : 'password'"
                :append-icon="provider.showKey ? 'mdi-eye-off' : 'mdi-eye'"
                @click:append="provider.showKey = !provider.showKey"
                hide-details="auto"
                class="mb-2"
              ></v-text-field>
            </v-col>
            <v-col cols="12" md="3" class="d-flex align-center">
              <v-btn
                color="primary"
                variant="flat"
                @click="saveApiKey(provider)"
                :loading="provider.isSaving"
                :disabled="!provider.apiKeyInput && !provider.isSet"
                class="mr-2"
              >
                <v-icon left>mdi-content-save</v-icon>
                Enregistrer
              </v-btn>
              <v-btn
                v-if="provider.isSet"
                color="error"
                variant="outlined"
                @click="initiateDeleteApiKey(provider)"
                :loading="provider.isDeleting"
                icon
                title="Supprimer la clé API"
                aria-label="Supprimer la clé API"
              >
                <v-icon>mdi-delete</v-icon>
              </v-btn>
            </v-col>
          </v-row>
           <v-divider v-if="provider.name !== providers[providers.length -1].name" class="mt-4"></v-divider>
        </div>
      </v-form>

      <v-divider class="my-6"></v-divider>

      <!-- Fournisseurs personnalisés (OpenAI-compatibles) -->
      <v-row align="center" class="mb-2">
        <v-col cols="12" sm="8">
          <span class="text-subtitle-1 font-weight-bold">Fournisseurs personnalisés (OpenAI-compatibles)</span>
          <p class="text-body-2 text-medium-emphasis mb-0">
            OpenAI, DeepSeek, Groq, Ollama/LM Studio locaux, gateway… Raccourci pré-rempli, clé à coller : quelques clics.
          </p>
        </v-col>
        <v-col cols="12" sm="4" class="text-right">
          <v-btn color="primary" variant="flat" @click="openAddCustomDialog">
            <v-icon left>mdi-plus</v-icon>
            Ajouter un fournisseur
          </v-btn>
        </v-col>
      </v-row>

      <p v-if="customProviders.length === 0" class="text-body-2 text-medium-emphasis mb-0">
        Aucun fournisseur personnalisé pour le moment. Cliquez sur « Ajouter un fournisseur » pour commencer.
      </p>
      <div v-for="(custom, index) in customProviders" :key="custom.provider_id" class="mb-3">
        <v-row align="center">
          <v-col cols="12" md="6">
            <span class="text-subtitle-1 font-weight-bold">{{ custom.display_name }}</span>
            <v-chip
              size="small"
              variant="tonal"
              :color="custom.has_key_set ? 'success' : (!custom.requires_api_key ? 'info' : 'warning')"
              class="ml-2"
            >
              {{ custom.has_key_set ? 'Configurée' : (!custom.requires_api_key ? 'Local sans clé' : 'Clé manquante') }}
            </v-chip>
            <div class="text-body-2 text-medium-emphasis provider-meta">
              {{ custom.provider_id }} • {{ custom.base_url }}
              <span v-if="custom.default_model">• modèle : {{ custom.default_model }}</span>
            </div>
          </v-col>
          <v-col cols="12" md="6" class="d-flex justify-end">
            <v-btn
              size="small"
              variant="tonal"
              color="primary"
              @click="testCustomProvider(custom)"
              :loading="testingProviderId === custom.provider_id"
              class="mr-1"
            >
              <v-icon left size="16">mdi-connection</v-icon>
              Tester
            </v-btn>
            <v-btn icon variant="text" size="small" @click="openEditCustomDialog(custom)" title="Modifier" aria-label="Modifier le fournisseur">
              <v-icon size="18">mdi-pencil</v-icon>
            </v-btn>
            <v-btn icon variant="text" size="small" color="error" @click="initiateDeleteCustomProvider(custom)" title="Supprimer" aria-label="Supprimer le fournisseur">
              <v-icon size="18">mdi-delete</v-icon>
            </v-btn>
          </v-col>
        </v-row>
        <v-divider v-if="index < customProviders.length - 1" class="mt-3"></v-divider>
      </div>
    </v-card>

    <!-- Section pour les Préférences d'Affichage -->
    <v-card class="pa-5 pa-sm-6 config-card" elevation="1">
      <v-card-title class="text-h5 mb-4">
        Préférences d'Affichage
      </v-card-title>
      <v-card-subtitle class="mb-4">
        Ajustez la taille du texte de l'application et de l'éditeur.
      </v-card-subtitle>
      
      <v-row align="center" class="mt-2">
        <v-col cols="12" sm="3" class="text-subtitle-1 font-weight-medium">
          Taille de la police
        </v-col>
        <v-col cols="12" sm="9">
          <v-slider
            v-model="fontSize"
            :min="12"
            :max="24"
            :step="1"
            color="primary"
            thumb-label
            hide-details
          >
            <template v-slot:append>
              <span class="text-h6 font-weight-light ml-2">{{ fontSize }}px</span>
            </template>
          </v-slider>
        </v-col>
      </v-row>
    </v-card>

    <!-- Dialogue de confirmation de suppression -->
    <v-dialog v-model="showDeleteDialog" persistent max-width="500px">
      <v-card>
        <v-card-title class="text-h5">Confirmer la suppression</v-card-title>
        <v-card-text>
          Êtes-vous sûr de vouloir supprimer la clé API pour 
          <strong>{{ providerToDelete?.displayName }}</strong> ?
          Cette action est irréversible.
        </v-card-text>
        <v-card-actions>
          <v-spacer></v-spacer>
          <v-btn variant="text" @click="cancelDeleteApiKey">Annuler</v-btn>
          <v-btn
            color="error"
            variant="flat"
            @click="confirmDeleteApiKey"
            :loading="providerToDelete?.isDeleting"
          >
            Supprimer
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Ajout / modification d'un fournisseur personnalisé -->
    <custom-provider-dialog
      v-model="showCustomDialog"
      :provider="customToEdit"
      :saving="customSaving"
      @save="saveCustomProvider"
    />

    <!-- Confirmation de suppression d'un fournisseur personnalisé -->
    <v-dialog v-model="showDeleteCustomDialog" persistent max-width="500px">
      <v-card>
        <v-card-title class="text-h5">Supprimer ce fournisseur ?</v-card-title>
        <v-card-text>
          <strong>{{ customToDelete?.display_name }}</strong> ({{ customToDelete?.provider_id }})
          et sa clé seront supprimés. Cette action est irréversible.
        </v-card-text>
        <v-card-actions>
          <v-spacer></v-spacer>
          <v-btn variant="text" @click="showDeleteCustomDialog = false">Annuler</v-btn>
          <v-btn
            color="error"
            variant="flat"
            @click="confirmDeleteCustomProvider"
            :loading="customToDelete?.isDeleting"
          >
            Supprimer
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

  </v-container>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { apiKeysApi } from '@/api/apiKeys.js';
import { providersApi } from '@/api/providers.js';
import { aiApi } from '@/api/ai.js';
import { useSnackbar } from '@/composables/useSnackbar';
import { useTypography } from '@/composables/useTypography';
import { useProviders } from '@/composables/useProviders.js';
import { logger } from '@/utils/logger.js';
import CustomProviderDialog from './dialogs/CustomProviderDialog.vue';

const { fontSize } = useTypography();

const { displaySnackbar } = useSnackbar();
const { invalidateProviders, fetchProviders } = useProviders();

function errorDetail(error, fallback) {
  return error.response?.data?.detail || error.message || fallback;
}

const providers = ref([
  { name: 'gemini', displayName: 'Google Gemini', apiKeyInput: '', isSet: false, showKey: false, isSaving: false, isDeleting: false },
  { name: 'mistral', displayName: 'Mistral AI', apiKeyInput: '', isSet: false, showKey: false, isSaving: false, isDeleting: false },
  { name: 'openrouter', displayName: 'OpenRouter', apiKeyInput: '', isSet: false, showKey: false, isSaving: false, isDeleting: false },
]);

const isLoadingStatus = ref(true);
const errorLoadingStatus = ref(null);
const successMessage = ref('');
const errorMessage = ref('');

// Pour le dialogue de confirmation
const showDeleteDialog = ref(false);
const providerToDelete = ref(null);

// Fournisseurs personnalisés (OpenAI-compatibles)
const customProviders = ref([]);
const showCustomDialog = ref(false);
const customToEdit = ref(null);
const customSaving = ref(false);
const showDeleteCustomDialog = ref(false);
const customToDelete = ref(null);
const testingProviderId = ref(null);

const fetchApiKeysStatus = async () => {
  isLoadingStatus.value = true;
  errorLoadingStatus.value = null;
  try {
    const statusData = await apiKeysApi.status();
    providers.value.forEach(p => {
      const status = statusData.find(s => s.provider_name === p.name);
      if (status) {
        p.isSet = status.has_key_set;
      }
    });
  } catch (error) {
    console.error("Erreur lors de la récupération du statut des clés API:", error);
    const detailError = error.response?.data?.detail || error.message || 'Une erreur inconnue est survenue lors du chargement du statut.';
    errorLoadingStatus.value = detailError;
    displaySnackbar(detailError, 'error');
  } finally {
    isLoadingStatus.value = false;
  }
};

const saveApiKey = async (provider) => {
  if (!provider.apiKeyInput) {
    if(provider.isSet) {
        displaySnackbar(`Clé pour ${provider.displayName} non modifiée.`, 'info');
        return;
    }
    displaySnackbar(`Veuillez entrer une clé API pour ${provider.displayName}.`, 'warning');
    return;
  }
  provider.isSaving = true;
  try {
    await apiKeysApi.save(provider.name, provider.apiKeyInput);
    provider.isSet = true;
    displaySnackbar(`Clé API pour ${provider.displayName} sauvegardée avec succès.`, 'success');
    await fetchApiKeysStatus(); // Recharger le statut
  } catch (error) {
    console.error(`Erreur lors de la sauvegarde de la clé API pour ${provider.displayName}:`, error);
    const detailError = error.response?.data?.detail || error.message || 'Une erreur inconnue est survenue lors de la sauvegarde.';
    displaySnackbar(detailError, 'error');
  } finally {
    provider.isSaving = false;
  }
};

const initiateDeleteApiKey = (provider) => {
  providerToDelete.value = provider;
  showDeleteDialog.value = true;
};

const cancelDeleteApiKey = () => {
  showDeleteDialog.value = false;
  if (providerToDelete.value) {
    providerToDelete.value.isDeleting = false;
  }
  providerToDelete.value = null;
};

const confirmDeleteApiKey = async () => {
  if (!providerToDelete.value) return;

  const provider = providerToDelete.value;
  provider.isDeleting = true;
  
  try {
    await apiKeysApi.remove(provider.name);
    displaySnackbar(`Clé API pour ${provider.displayName} supprimée avec succès.`, 'success');
    provider.isSet = false;
    provider.apiKeyInput = '';
    showDeleteDialog.value = false;
    providerToDelete.value = null;
    await fetchApiKeysStatus(); // Recharger le statut
  } catch (error) {
    console.error(`Erreur lors de la suppression de la clé API pour ${provider.displayName}:`, error);
    const detailError = error.response?.data?.detail || error.message || 'Une erreur inconnue est survenue lors de la suppression.';
    displaySnackbar(detailError, 'error');
  } finally {
    provider.isDeleting = false;
  }
};

const fetchCustomProviders = async () => {
  try {
    customProviders.value = await providersApi.customList();
  } catch (error) {
    logger.error("Erreur lors du chargement des fournisseurs personnalisés:", error);
    displaySnackbar(errorDetail(error, 'Chargement des fournisseurs personnalisés impossible.'), 'error');
  }
};

const refreshProviderCatalog = async () => {
  invalidateProviders();
  await fetchProviders(true);
};

const openAddCustomDialog = () => {
  customToEdit.value = null;
  showCustomDialog.value = true;
};

const openEditCustomDialog = (custom) => {
  customToEdit.value = custom;
  showCustomDialog.value = true;
};

const saveCustomProvider = async (payload) => {
  customSaving.value = true;
  try {
    if (customToEdit.value) {
      await providersApi.updateCustom(customToEdit.value.provider_id, payload);
      displaySnackbar(`Fournisseur ${payload.display_name} mis à jour.`, 'success');
    } else {
      await providersApi.createCustom(payload);
      displaySnackbar(`Fournisseur ${payload.display_name} ajouté.`, 'success');
    }
    showCustomDialog.value = false;
    customToEdit.value = null;
    await fetchCustomProviders();
    await refreshProviderCatalog();
  } catch (error) {
    logger.error("Erreur lors de l'enregistrement du fournisseur personnalisé:", error);
    displaySnackbar(errorDetail(error, "Enregistrement impossible."), 'error');
  } finally {
    customSaving.value = false;
  }
};

const testCustomProvider = async (custom) => {
  testingProviderId.value = custom.provider_id;
  try {
    const data = await aiApi.models(custom.provider_id);
    const count = data.models?.length || 0;
    const first = data.models?.[0]?.id;
    displaySnackbar(
      first
        ? `${custom.display_name} : connexion OK, ${count} modèle(s), premier : ${first}`
        : `${custom.display_name} : connexion OK, mais aucun modèle renvoyé.`,
      'success'
    );
  } catch (error) {
    logger.error(`Erreur de test pour ${custom.display_name}:`, error);
    displaySnackbar(
      `${custom.display_name} : ${errorDetail(error, 'connexion impossible.')}`,
      'error'
    );
  } finally {
    testingProviderId.value = null;
  }
};

const initiateDeleteCustomProvider = (custom) => {
  customToDelete.value = custom;
  showDeleteCustomDialog.value = true;
};

const confirmDeleteCustomProvider = async () => {
  if (!customToDelete.value) return;
  const provider = customToDelete.value;
  provider.isDeleting = true;
  try {
    await providersApi.removeCustom(provider.provider_id);
    displaySnackbar(`Fournisseur ${provider.display_name} supprimé.`, 'success');
    showDeleteCustomDialog.value = false;
    customToDelete.value = null;
    await fetchCustomProviders();
    await refreshProviderCatalog();
  } catch (error) {
    logger.error("Erreur lors de la suppression du fournisseur personnalisé:", error);
    displaySnackbar(errorDetail(error, 'Suppression impossible.'), 'error');
  } finally {
    provider.isDeleting = false;
  }
};

onMounted(() => {
  fetchApiKeysStatus();
  fetchCustomProviders();
});
</script>

<style scoped>
.config-page {
  max-width: 1040px;
}
.config-card {
  border: 1px solid rgba(var(--v-theme-on-surface), 0.1);
  border-radius: 16px;
  background-color: rgb(var(--v-theme-surface));
}
/* Les URLs de fournisseurs peuvent être longues : retour à la ligne net
   plutôt que débordement de la carte. */
.provider-meta {
  overflow-wrap: anywhere;
  line-height: 1.5;
}
</style>