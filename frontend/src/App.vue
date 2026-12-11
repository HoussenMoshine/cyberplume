<template>

  <v-app :class="{ 'distraction-free': isDistractionFree }" :style="appStyle">

    <!-- Vérification de la session en cours -->
    <v-container v-if="!authReady" class="fill-height" fluid>
      <v-row class="fill-height" align="center" justify="center">
        <div class="text-center">
          <v-avatar color="primary" size="64" class="mb-4">
            <IconFeather size="32" color="white" />
          </v-avatar>
          <div class="text-h6 brand-title mb-1">CyberPlume</div>
          <p class="text-body-2 text-medium-emphasis mb-4">Ouverture de votre atelier…</p>
          <v-progress-circular indeterminate color="primary" />
        </div>
      </v-row>
    </v-container>

    <!-- Page de connexion : aucune clé n'est embarquée dans le bundle -->
    <login-view v-else-if="!isAuthenticated" @authenticated="handleAuthenticated" />

    <template v-else>
    <!-- Masquer la barre d'app en mode sans distraction -->
    <!-- Ajout de elevation="0" pour un style plat -->
    <v-app-bar app color="surface" density="comfortable" v-if="!isDistractionFree" elevation="0" class="app-bar">
      <div class="d-flex align-center ml-3 mr-2 brand">
        <v-avatar color="primary" size="36" class="mr-2 brand-avatar" rounded="lg">
          <IconFeather size="20" color="white" />
        </v-avatar>
        <span class="brand-title text-h6">CyberPlume</span>
      </div>
      <v-tabs v-model="activeTab" align-tabs="start" color="primary" class="ml-2">
        <v-tab value="editor">
          <IconFileText size="19" class="mr-2" />
          Éditeur
        </v-tab>
        <v-tab value="characters">
          <IconUsers size="19" class="mr-2" />
          Personnages
        </v-tab>
        <v-tab value="sceneIdeas">
          <IconBulb size="19" class="mr-2" />
          Idées de scènes
        </v-tab>
        <v-tab value="config">
          <IconSettings size="19" class="mr-2" />
          Configuration
        </v-tab>
      </v-tabs>
      <v-spacer />
      <v-chip
        v-if="isGuest"
        color="secondary"
        variant="tonal"
        size="small"
        prepend-icon="mdi-account-outline"
        class="mr-2"
        title="Session invité : accès local sans clé API de l'application"
      >
        Invité
      </v-chip>
      <v-tooltip location="bottom" :text="isDark ? 'Passer en thème clair' : 'Passer en thème sombre'">
        <template v-slot:activator="{ props }">
          <v-btn icon variant="text" v-bind="props" class="mr-1" :aria-label="isDark ? 'Passer en thème clair' : 'Passer en thème sombre'" @click="toggleTheme">
            <component :is="isDark ? IconSun : IconMoon" size="20" />
          </v-btn>
        </template>
      </v-tooltip>
      <v-tooltip location="bottom" text="Se déconnecter">
        <template v-slot:activator="{ props }">
          <v-btn icon variant="text" v-bind="props" class="mr-3" aria-label="Se déconnecter" @click="handleLogout">
            <IconLogout size="20" />
          </v-btn>
        </template>
      </v-tooltip>
    </v-app-bar>


    <!-- Masquer le gestionnaire de projet en mode sans distraction ou si l'onglet config ou sceneIdeas est actif -->
    <project-manager
      v-if="!isDistractionFree && activeTab !== 'config' && activeTab !== 'sceneIdeas'"
      :selected-chapter-id="currentChapterId"
      @chapter-selected="handleChapterAirlock"
      @insert-generated-content="handleInsertGeneratedContent"
      @apply-suggestion-to-editor="handleApplySuggestionToEditor"
      :current-ai-provider="globalAIProvider"
      :current-ai-model="globalAIModel"
      :current-ai-style="globalAIStyle"
      :current-custom-ai-description="globalCustomAIDescription"
    />


    <v-main>
      <v-window v-model="activeTab">
        <v-window-item value="editor" class="editor-window-item">
          <editor-component
            ref="editorComponentRef"
            :is-distraction-free="isDistractionFree"
            @toggle-distraction-free="toggleDistractionFreeMode"
            @ai-settings-changed="updateGlobalAISettings"
          />
        </v-window-item>
        <v-window-item value="characters">
          <!-- Le CharacterManager ne s'affiche que si l'onglet characters est actif et pas en mode sans distraction -->
          <character-manager v-if="!isDistractionFree && activeTab === 'characters'" />
        </v-window-item>
        <v-window-item value="sceneIdeas">
          <!-- Le SceneIdeasManager ne s'affiche que si l'onglet sceneIdeas est actif et pas en mode sans distraction -->
          <scene-ideas-manager v-if="!isDistractionFree && activeTab === 'sceneIdeas'" />
        </v-window-item>
        <v-window-item value="config">
           <!-- Le ApiKeysManager ne s'affiche que si l'onglet config est actif et pas en mode sans distraction -->
          <api-keys-manager v-if="!isDistractionFree && activeTab === 'config'" />
        </v-window-item>
        
      </v-window>
    </v-main>

    <!-- Snackbar Global -->
    <v-snackbar
      v-model="isSnackbarVisible"
      :timeout="snackbarTimeout"
      :color="snackbarColor"
      location="bottom right"
      multi-line
    >
      {{ snackbarMessage }}
      <template v-slot:actions>
        <v-btn
          variant="text"
          @click="isSnackbarVisible = false"
        >
          Fermer
        </v-btn>
      </template>
    </v-snackbar>

    </template>
  </v-app>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue';
import { useTypography } from '@/composables/useTypography.js';
import EditorComponent from './components/EditorComponent.vue';
import ProjectManager from './components/ProjectManager.vue';
import CharacterManager from './components/CharacterManager.vue';
import SceneIdeasManager from './components/SceneIdeasManager.vue'; // Ajout de l'import
import ApiKeysManager from './components/ApiKeysManager.vue';
import LoginView from './components/LoginView.vue';

// Import des composants Vuetify utilisés
import {
  VApp, VAppBar, VTabs, VTab, VMain, VWindow, VWindowItem, VSnackbar, VBtn
} from 'vuetify/components';

// Import des icônes Tabler
import { IconFileText, IconUsers, IconSettings, IconBulb, IconLogout, IconFeather, IconSun, IconMoon } from '@tabler/icons-vue';
import { config } from '@/config.js';
import { useAuth } from '@/composables/useAuth.js';
import { useTheme } from 'vuetify';

// Thème clair/sombre (persisté en localStorage, restauré dans plugins/vuetify.js)
const vuetifyTheme = useTheme();
const isDark = computed(() => vuetifyTheme.global.name.value === 'cyberPlumeDark');
const toggleTheme = () => {
  vuetifyTheme.global.name.value = isDark.value ? 'cyberPlumeTheme' : 'cyberPlumeDark';
  try { localStorage.setItem('cyberplume_theme', isDark.value ? 'dark' : 'light'); } catch { /* stockage indisponible */ }
};

// Session : cookie HttpOnly posé par le backend, aucune clé dans le bundle.
const { isAuthenticated, isGuest, authReady, checkSession, logout } = useAuth();

const handleAuthenticated = () => {
  activeTab.value = 'editor';
};

const handleLogout = async () => {
  await logout();
};

// Gestion de la typographie
const { fontSize } = useTypography();
const appStyle = computed(() => ({
  fontSize: `${fontSize.value}px`,
}));

// Import et utilisation du composable Snackbar
import { useSnackbar } from '@/composables/useSnackbar.js';
const { 
  showSnackbar: isSnackbarVisible, 
  snackbarMessage, 
  snackbarColor, 
  snackbarTimeout 
} = useSnackbar();


// State pour la sélection IA globale
const globalAIProvider = ref(config.defaultProvider);
const globalAIModel = ref(null);
const globalAIStyle = ref('normal');
const globalCustomAIDescription = ref(null);

// State pour l'onglet actif
const activeTab = ref('editor');

// State pour l'ID du chapitre sélectionné
const currentChapterId = ref(null);

// Référence vers l'instance de EditorComponent
const editorComponentRef = ref(null);

// State pour le mode sans distraction
const isDistractionFree = ref(false);

const toggleDistractionFreeMode = () => {
  isDistractionFree.value = !isDistractionFree.value;
};

const handleKeyboardShortcuts = (event) => {
  if (event.key === 'Escape' && isDistractionFree.value) {
    toggleDistractionFreeMode();
    return;
  }
  const isCtrlOrCmd = event.ctrlKey || event.metaKey;
  if (isCtrlOrCmd && event.key === 's') {
    event.preventDefault();
    if (editorComponentRef.value && typeof editorComponentRef.value.saveChapter === 'function') {
      editorComponentRef.value.saveChapter(true); // true for manual save
    } else {
      console.warn("EditorComponent reference or saveChapter method not found!");
    }
  }
};

onMounted(() => {
  window.addEventListener('keydown', handleKeyboardShortcuts);
  checkSession();
});

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeyboardShortcuts);
});

/**
 * Gère la sélection d'un chapitre en orchestrant la sauvegarde et le chargement.
 * C'est le "Data Airlock" pour prévenir les race conditions.
 */
async function handleChapterAirlock(payload) {
  if (!editorComponentRef.value) {
    console.error("La référence du composant éditeur n'est pas disponible.");
    return;
  }

  // 1. Sauvegarder le chapitre actuel (la méthode interne vérifie s'il y a des changements)
  const saveSuccess = await editorComponentRef.value.saveChapter(false); // false for auto-save

  if (!saveSuccess) {
    // Pour l'instant, on avertit et on continue. On pourrait demander confirmation à l'utilisateur.
    console.warn("La sauvegarde du chapitre précédent a échoué. Le chargement continue, mais des changements pourraient être perdus.");
  }

  // 2. Mettre à jour l'ID du chapitre sélectionné globalement
  const newChapterId = payload && payload.chapterId !== undefined ? payload.chapterId : null;
  currentChapterId.value = newChapterId;

  // 3. Charger le nouveau chapitre dans l'éditeur
  await editorComponentRef.value.loadChapter(newChapterId);
  
  // 4. S'assurer que l'onglet éditeur est actif si un chapitre est sélectionné
  if (newChapterId !== null) {
    activeTab.value = 'editor';
  }
}


const handleInsertGeneratedContent = (content) => {
  if (editorComponentRef.value && typeof editorComponentRef.value.insertGeneratedContent === 'function') {
    editorComponentRef.value.insertGeneratedContent(content);
  } else {
    console.warn("EditorComponent reference or insertGeneratedContent method not found!");
  }
};

const handleApplySuggestionToEditor = (suggestion) => {
  if (editorComponentRef.value && typeof editorComponentRef.value.applySuggestion === 'function') {
    editorComponentRef.value.applySuggestion(suggestion);
  } else {
    console.warn("EditorComponent reference or applySuggestion method not found!");
  }
};

const updateGlobalAISettings = (settings) => {
  globalAIProvider.value = settings.provider;
  globalAIModel.value = settings.model;
  globalAIStyle.value = settings.style;
  globalCustomAIDescription.value = settings.customDescription;
};

</script>

<style>
.distraction-free .v-main {
  padding: 0 !important;
}

/* Barre d'application : surface claire séparée du papier par un filet */
.app-bar {
  border-bottom: 1px solid rgba(var(--v-theme-on-surface), 0.1);
}
.brand-title {
  font-family: 'Merriweather', Georgia, serif;
  font-weight: 700;
  letter-spacing: 0.01em;
}

/* Assure que l'éditeur TipTap hérite de la taille de police globale */
.ProseMirror {
  font-size: inherit !important;
}
</style>