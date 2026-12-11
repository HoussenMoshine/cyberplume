<template>
  <section v-if="summary" class="summary-card mt-4 pa-4 pa-sm-5">
    <div class="d-flex align-center mb-2">
      <h3 class="summary-title">Résumé du chapitre</h3>
      <v-spacer></v-spacer>
      <v-tooltip location="top" text="Régénérer le résumé">
        <template v-slot:activator="{ props }">
          <v-btn
            icon
            variant="text"
            size="small"
            :aria-label="'Régénérer le résumé'"
            @click="$emit('refresh-summary')"
            v-bind="props"
          >
            <v-icon>mdi-refresh</v-icon>
          </v-btn>
        </template>
      </v-tooltip>
    </div>
    <p class="summary-content mb-3">{{ summary }}</p>
    <v-btn
      @click="copySummary"
      color="primary"
      variant="tonal"
      size="small"
    >
      <v-icon left size="16">mdi-content-copy</v-icon>
      Copier le résumé
    </v-btn>
  </section>
</template>

<script setup>
import { defineProps, defineEmits } from 'vue';
import { useSnackbar } from '@/composables/useSnackbar';

const props = defineProps({
  summary: {
    type: String,
    default: null,
  },
});

const emit = defineEmits(['refresh-summary']);

// displaySnackbar (et non showSnackbar, qui est le booléen d'affichage du
// snackbar global partagé depuis la phase 6 — l'ancien code appelait ce
// booléen comme une fonction et le bouton « Copier » échouait).
const { displaySnackbar } = useSnackbar();

const copySummary = async () => {
  if (!props.summary) return;
  try {
    await navigator.clipboard.writeText(props.summary);
    displaySnackbar('Résumé copié dans le presse-papiers.', 'success');
  } catch (err) {
    console.error('Erreur lors de la copie du résumé: ', err);
    displaySnackbar('Impossible de copier le résumé.', 'error');
  }
};
</script>

<style scoped>
.summary-card {
  background-color: rgba(var(--v-theme-primary), 0.07);
  border: 1px solid rgba(var(--v-theme-primary), 0.16);
  border-left: 4px solid rgba(var(--v-theme-primary), 0.55);
  border-radius: 14px;
}
.summary-title {
  font-family: 'Merriweather', Georgia, serif;
  font-size: 1.02rem;
  font-weight: 700;
  color: rgb(var(--v-theme-on-surface));
}
.summary-content {
  font-size: 0.95rem;
  line-height: 1.65;
  white-space: pre-wrap;
  color: rgba(var(--v-theme-on-surface), 0.88);
}
</style>
