<template>
  <div class="action-panel-wrapper">
    <v-card flat class="action-panel pa-4 pa-sm-5" rounded="xl">
      <v-card-title class="text-h6 px-0 pt-0 pb-1 action-panel-title">Assistant d'écriture</v-card-title>
      <p class="text-body-2 text-medium-emphasis mb-4">
        Les actions lisent le curseur, la sélection ou le chapitre entier,
        puis proposent un texte à relire avant insertion.
      </p>

      <v-btn
        @click="$emit('continue')"
        :disabled="loading"
        :loading="loading && currentAction === 'continue'"
        color="primary"
        variant="flat"
        block
        size="large"
        class="justify-start mb-4"
        title="Continuer l'écriture à partir du curseur"
      >
        <template v-slot:prepend>
          <IconPencilPlus size="22" class="mr-2"/>
        </template>
        Continuer
      </v-btn>
      <p class="action-hint text-body-2 text-medium-emphasis">Prolonge le texte depuis le curseur, dans le ton du chapitre.</p>

      <v-btn
        @click="$emit('dialogue')"
        :disabled="loading"
        :loading="loading && currentAction === 'dialogue'"
        color="secondary"
        variant="tonal"
        block
        size="large"
        class="justify-start mb-4"
        title="Générer un dialogue basé sur la sélection ou le contexte"
      >
         <template v-slot:prepend>
           <IconMessages size="22" class="mr-2"/>
         </template>
        Dialogue
      </v-btn>
      <p class="action-hint text-body-2 text-medium-emphasis">Écrit un échange à partir de la sélection ou du contexte.</p>

      <v-btn
        @click="$emit('suggest')"
        :disabled="loading"
        :loading="loading && currentAction === 'suggest'"
        color="accent"
        variant="tonal"
        block
        size="large"
        class="justify-start"
        title="Générer une suggestion basée sur le contexte actuel"
      >
        <template v-slot:prepend>
          <IconBulb size="22" class="mr-2"/>
        </template>
        Suggérer
      </v-btn>
      <p class="action-hint text-body-2 text-medium-emphasis mb-0">Des pistes pour la suite, sans modifier le texte.</p>

      <v-btn
        v-if="loading"
        @click="$emit('cancel')"
        color="error"
        variant="outlined"
        block
        class="mt-5"
        title="Annuler l'action IA en cours"
      >
         <template v-slot:prepend>
           <IconX size="20" class="mr-2"/>
         </template>
        Annuler « {{ actionLabel }} »
      </v-btn>
    </v-card>
  </div>
</template>

<script setup>
import { defineProps, defineEmits, computed } from 'vue';
import { VCard, VCardTitle, VBtn } from 'vuetify/components';
import { IconBulb, IconPencilPlus, IconMessages, IconX } from '@tabler/icons-vue';

const props = defineProps({
  loading: {
    type: Boolean,
    default: false
  },
  currentAction: {
    type: String,
    default: null
  }
});

defineEmits(['suggest', 'continue', 'dialogue', 'cancel']);

const ACTION_LABELS = {
  suggest: 'Suggérer',
  continue: 'Continuer',
  dialogue: 'Dialogue',
  reformulate: 'Reformuler',
  shorten: 'Raccourcir',
  expand: 'Développer',
};
const actionLabel = computed(() => ACTION_LABELS[props.currentAction] || 'Action IA');
</script>

<style scoped>
/* Sticky dans le flux (avant : position fixed fragile qui recouvrait l'éditeur). */
.action-panel-wrapper {
  position: sticky;
  top: 84px;
}
.action-panel {
  background-color: rgb(var(--v-theme-surface));
  border: 1px solid rgba(var(--v-theme-on-surface), 0.1);
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.06);
}
.action-panel-title {
  font-family: 'Merriweather', Georgia, serif;
}
.action-hint {
  margin: -8px 2px 16px;
  line-height: 1.45;
}
</style>
