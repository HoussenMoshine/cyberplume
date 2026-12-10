<template>
  <div class="mb-2 d-flex align-center" v-if="!isDistractionFree">
    <v-chip v-if="chapterId" color="blue" label size="small">
      Chapitre Actif
    </v-chip>
    <v-chip v-else color="grey" label size="small">
      Aucun contenu sélectionné
    </v-chip>

    <span v-if="title" class="ml-2 font-weight-bold text-subtitle-1">{{ title }}</span>
    <v-spacer></v-spacer>

    <v-tooltip location="bottom">
      <template v-slot:activator="{ props: tooltipProps }">
        <v-btn
          icon
          variant="tonal"
          :color="isDistractionFree ? 'grey' : 'secondary'"
          @click="$emit('toggle-distraction-free')"
          v-bind="tooltipProps"
          size="small"
          class="mr-2"
        >
          <component :is="isDistractionFree ? IconMinimize : IconMaximize" size="20" />
        </v-btn>
      </template>
      <span>{{ isDistractionFree ? 'Quitter le mode sans distraction' : 'Mode sans distraction' }}</span>
    </v-tooltip>

    <v-tooltip location="bottom">
      <template v-slot:activator="{ props: tooltipProps }">
        <v-btn
          icon
          variant="tonal"
          color="primary"
          @click="$emit('save')"
          :disabled="isSaving || !chapterId"
          :loading="isSaving"
          v-bind="tooltipProps"
          size="small"
        >
          <img :src="EnregistrerIconURL" alt="Enregistrer" width="20" height="20" />
        </v-btn>
      </template>
      <span>Enregistrer ({{ hasUnsavedChanges ? 'Modifications non enregistrées' : 'À jour' }})</span>
    </v-tooltip>
  </div>
</template>

<script setup>
import { IconMaximize, IconMinimize } from '@tabler/icons-vue';
import EnregistrerIconURL from '@/assets/enregistrer.svg';

defineProps({
  chapterId: { type: [Number, String, null], default: null },
  title: { type: String, default: '' },
  isDistractionFree: { type: Boolean, default: false },
  isSaving: { type: Boolean, default: false },
  hasUnsavedChanges: { type: Boolean, default: false },
});

defineEmits(['toggle-distraction-free', 'save']);
</script>
