<template>
  <div class="editor-header mb-3 d-flex align-center" v-if="!isDistractionFree">
    <v-chip
      v-if="chapterId && hasUnsavedChanges"
      color="warning"
      variant="tonal"
      size="small"
      class="status-chip"
    >
      <span class="status-dot status-dot--warning"></span>
      Modifications non enregistrées
    </v-chip>
    <v-chip
      v-else-if="chapterId"
      color="success"
      variant="tonal"
      size="small"
      class="status-chip"
    >
      <span class="status-dot status-dot--success"></span>
      Enregistré
    </v-chip>
    <v-chip v-else color="default" variant="tonal" size="small" class="status-chip">
      Aucun chapitre sélectionné
    </v-chip>

    <span v-if="title" class="chapter-title ml-3 text-subtitle-1 font-weight-bold" :title="title">{{ title }}</span>
    <v-spacer></v-spacer>

    <v-tooltip location="bottom">
      <template v-slot:activator="{ props: tooltipProps }">
        <v-btn
          icon
          variant="tonal"
          color="secondary"
          @click="$emit('toggle-distraction-free')"
          v-bind="tooltipProps"
          size="small"
          class="mr-2"
          aria-label="Mode sans distraction"
        >
          <component :is="IconMaximize" size="20" />
        </v-btn>
      </template>
      <span>Mode sans distraction</span>
    </v-tooltip>

    <v-tooltip location="bottom">
      <template v-slot:activator="{ props: tooltipProps }">
        <v-btn
          :variant="hasUnsavedChanges ? 'flat' : 'tonal'"
          color="primary"
          @click="$emit('save')"
          :disabled="isSaving || !chapterId"
          :loading="isSaving"
          v-bind="tooltipProps"
          size="small"
          class="save-btn"
        >
          <IconDeviceFloppy size="18" class="mr-1" />
          Enregistrer
        </v-btn>
      </template>
      <span>Enregistrer le chapitre (Ctrl+S)</span>
    </v-tooltip>
  </div>
</template>

<script setup>
import { IconMaximize, IconDeviceFloppy } from '@tabler/icons-vue';

defineProps({
  chapterId: { type: [Number, String, null], default: null },
  title: { type: String, default: '' },
  isDistractionFree: { type: Boolean, default: false },
  isSaving: { type: Boolean, default: false },
  hasUnsavedChanges: { type: Boolean, default: false },
});

defineEmits(['toggle-distraction-free', 'save']);
</script>

<style scoped>
.chapter-title {
  font-family: 'Merriweather', Georgia, serif;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.status-chip {
  flex-shrink: 0;
}
.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 7px;
  flex-shrink: 0;
}
.status-dot--success {
  background-color: rgb(var(--v-theme-success));
}
.status-dot--warning {
  background-color: rgb(var(--v-theme-warning));
}
.save-btn {
  flex-shrink: 0;
}
</style>
