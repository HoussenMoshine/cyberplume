<template>
  <v-toolbar density="compact" flat class="mb-2 editor-toolbar" v-if="editor && editor.isEditable && !isDistractionFree">
    <v-btn icon size="small" @click="editor.chain().focus().toggleBold().run()" :class="{ 'is-active': editor.isActive('bold') }">
      <IconBold size="20" />
    </v-btn>
    <v-btn icon size="small" @click="editor.chain().focus().toggleItalic().run()" :class="{ 'is-active': editor.isActive('italic') }">
      <IconItalic size="20" />
    </v-btn>
    <v-btn icon size="small" @click="editor.chain().focus().toggleStrike().run()" :class="{ 'is-active': editor.isActive('strike') }">
      <IconStrikethrough size="20" />
    </v-btn>
    <v-divider vertical inset class="mx-1"></v-divider>
    <v-btn icon size="small" @click="editor.chain().focus().setParagraph().run()" :class="{ 'is-active': editor.isActive('paragraph') }">
      <IconTypography size="20" />
    </v-btn>
    <v-btn icon size="small" @click="editor.chain().focus().toggleHeading({ level: 1 }).run()" :class="{ 'is-active': editor.isActive('heading', { level: 1 }) }">
      <IconH1 size="20" />
    </v-btn>
    <v-btn icon size="small" @click="editor.chain().focus().toggleHeading({ level: 2 }).run()" :class="{ 'is-active': editor.isActive('heading', { level: 2 }) }">
      <IconH2 size="20" />
    </v-btn>

    <v-divider vertical inset class="mx-1"></v-divider>
    <v-btn icon size="small" @click="editor.chain().focus().setHorizontalRule().run()">
      <IconMinus size="20" />
    </v-btn>

  </v-toolbar>
</template>

<script setup>
import {
  IconBold, IconItalic, IconStrikethrough, IconTypography, IconH1, IconH2, IconMinus,
} from '@tabler/icons-vue';

defineProps({
  editor: { type: Object, default: null },
  isDistractionFree: { type: Boolean, default: false },
});
</script>
