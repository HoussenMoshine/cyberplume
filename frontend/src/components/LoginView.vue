<template>
  <v-container class="fill-height d-flex align-center justify-center login-screen">
    <v-card max-width="480" width="100%" class="pa-6 pa-sm-8 login-card" elevation="2">
      <div class="text-center mb-5">
        <v-avatar color="primary" size="60" class="mb-3" rounded="xl">
          <IconFeather size="30" color="white" />
        </v-avatar>
        <h1 class="text-h5 font-weight-bold mb-2">Bienvenue dans CyberPlume</h1>
        <p class="text-body-2 text-medium-emphasis mb-0 login-intro">
          Votre atelier d'écriture local : projets, chapitres, personnages
          et assistance IA — sans compte, sans nuage.
        </p>
      </div>

      <v-form @submit.prevent="submit">
        <v-text-field
          v-model="apiKey"
          label="Clé API de l'application"
          type="password"
          autocomplete="current-password"
          autofocus
          prepend-inner-icon="mdi-key-outline"
          :error-messages="errorMessage ? [errorMessage] : []"
          :disabled="loading"
          hide-details="auto"
        />
        <p class="text-body-2 text-medium-emphasis mt-3 mb-0">
          Clé définie dans <code>backend/.env</code> : elle n'est envoyée
          qu'une fois, le serveur pose ensuite un cookie de session.
        </p>

        <v-btn
          type="submit"
          color="primary"
          variant="flat"
          size="large"
          block
          class="mt-5"
          :loading="loading"
          :disabled="!apiKey"
        >
          Se connecter
        </v-btn>
      </v-form>

      <template v-if="guestEnabled">
        <div class="d-flex align-center my-5">
          <v-divider class="flex-grow-1" />
          <span class="mx-3 text-body-2 font-weight-medium text-medium-emphasis">OU</span>
          <v-divider class="flex-grow-1" />
        </div>

        <v-btn
          variant="outlined"
          color="secondary"
          size="large"
          block
          :loading="guestLoading"
          :disabled="loading"
          @click="submitGuest"
        >
          <v-icon start>mdi-account-outline</v-icon>
          Continuer en invité
        </v-btn>
        <p class="text-body-2 text-medium-emphasis mt-3 mb-0">
          Accès local sans clé API : écrivez librement et configurez vos
          fournisseurs IA dans l'onglet Configuration. Les fonctions IA ne
          fonctionneront qu'une fois un fournisseur configuré.
        </p>
      </template>
    </v-card>
  </v-container>
</template>

<script setup>
import { ref } from 'vue';
import { useAuth } from '@/composables/useAuth.js';
import { IconFeather } from '@tabler/icons-vue';

const emit = defineEmits(['authenticated']);
const { login, loginAsGuest, guestEnabled, authError } = useAuth();

const apiKey = ref('');
const loading = ref(false);
const guestLoading = ref(false);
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

async function submitGuest() {
  guestLoading.value = true;
  errorMessage.value = null;
  const ok = await loginAsGuest();
  guestLoading.value = false;
  if (ok) {
    apiKey.value = '';
    emit('authenticated');
  } else {
    errorMessage.value = authError.value || 'Mode invité impossible.';
  }
}
</script>

<style scoped>
/* Carte « papier » posée sur le fond crème (ou nuit) de l'application. */
.login-card {
  border: 1px solid rgba(var(--v-theme-on-surface), 0.09);
}
.login-intro {
  max-width: 38ch;
  margin-inline: auto;
}
.login-card code {
  font-family: inherit;
  font-weight: 700;
  color: rgba(var(--v-theme-on-surface), 0.9);
  background-color: transparent;
  padding: 0;
}
</style>
