<template>
  <v-container>
    <v-toolbar flat density="compact">
      <v-toolbar-title class="text-h6 font-weight-medium">Gestion des Personnages</v-toolbar-title>
      <v-spacer></v-spacer>
      <!-- Bouton pour ouvrir la dialogue de génération IA -->
      <v-btn color="primary" @click="openGenerateDialog">
        <IconSparkles size="20" class="mr-1"/>
        Générer par IA
      </v-btn>
      <!-- Bouton pour ajouter manuellement -->
      <v-btn class="ml-2" variant="outlined" color="primary" @click="openEditDialog(null)">
         <IconPlus size="20" class="mr-1"/>
         Ajouter Manuellement
      </v-btn>
    </v-toolbar>

    <v-divider class="my-2"></v-divider>

    <!-- Afficher la liste des personnages existants -->
    <v-progress-linear v-if="loadingCharacters" indeterminate color="primary"></v-progress-linear>
    <v-alert v-if="errorCharacters" type="error" dense text class="mb-2">
      {{ errorCharacters }}
    </v-alert>

    <v-row v-if="!loadingCharacters && characters.length === 0">
       <v-col>
         <p class="text-center text-grey">Aucun personnage trouvé.</p>
       </v-col>
    </v-row>

    <v-list lines="two" v-if="!loadingCharacters && characters.length > 0">
       <v-list-item
         v-for="character in characters"
         :key="character.id"
         :title="character.name"
         :subtitle="character.description || 'Pas de description'"
       >
         <template v-slot:append>
           <!-- Boutons Editer/Supprimer -->
           <v-btn
              variant="text"
              density="compact"
              title="Modifier"
              @click="openEditDialog(character)"
              icon
           ><IconPencil size="20"/></v-btn>
           <v-btn
              variant="text"
              density="compact"
              title="Supprimer"
              @click="openDeleteConfirmDialog(character)"
              class="ml-1"
              color="error"
              icon
           ><IconTrash size="20"/></v-btn>
         </template>
       </v-list-item>
    </v-list>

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
  VContainer, VToolbar, VToolbarTitle, VSpacer, VBtn, VDivider, VRow, VCol,
  VAlert, VProgressLinear, VList, VListItem
} from 'vuetify/components';
import { IconSparkles, IconPlus, IconPencil, IconTrash } from '@tabler/icons-vue';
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
.v-list-item {
  border-bottom: 1px solid #E0E0E0;
}
</style>
