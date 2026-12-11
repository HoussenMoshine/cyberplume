<template>
  <v-dialog
    :model-value="modelValue"
    @update:model-value="emit('update:modelValue', $event)"
    persistent
    max-width="580px"
  >
    <v-card>
      <v-card-title class="text-h6">
        {{ isEdit ? 'Modifier le fournisseur IA' : 'Ajouter un fournisseur IA' }}
      </v-card-title>
      <v-card-text>
        <p class="text-body-2 text-medium-emphasis mb-4">
          Tout fournisseur compatible avec l'API OpenAI
          (<code>/v1/chat/completions</code>) : cloud, gateway ou serveur local.
          En quelques clics : choisissez un raccourci, collez votre clé — terminé.
        </p>

        <v-select
          v-if="!isEdit"
          v-model="presetId"
          :items="presetItems"
          item-title="title"
          item-value="presetId"
          label="Raccourci (pré-remplit l'URL)"
          
          hide-details="auto"
          class="mb-2"
          @update:model-value="applyPreset"
        />
        <p v-if="selectedPresetHint" class="text-body-2 text-medium-emphasis mb-3">
          {{ selectedPresetHint }}
        </p>

        <v-row>
          <v-col cols="12" sm="6">
            <v-text-field
              v-model="form.displayName"
              label="Nom affiché *"
              placeholder="Ex : Ollama (local)"
              
              hide-details="auto"
            />
          </v-col>
          <v-col cols="12" sm="6">
            <v-text-field
              v-model="form.providerId"
              label="Identifiant *"
              placeholder="Ex : ollama, deepseek, ma-gateway"
              
              :disabled="isEdit"
              :hint="isEdit ? 'Identifiant verrouillé après création' : 'Minuscules, chiffres, - et _'"
              persistent-hint
            />
          </v-col>
          <v-col cols="12">
            <v-text-field
              v-model="form.baseUrl"
              label="URL de base (API) *"
              placeholder="Ex : https://api.deepseek.com/v1 ou http://127.0.0.1:11434/v1"
              
              hide-details="auto"
            />
          </v-col>
          <v-col cols="12">
            <v-text-field
              v-model="form.apiKey"
              :label="form.requiresApiKey ? 'Clé API' : 'Clé API (optionnel)'"
              :placeholder="apiKeyPlaceholder"
              :type="form.showKey ? 'text' : 'password'"
              :append-icon="form.showKey ? 'mdi-eye-off' : 'mdi-eye'"
              @click:append="form.showKey = !form.showKey"
              
              hide-details="auto"
              autocomplete="off"
            />
          </v-col>
          <v-col cols="12" sm="7">
            <v-text-field
              v-model="form.defaultModel"
              label="Modèle par défaut (optionnel)"
              placeholder="Vide = premier modèle du listing"
              
              hide-details="auto"
            />
          </v-col>
          <v-col cols="12" sm="5" class="d-flex align-center">
            <v-switch
              v-model="form.requiresApiKey"
              label="Clé API requise"
              
              hide-details
              color="primary"
            />
          </v-col>
        </v-row>
        <p v-if="validationError" class="text-body-2 font-weight-medium text-error mt-3 mb-0">
          {{ validationError }}
        </p>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn text @click="close" :disabled="saving">Annuler</v-btn>
        <v-btn color="primary" @click="submit" :loading="saving" :disabled="!isValid">
          {{ isEdit ? 'Enregistrer' : 'Ajouter' }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue';
import {
  VDialog, VCard, VCardTitle, VCardText, VCardActions, VRow, VCol,
  VSelect, VTextField, VSwitch, VBtn, VSpacer,
} from 'vuetify/components';
import { PROVIDER_PRESETS } from '@/composables/useProviders.js';

const props = defineProps({
  modelValue: Boolean,
  // Fournisseur existant { provider_id, display_name, base_url, default_model,
  // requires_api_key, has_key_set } en modification, null en création.
  provider: { type: Object, default: null },
  saving: Boolean,
});
const emit = defineEmits(['update:modelValue', 'save']);

const isEdit = computed(() => !!props.provider);
const presetItems = PROVIDER_PRESETS.map((p) => ({
  ...p,
  title: p.displayName || 'Personnalisé (URL libre)',
}));
const presetId = ref('personnalise');
const selectedPresetHint = computed(
  () => presetItems.find((p) => p.presetId === presetId.value)?.hint || ''
);

const form = reactive({
  providerId: '',
  displayName: '',
  baseUrl: '',
  apiKey: '',
  defaultModel: '',
  requiresApiKey: true,
  showKey: false,
});

const apiKeyPlaceholder = computed(() => {
  if (isEdit.value && props.provider?.has_key_set) {
    return 'Laisser vide pour conserver la clé actuelle';
  }
  return form.requiresApiKey ? 'Collez votre clé API' : 'Aucune clé pour un serveur local';
});

const validationError = computed(() => {
  if (!form.displayName.trim()) return 'Le nom affiché est requis.';
  if (!isEdit.value && !/^[a-z0-9][a-z0-9_-]*$/i.test(form.providerId.trim())) {
    return "Identifiant invalide : minuscules, chiffres, '-' et '_', sans espaces.";
  }
  if (!/^https?:\/\/.+/i.test(form.baseUrl.trim())) {
    return 'URL de base invalide : elle doit commencer par http:// ou https://';
  }
  return null;
});
const isValid = computed(() => !validationError.value);

function applyPreset(id) {
  const preset = PROVIDER_PRESETS.find((p) => p.presetId === id);
  if (!preset) return;
  form.providerId = preset.providerId;
  form.displayName = preset.displayName;
  form.baseUrl = preset.baseUrl;
  form.requiresApiKey = preset.requiresApiKey;
}

function resetForm() {
  form.apiKey = '';
  form.showKey = false;
  form.defaultModel = '';
  presetId.value = 'personnalise';
  if (props.provider) {
    form.providerId = props.provider.provider_id;
    form.displayName = props.provider.display_name || '';
    form.baseUrl = props.provider.base_url || '';
    form.requiresApiKey = props.provider.requires_api_key !== false;
  } else {
    form.providerId = '';
    form.displayName = '';
    form.baseUrl = '';
    form.requiresApiKey = true;
  }
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) resetForm();
  }
);

function close() {
  emit('update:modelValue', false);
}

function submit() {
  if (!isValid.value) return;
  const payload = {
    display_name: form.displayName.trim(),
    base_url: form.baseUrl.trim(),
    api_key: form.apiKey.trim() || null,
    default_model: form.defaultModel.trim() || null,
    requires_api_key: form.requiresApiKey,
  };
  if (!isEdit.value) payload.provider_id = form.providerId.trim().toLowerCase();
  emit('save', payload);
}
</script>
