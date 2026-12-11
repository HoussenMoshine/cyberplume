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
        <v-col cols="12" :md="isDistractionFree ? 12 : 9" class="editor-main-col">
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
          >
            <div class="ai-overlay-card text-center pa-6">
              <v-progress-circular
                color="primary"
                indeterminate
                size="56"
              ></v-progress-circular>
              <div class="text-subtitle-1 font-weight-bold mt-3">L'assistant écrit…</div>
              <p class="text-body-2 text-medium-emphasis mb-0">Cela peut prendre quelques secondes selon le modèle.</p>
            </div>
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

          <div v-if="suggestions && suggestions.length && !isDistractionFree" class="mt-5 suggestions-section">
            <h2 class="text-h6 font-weight-bold mb-3">Suggestions de l'assistant</h2>
            <p class="text-body-2 text-medium-emphasis mb-3">Des pistes à relire et à adapter — rien n'est modifié dans votre texte.</p>
            <v-card
              v-for="(suggestion, index) in suggestions"
              :key="index"
              variant="outlined"
              class="suggestion-card pa-4 pa-sm-5 mb-3"
            >
              <p class="suggestion-text">{{ suggestion }}</p>
            </v-card>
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
         position="fixed"
         location="top right"
         class="ma-4 df-exit-btn"
         @click="toggleDistractionFree"
         aria-label="Quitter le mode sans distraction"
         title="Quitter le mode sans distraction (Échap)"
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
    editor.value.commands.setContent('<p class="editor-empty-state">Sélectionnez un chapitre pour commencer l\'édition.</p>');
    lastSavedContent.value = '';
    localChapterId.value = null;
    localTitle.value = '';
    localSummary.value = null;
    localProjectId.value = null;
    return;
  }

  editor.value.setEditable(false);
  editor.value.commands.setContent(`<p class="editor-loading-state">Chargement du chapitre ${chapterId}…</p>`);

  const chapterData = await fetchChapterContent(chapterId);

  if (chapterData) {
    const contentToLoad = chapterData.content || '<p>Ce chapitre est vide.</p>';
    editor.value.commands.setContent(contentToLoad);
    // Référence « enregistré » = HTML tel que TipTap le sérialise après
    // chargement (il peut normaliser le HTML stocké) : évite le faux
    // « Modifications non enregistrées » immédiat à l'ouverture.
    lastSavedContent.value = editor.value.getHTML();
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

.editor-main-col {
  min-width: 0;
}

/* « Feuille de papier » : surface du thème, bord doux, marge de lecture,
   mesure de ligne limitée (≈68 caractères) centrée dans la feuille. */
.editor-wrapper {
  border: 1px solid rgba(var(--v-theme-on-surface), 0.1);
  border-radius: 16px;
  background-color: rgb(var(--v-theme-surface));
  color: rgb(var(--v-theme-on-surface));
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
  height: 62vh;
  overflow-y: auto;
  padding: clamp(1.25rem, 3.5vw, 2.75rem);
  position: relative;

  .ProseMirror {
    max-width: 68ch;
    margin: 0 auto;
    min-height: 100%;
  }

  &.distraction-free-editor {
    height: 100vh;
    border: none;
    border-radius: 0;
    box-shadow: none;
    background-color: rgb(var(--v-theme-background));
    font-size: 1.2rem;
    line-height: 1.85;
    max-width: 800px;
    margin: 0 auto;
    padding: clamp(1.5rem, 6vh, 4rem) 1.25rem;
  }
}

.tiptap-editor {
  &:focus {
    outline: none;
  }
}

.editor-toolbar .v-btn {
  &.is-active {
    background-color: rgba(var(--v-theme-primary), 0.16);
    color: rgb(var(--v-theme-primary-darken-1, var(--v-theme-primary)));
  }
}

/* Carte d'attente IA dans l'overlay */
.ai-overlay-card {
  background-color: rgb(var(--v-theme-surface)) !important;
  border: 1px solid rgba(var(--v-theme-on-surface), 0.12);
  border-radius: 16px;
  box-shadow: 0 12px 36px rgba(0, 0, 0, 0.22);
  color: rgb(var(--v-theme-on-surface));
  max-width: 340px;
}

/* Suggestions IA : cartes de lecture, accent à gauche */
.suggestion-card {
  border-radius: 14px;
  border-left: 4px solid rgba(var(--v-theme-accent), 0.7);
  background-color: rgb(var(--v-theme-surface));
}
.suggestion-text {
  white-space: pre-wrap;
  line-height: 1.7;
  font-size: 0.98rem;
}

/* Bouton de sortie du mode sans distraction : toujours visible sur le papier */
.df-exit-btn {
  background-color: rgb(var(--v-theme-surface));
  border: 1px solid rgba(var(--v-theme-on-surface), 0.14);
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.16);
  z-index: 20;
}
</style>