// frontend/src/composables/useSnackbar.js
import { ref } from 'vue';

// État au niveau module (phase 6) : toutes les instances de useSnackbar()
// partagent les mêmes refs. Avant, chaque appel créait ses propres refs,
// donc un message déclenché depuis un composable/composant n'apparaissait
// pas dans le <VSnackbar> monté par App.vue.
const showSnackbar = ref(false);
const snackbarMessage = ref('');
const snackbarColor = ref('info'); // Default color
const snackbarTimeout = ref(3000); // Default timeout

const displaySnackbar = (message, color = 'info', timeout = 3000) => {
  snackbarMessage.value = message;
  snackbarColor.value = color;
  snackbarTimeout.value = timeout;
  showSnackbar.value = true;
};

export function useSnackbar() {
  // Retourner les refs et la fonction pour être utilisés par les composants
  // Note: showSnackbar est retourné pour être utilisé avec v-model sur VSnackbar
  return {
    showSnackbar,
    snackbarMessage,
    snackbarColor,
    snackbarTimeout,
    displaySnackbar, // La fonction pour déclencher l'affichage
  };
}
