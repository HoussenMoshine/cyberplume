import { ref } from 'vue';
import { authApi } from '@/api/auth.js';

// État partagé au niveau module : une seule session pour toute l'application.
const isAuthenticated = ref(false);
const isGuest = ref(false);
const guestEnabled = ref(true);
const authReady = ref(false);
const authError = ref(null);
let listenerAttached = false;

function attachUnauthorizedListener() {
  if (listenerAttached || typeof window === 'undefined') return;
  listenerAttached = true;
  // Le client HTTP signale toute réponse 401 : on retombe sur la page de connexion.
  window.addEventListener('cyberplume:unauthorized', () => {
    isAuthenticated.value = false;
    isGuest.value = false;
  });
}

export function useAuth() {
  attachUnauthorizedListener();

  async function checkSession() {
    authError.value = null;
    try {
      const data = await authApi.session();
      isAuthenticated.value = !!data.authenticated;
      isGuest.value = !!data.guest;
      if (data.guest_enabled !== undefined) guestEnabled.value = !!data.guest_enabled;
    } catch (error) {
      // Serveur injoignable : on n'affiche pas la page de connexion à tort.
      isAuthenticated.value = false;
      isGuest.value = false;
      authError.value = error.message;
    } finally {
      authReady.value = true;
    }
    return isAuthenticated.value;
  }

  async function login(apiKey) {
    authError.value = null;
    try {
      await authApi.login(apiKey);
      isAuthenticated.value = true;
      isGuest.value = false;
      return true;
    } catch (error) {
      authError.value =
        error.response?.status === 401 ? 'Clé API invalide.' : error.message;
      return false;
    }
  }

  async function loginAsGuest() {
    authError.value = null;
    try {
      await authApi.guest();
      isAuthenticated.value = true;
      isGuest.value = true;
      return true;
    } catch (error) {
      authError.value =
        error.response?.status === 403
          ? 'Mode invité désactivé côté serveur.'
          : error.message;
      return false;
    }
  }

  async function logout() {
    try {
      await authApi.logout();
    } finally {
      isAuthenticated.value = false;
      isGuest.value = false;
    }
  }

  return {
    isAuthenticated,
    isGuest,
    guestEnabled,
    authReady,
    authError,
    checkSession,
    login,
    loginAsGuest,
    logout,
  };
}
