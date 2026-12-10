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
