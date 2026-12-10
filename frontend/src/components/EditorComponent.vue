<template>
  <div class="editor-component-wrapper">
    <v-container :fluid="isDistractionFree" :class="{ 'pa-0': isDistractionFree }">
      <EditorHeaderBar
        :chapter-id="localChapterId"
        :title="localTitle"
        :is-distraction-free="isDistractionFree"
        :is-saving="isSaving"
        :has-unsaved-changes="hasUnsavedChanges"
        @toggle-distraction-free="toggleDistractionFree"
        @save="triggerManualSave"
      />

      <EditorToolbar :editor="editor" :is-distraction-free="isDistractionFree" />

      <!-- Indicateur de chargement chapitre / sauvegarde -->
      <v-progress-linear
        indeterminate
        color="primary"
        v-if="isLoading || isSaving" 
        class="mb-1"
        height="3"
      ></v-progress-linear>

      <v-row :class="{ 'fill-height': isDistractionFree }" style="position: relative;">
        <v-col cols="12" :md="isDistractionFree ? 12 : 9">
          <div class="editor-wrapper mb-4" :class="{ 'distraction-free-editor': isDistractionFree }">
            <editor-content :editor="editor" />
            <EditorBubbleMenu
              :editor="editor"
              :is-distraction-free="isDistractionFree"
              :disabled="isAIGenerating"
              @reformulate="triggerReformulate"
              @shorten="triggerShorten"
              @expand="triggerExpand"
            />
          </div>

          <!-- Overlay pour le chargement IA -->
          <v-overlay
            :model-value="isAIGenerating"
            class="align-center justify-center"
            persistent
            contained 
            scrim="#E0E0E0" 
          >
            <v-progress-circular
              color="primary"
              indeterminate
              size="64"
            ></v-progress-circular>
            <div class="text-primary mt-2">Traitement IA en cours...</div>
          </v-overlay>

          <chapter-summary 
            :summary="localSummary" 
            class="mb-4"
            @refresh-summary="handleRefreshSummary"
          />

          <ai-toolbar
            v-if="!isDistractionFree"
            ref="aiToolbarRef"
            @model-selected="handleModelSelection"
          ></ai-toolbar>

          <div v-if="suggestions && suggestions.length && !isDistractionFree" class="mt-4">
            <h2>Suggestions IA :</h2>
            <v-list density="compact">
              <v-list-item v-for="(suggestion, index) in suggestions" :key="index">
                <v-list-item-title style="white-space: pre-wrap;">{{ suggestion }}</v-list-item-title>
              </v-list-item>
            </v-list>
          </div>

          <v-alert
            v-if="aiGenerationError"
            type="error"
            density="compact"
            variant="tonal"
            closable
            @update:model-value="aiGenerationError = null"
            class="mt-4"
          >
            {{ aiGenerationError }}
          </v-alert>

          <v-alert
            v-if="loadingError"
            type="warning"
            density="compact"
            variant="tonal"
            closable
            @update:model-value="loadingError = null"
            class="mt-4"
          >
            Erreur chargement: {{ loadingError }}
          </v-alert>

        </v-col>
        <v-col cols="12" md="3" v-if="!isDistractionFree">
          <action-panel
            :loading="isAIGenerating" 
            :current-action="currentAIAction"
            @suggest="triggerSuggest"
            @continue="triggerContinue"
            @dialogue="triggerDialogue"
            @cancel="cancelCurrentAction"
          />
        </v-col>
      </v-row>

       <v-btn
         v-if="isDistractionFree"
         icon
         color="grey-darken-1"
         position="fixed"
         location="top right"
         class="ma-4"
         @click="toggleDistractionFree"
         title="Quitter le mode sans distraction"
         elevation="4"
       >
         <IconMinimize size="22" />
       </v-btn>


      <!-- Snackbar : globale, montée par App.vue (état partagé useSnackbar) -->
    </v-container>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue';
import { EditorContent } from '@tiptap/vue-3';
import { useTiptapEditor } from '@/composables/useTiptapEditor.js';
import { useAIActions } from '@/composables/useAIActions.js';
import { useChapterContent } from '@/composables/useChapterContent.js';
import { useSnackbar } from '@/composables/useSnackbar.js';

import ActionPanel from './ActionPanel.vue';
import AiToolbar from './ai-toolbar.vue';
import ChapterSummary from './ChapterSummary.vue';
import EditorHeaderBar from './EditorHeaderBar.vue';
import EditorToolbar from './EditorToolbar.vue';
import EditorBubbleMenu from './EditorBubbleMenu.vue';

import { IconMinimize } from '@tabler/icons-vue';

// --- Composables ---
const { displaySnackbar } = useSnackbar();

const { editor, initializeEditor, destroyEditor, applySuggestion, insertAIText } = useTiptapEditor();

const { 
  isLoading, isSaving, loadingError, savingError, 
  fetchChapterContent, saveChapterContent 
} = useChapterContent();

// --- Local State ---
const localChapterId = ref(null);
const localTitle = ref('');
const localSummary = ref(null);
const localProjectId = ref(null);
const lastSavedContent = ref('');

const isDistractionFree = ref(false);
const aiToolbarRef = ref(null);

// State for AI Actions
const selectedAiParams = ref({
  provider: null,
  model: null,
  style: 'standard',
  customStyleDescription: null
});

const {
  isAIGenerating,
  generationError: aiGenerationError, // Renommé pour éviter conflit
  currentAction: currentAIAction, // Renommé pour éviter conflit
  suggestions,
  triggerAIAction,
  cancelCurrentAction,
} = useAIActions(editor, selectedAiParams, ref(null), insertAIText); // Passer la fonction ici

// --- Computed Properties ---
const hasUnsavedChanges = computed(() => {
  if (!editor.value || !localChapterId.value) {
    return false;
  }
  const currentContent = editor.value.getHTML();
  return currentContent !== lastSavedContent.value;
});

// --- AI Action Triggers ---
const triggerContinue = () => triggerAIAction('continue');
const triggerSuggest = () => triggerAIAction('suggest');
const triggerDialogue = () => triggerAIAction('dialogue');
const triggerReformulate = () => triggerAIAction('reformulate');
const triggerShorten = () => triggerAIAction('shorten');
const triggerExpand = () => triggerAIAction('expand');


// --- Core Logic Methods ---

async function loadChapter(chapterId) {
  if (!editor.value) return;

  if (chapterId === null) {
    editor.value.commands.setContent('<p style="color: grey; text-align: center;">Sélectionnez un chapitre pour commencer l\'édition.</p>');
    lastSavedContent.value = '';
    localChapterId.value = null;
    localTitle.value = '';
    localSummary.value = null;
    localProjectId.value = null;
    return;
  }

  editor.value.setEditable(false);
  editor.value.commands.setContent(`<p>Chargement du chapitre ${chapterId}...</p>`);

  const chapterData = await fetchChapterContent(chapterId);

  if (chapterData) {
    const contentToLoad = chapterData.content || '<p>Ce chapitre est vide.</p>';
    editor.value.commands.setContent(contentToLoad);
    lastSavedContent.value = contentToLoad;
    localChapterId.value = chapterData.id;
    localTitle.value = chapterData.title;
    localSummary.value = chapterData.summary;
    localProjectId.value = chapterData.project_id;
  } else {
    editor.value.commands.setContent(`<p>Erreur lors du chargement du chapitre ${chapterId}.</p>`);
    lastSavedContent.value = '';
    localChapterId.value = chapterId; // Keep id to show error context
    localTitle.value = 'Erreur';
    localSummary.value = null;
    localProjectId.value = null;
  }
  editor.value.setEditable(true);
  editor.value.commands.focus();
}

async function saveChapter(isManualSave = false) {
  if (!localChapterId.value || !editor.value || isSaving.value) {
    return false;
  }

  const currentContent = editor.value.getHTML();
  
  if (!isManualSave && !hasUnsavedChanges.value) {
      return true;
  }

  const chapterData = {
    title: localTitle.value,
    content: currentContent,
    summary: localSummary.value,
    project_id: localProjectId.value
  };

  const success = await saveChapterContent(localChapterId.value, chapterData);

  if (success) {
    lastSavedContent.value = currentContent;
    if (isManualSave) {
      displaySnackbar('Chapitre enregistré avec succès.', 'success');
    }
    return true;
  } else {
    displaySnackbar(`Erreur lors de la sauvegarde: ${savingError.value}`, 'error');
    return false;
  }
}

// --- Event Handlers ---

function toggleDistractionFree() {
  isDistractionFree.value = !isDistractionFree.value;
}

async function triggerManualSave() {
  await saveChapter(true);
}

const emit = defineEmits(['toggle-distraction-free', 'ai-settings-changed']);

function handleModelSelection(settings) {
  selectedAiParams.value = { ...selectedAiParams.value, ...settings };
  emit('ai-settings-changed', selectedAiParams.value);
  displaySnackbar(`Modèle IA sélectionné: ${settings.provider} - ${settings.model}`, 'info');
}

async function handleRefreshSummary() {
    if (!localChapterId.value) return;
    await loadChapter(localChapterId.value);
    displaySnackbar('Résumé rafraîchi.', 'info');
}

// --- Lifecycle & Exposed Methods ---

onMounted(() => {
  initializeEditor();
});

onBeforeUnmount(() => {
  destroyEditor();
});

defineExpose({
  loadChapter,
  saveChapter,
  applySuggestion
});

</script>

<style lang="scss">
.editor-component-wrapper {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.editor-wrapper {
  border: 1px solid #ccc;
  border-radius: 4px;
  background-color: #fff;
  color: #000;
  height: 60vh; 
  overflow-y: auto;
  padding: 1rem;
  position: relative;

  &.distraction-free-editor {
    height: 100vh;
    border: none;
    border-radius: 0;
    font-size: 1.2rem;
    line-height: 1.8;
    max-width: 800px;
    margin: 0 auto;
  }
}

.tiptap-editor {
  &:focus {
    outline: none;
  }
}

.editor-toolbar .v-btn {
  &.is-active {
    background-color: rgba(var(--v-theme-primary), 0.2);
    color: rgb(var(--v-theme-primary));
  }
}

.bubble-menu-style {
  background-color: #333;
  color: white;
  padding: 0.2rem;
  border-radius: 5px;
  display: flex;
}
</style>