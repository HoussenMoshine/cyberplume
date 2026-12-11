<template>
  <div class="editor-toolbar-pill editor-toolbar mb-3 d-flex align-center flex-wrap" v-if="editor && editor.isEditable && !isDistractionFree">
    <v-tooltip location="bottom" text="Gras">
      <template v-slot:activator="{ props }">
        <v-btn v-bind="props" icon size="small" aria-label="Gras" :aria-pressed="editor.isActive('bold')" @click="editor.chain().focus().toggleBold().run()" :class="{ 'is-active': editor.isActive('bold') }">
          <IconBold size="19" />
        </v-btn>
      </template>
    </v-tooltip>
    <v-tooltip location="bottom" text="Italique">
      <template v-slot:activator="{ props }">
        <v-btn v-bind="props" icon size="small" aria-label="Italique" :aria-pressed="editor.isActive('italic')" @click="editor.chain().focus().toggleItalic().run()" :class="{ 'is-active': editor.isActive('italic') }">
          <IconItalic size="19" />
        </v-btn>
      </template>
    </v-tooltip>
    <v-tooltip location="bottom" text="Souligné">
      <template v-slot:activator="{ props }">
        <v-btn v-bind="props" icon size="small" aria-label="Souligné" :aria-pressed="editor.isActive('underline')" @click="editor.chain().focus().toggleUnderline().run()" :class="{ 'is-active': editor.isActive('underline') }">
          <IconUnderline size="19" />
        </v-btn>
      </template>
    </v-tooltip>
    <v-tooltip location="bottom" text="Barré">
      <template v-slot:activator="{ props }">
        <v-btn v-bind="props" icon size="small" aria-label="Barré" :aria-pressed="editor.isActive('strike')" @click="editor.chain().focus().toggleStrike().run()" :class="{ 'is-active': editor.isActive('strike') }">
          <IconStrikethrough size="19" />
        </v-btn>
      </template>
    </v-tooltip>
    <v-tooltip location="bottom" text="Surligner">
      <template v-slot:activator="{ props }">
        <v-btn v-bind="props" icon size="small" aria-label="Surligner" :aria-pressed="editor.isActive('highlight')" @click="editor.chain().focus().toggleHighlight().run()" :class="{ 'is-active': editor.isActive('highlight') }">
          <IconHighlight size="19" />
        </v-btn>
      </template>
    </v-tooltip>

    <v-divider vertical inset class="mx-1"></v-divider>

    <v-tooltip location="bottom" text="Paragraphe">
      <template v-slot:activator="{ props }">
        <v-btn v-bind="props" icon size="small" aria-label="Paragraphe" :aria-pressed="editor.isActive('paragraph')" @click="editor.chain().focus().setParagraph().run()" :class="{ 'is-active': editor.isActive('paragraph') }">
          <IconTypography size="19" />
        </v-btn>
      </template>
    </v-tooltip>
    <v-tooltip location="bottom" text="Titre 1">
      <template v-slot:activator="{ props }">
        <v-btn v-bind="props" icon size="small" aria-label="Titre 1" :aria-pressed="editor.isActive('heading', { level: 1 })" @click="editor.chain().focus().toggleHeading({ level: 1 }).run()" :class="{ 'is-active': editor.isActive('heading', { level: 1 }) }">
          <IconH1 size="19" />
        </v-btn>
      </template>
    </v-tooltip>
    <v-tooltip location="bottom" text="Titre 2">
      <template v-slot:activator="{ props }">
        <v-btn v-bind="props" icon size="small" aria-label="Titre 2" :aria-pressed="editor.isActive('heading', { level: 2 })" @click="editor.chain().focus().toggleHeading({ level: 2 }).run()" :class="{ 'is-active': editor.isActive('heading', { level: 2 }) }">
          <IconH2 size="19" />
        </v-btn>
      </template>
    </v-tooltip>

    <v-divider vertical inset class="mx-1"></v-divider>

    <v-tooltip location="bottom" text="Trait horizontal">
      <template v-slot:activator="{ props }">
        <v-btn v-bind="props" icon size="small" aria-label="Trait horizontal" @click="editor.chain().focus().setHorizontalRule().run()">
          <IconMinus size="19" />
        </v-btn>
      </template>
    </v-tooltip>
  </div>
</template>

<script setup>
import {
  IconBold, IconItalic, IconStrikethrough, IconUnderline, IconHighlight,
  IconTypography, IconH1, IconH2, IconMinus,
} from '@tabler/icons-vue';

defineProps({
  editor: { type: Object, default: null },
  isDistractionFree: { type: Boolean, default: false },
});
</script>

<style scoped>
.editor-toolbar-pill {
  background-color: rgb(var(--v-theme-surface));
  border: 1px solid rgba(var(--v-theme-on-surface), 0.1);
  border-radius: 999px;
  padding: 5px 10px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  width: fit-content;
  max-width: 100%;
}
@media (max-width: 760px) {
  .editor-toolbar-pill {
    border-radius: 16px;
    width: 100%;
  }
}
</style>
