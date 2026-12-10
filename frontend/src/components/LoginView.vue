<template>
  <v-container class="fill-height d-flex align-center justify-center">
    <v-card max-width="460" width="100%" class="pa-6">
      <v-card-title class="text-h5 mb-2">Connexion à CyberPlume</v-card-title>
      <v-card-subtitle class="mb-4">
        Saisissez la clé API définie dans <code>backend/.env</code>. Elle n'est
        envoyée qu'une fois : le serveur pose ensuite un cookie de session.
      </v-card-subtitle>

      <v-form @submit.prevent="submit">
        <v-text-field
          v-model="apiKey"
          label="Clé API"
          type="password"
          autocomplete="current-password"
          autofocus
          :error-messages="errorMessage ? [errorMessage] : []"
          :disabled="loading"
          hide-details="auto"
        />

        <v-btn
          type="submit"
          color="primary"
          block
          class="mt-6"
          :loading="loading"
          :disabled="!apiKey"
        >
          Se connecter
        </v-btn>
      </v-form>
    </v-card>
  </v-container>
</template>

<script setup>
import { ref } from 'vue';
import { useAuth } from '@/composables/useAuth.js';

const emit = defineEmits(['authenticated']);
const { login, authError } = useAuth();

const apiKey = ref('');
const loading = ref(false);
const errorMessage = ref(null);

async function submit() {
  loading.value = true;
  errorMessage.value = null;
  const ok = await login(apiKey.value.trim());
  loading.value = false;
  if (ok) {
    apiKey.value = '';
    emit('authenticated');
  } else {
    errorMessage.value = authError.value || 'Connexion impossible.';
  }
}
</script>
