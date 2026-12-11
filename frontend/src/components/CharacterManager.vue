<template>
  <v-container class="characters-page">
    <div class="d-flex flex-wrap align-center mb-1">
      <div class="mr-4">
        <h1 class="text-h5 font-weight-bold mb-1">Personnages</h1>
        <p class="text-body-2 text-medium-emphasis mb-0">
          Votre distribution : fiches relues par l'assistant lors des générations.
        </p>
      </div>
      <v-spacer></v-spacer>
      <v-btn color="primary" variant="flat" class="mr-2 mb-2 mb-sm-0" @click="openGenerateDialog">
        <IconSparkles size="20" class="mr-1"/>
        Générer par IA
      </v-btn>
      <v-btn variant="outlined" color="primary" class="mb-2 mb-sm-0" @click="openEditDialog(null)">
         <IconPlus size="20" class="mr-1"/>
         Ajouter un personnage
      </v-btn>
    </div>

    <v-progress-linear v-if="loadingCharacters" indeterminate color="primary" class="mb-3"></v-progress-linear>
    <v-alert v-if="errorCharacters" type="error" density="comfortable" variant="tonal" class="mb-3">
      {{ errorCharacters }}
    </v-alert>

    <div v-if="!loadingCharacters && characters.length === 0" class="empty-state text-center px-4 py-10">
      <v-avatar color="surface-variant" size="72" class="mb-4">
        <IconUsers size="34" class="empty-state-icon" />
      </v-avatar>
      <p class="text-h6 font-weight-bold mb-1">Aucun personnage pour le moment</p>
      <p class="text-body-2 text-medium-emphasis mb-4">
        Ajoutez vos premiers personnages à la main, ou laissez l'IA en proposer.
      </p>
      <v-btn color="primary" variant="flat" @click="openEditDialog(null)">
        <IconPlus size="19" class="mr-1" />
        Ajouter un personnage
      </v-btn>
    </div>

    <v-row v-if="!loadingCharacters && characters.length > 0" dense>
       <v-col v-for="character in characters" :key="character.id" cols="12" md="6" xl="4">
         <v-card variant="outlined" class="character-card pa-4 h-100">
           <div class="d-flex align-start">
             <v-avatar color="primary" variant="tonal" size="48" class="mr-3 character-avatar">
               <span class="text-h6 font-weight-bold">{{ character.name?.charAt(0)?.toUpperCase() }}</span>
             </v-avatar>
             <div class="character-body">
               <p class="text-subtitle-1 font-weight-bold character-name">{{ character.name }}</p>
               <p class="text-body-2 text-medium-emphasis character-desc">
                 {{ character.description || 'Pas de description pour le moment.' }}
               </p>
             </div>
             <div class="d-flex flex-shrink-0">
               <v-btn
                 variant="text"
                 density="comfortable"
                 title="Modifier"
                 aria-label="Modifier le personnage"
                 @click="openEditDialog(character)"
                 icon
               ><IconPencil size="20"/></v-btn>
               <v-btn
                 variant="text"
                 density="comfortable"
                 title="Supprimer"
                 aria-label="Supprimer le personnage"
                 @click="openDeleteConfirmDialog(character)"
                 color="error"
                 icon
               ><IconTrash size="20"/></v-btn>
             </div>
           </div>
         </v-card>
       </v-col>
    </v-row>

    <!-- Dialogues découpés (phase 6) : chacun possède son état ; le parent
         ne fait qu'ouvrir et recharger la liste via @saved / @deleted. -->
    <GenerateCharacterDialog v-model="showGenerateDialog" @saved="fetchCharacters" />
    <CharacterFormDialog v-model="showEditDialog" :character="editingCharacter" @saved="fetchCharacters" />
    <DeleteCharacterDialog v-model="showDeleteConfirmDialog" :character="deletingCharacter" @deleted="fetchCharacters" />

    <!-- Snackbar : globale, montée par App.vue (état partagé useSnackbar) -->
  </v-container>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { charactersApi } from '@/api/characters.js';
import { handleApiError } from '@/utils/errorHandler.js';
import { useSnackbar } from '@/composables/useSnackbar.js';
import {
  VContainer, VSpacer, VBtn, VRow, VCol,
  VAlert, VProgressLinear, VAvatar, VCard
} from 'vuetify/components';
import { IconSparkles, IconPlus, IconPencil, IconTrash, IconUsers } from '@tabler/icons-vue';
import GenerateCharacterDialog from './dialogs/GenerateCharacterDialog.vue';
import CharacterFormDialog from './dialogs/CharacterFormDialog.vue';
import DeleteCharacterDialog from './dialogs/DeleteCharacterDialog.vue';

const { displaySnackbar: showSnackbar } = useSnackbar();

// --- State liste ---
const characters = ref([]);
const loadingCharacters = ref(false);
const errorCharacters = ref(null);

// --- State dialogues (les contenus vivent dans les sous-composants) ---
const showGenerateDialog = ref(false);
const showEditDialog = ref(false);
const editingCharacter = ref(null); // null pour ajout, objet pour édition
const showDeleteConfirmDialog = ref(false);
const deletingCharacter = ref(null);

// --- Methods ---
const fetchCharacters = async () => {
  loadingCharacters.value = true;
  errorCharacters.value = null;
  try {
    characters.value = await charactersApi.list();
  } catch (error) {
    errorCharacters.value = handleApiError(error, 'chargement des personnages');
    showSnackbar(errorCharacters.value, 'error');
    console.error("Fetch characters error:", error);
  } finally {
    loadingCharacters.value = false;
  }
};

const openGenerateDialog = () => {
  showGenerateDialog.value = true; // réinitialisation dans le dialogue à l'ouverture
};

const openEditDialog = (character) => {
  editingCharacter.value = character;
  showEditDialog.value = true;
};

const openDeleteConfirmDialog = (character) => {
  deletingCharacter.value = character;
  showDeleteConfirmDialog.value = true;
};

// --- Lifecycle ---
onMounted(() => {
  fetchCharacters();
});
</script>

<style scoped>
.characters-page {
  max-width: 1200px;
}
.character-card {
  border-radius: 14px;
  border-color: rgba(var(--v-theme-on-surface), 0.12);
  background-color: rgb(var(--v-theme-surface));
}
.character-body {
  flex: 1;
  min-width: 0;
}
.character-name {
  line-height: 1.3;
  overflow-wrap: break-word;
}
.character-desc {
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.character-avatar {
  font-family: 'Merriweather', Georgia, serif;
  flex-shrink: 0;
}
.empty-state {
  background-color: rgba(var(--v-theme-on-surface), 0.035);
  border: 1px dashed rgba(var(--v-theme-on-surface), 0.22);
  border-radius: 16px;
}
.empty-state-icon {
  color: rgba(var(--v-theme-on-surface), 0.55);
}
</style>
