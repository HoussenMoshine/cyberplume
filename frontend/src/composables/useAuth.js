import { ref } from 'vue';
import { authApi } from '@/api/auth.js';

// État partagé au niveau module : une seule session pour toute l'application.
const isAuthenticated = ref(false);
const authReady = ref(false);
const authError = ref(null);
let listenerAttached = false;

function attachUnauthorizedListener() {
  if (listenerAttached || typeof window === 'undefined') return;
  listenerAttached = true;
  // Le client HTTP signale toute réponse 401 : on retombe sur la page de connexion.
  window.addEventListener('cyberplume:unauthorized', () => {
    isAuthenticated.value = false;
  });
}

export function useAuth() {
  attachUnauthorizedListener();

  async function checkSession() {
    authError.value = null;
    try {
      const data = await authApi.session();
      isAuthenticated.value = !!data.authenticated;
    } catch (error) {
      // Serveur injoignable : on n'affiche pas la page de connexion à tort.
      isAuthenticated.value = false;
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
      return true;
    } catch (error) {
      authError.value =
        error.response?.status === 401 ? 'Clé API invalide.' : error.message;
      return false;
    }
  }

  async function logout() {
    try {
      await authApi.logout();
    } finally {
      isAuthenticated.value = false;
    }
  }

  return {
    isAuthenticated,
    authReady,
    authError,
    checkSession,
    login,
    logout,
  };
}
