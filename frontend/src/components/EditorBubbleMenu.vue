<template>
  <bubble-menu
    v-if="editor && !isDistractionFree"
    :editor="editor"
    :tippy-options="{ duration: 100, placement: 'top-start' }"
    plugin-key="textActionsBubbleMenu"
    class="bubble-menu-style"
  >
    <v-btn density="compact" variant="text" @click="$emit('reformulate')" :disabled="disabled" class="ma-1">
      Reformuler
    </v-btn>
    <v-btn density="compact" variant="text" @click="$emit('shorten')" :disabled="disabled" class="ma-1">
      Raccourcir
    </v-btn>
    <v-btn density="compact" variant="text" @click="$emit('expand')" :disabled="disabled" class="ma-1">
      Développer
    </v-btn>
  </bubble-menu>
</template>

<script setup>
import { BubbleMenu } from '@tiptap/vue-3';

defineProps({
  editor: { type: Object, default: null },
  isDistractionFree: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
});

defineEmits(['reformulate', 'shorten', 'expand']);
</script>

<style scoped>
/* Pilule encre : fond toujours contrasté, texte toujours clair par-dessus
   (avant : boutons en couleur « on-surface » sombre sur fond noir = illisibles). */
.bubble-menu-style {
  background-color: rgb(var(--v-theme-on-surface));
  border-radius: 999px;
  padding: 3px 6px;
  display: flex;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
}
.bubble-menu-style .v-btn {
  color: rgb(var(--v-theme-surface));
  font-weight: 600;
}
.bubble-menu-style .v-btn:hover {
  background-color: rgba(var(--v-theme-surface), 0.16);
}
.bubble-menu-style .v-btn--disabled {
  color: rgba(var(--v-theme-surface), 0.55);
}
</style>
