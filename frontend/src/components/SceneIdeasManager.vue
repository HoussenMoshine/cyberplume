<template>
  <v-container class="scene-ideas-manager">
    <v-row>
      <v-col cols="12">
        <h1 class="text-h4 font-weight-bold mb-3">Idées de scènes</h1>
        <p class="text-body-1 text-medium-emphasis scene-intro mb-6">
          Une panne d'inspiration ? Décrivez votre projet ou la scène cherchée,
          et laissez l'assistant proposer des pistes à explorer dans l'éditeur.
        </p>
      </v-col>
    </v-row>

    <v-row>
      <v-col cols="12" md="8" lg="6">
        <v-card class="scene-card pa-5 pa-sm-6" elevation="1">
          <div class="d-flex align-center mb-3">
            <v-avatar color="accent" variant="tonal" size="52" class="mr-3">
              <IconBulb size="26" />
            </v-avatar>
            <h2 class="text-h6 font-weight-bold">Écrire une scène complète</h2>
          </div>
          <p class="text-body-2 text-medium-emphasis mb-5">
            Genre, thème, ambiance, personnages impliqués… Quelques repères
            suffisent : l'assistant écrit une scène rédigée en plusieurs
            paragraphes — narration et dialogues — prête à copier dans votre
            chapitre. Une génération longue peut être arrêtée à tout moment.
          </p>
          <v-btn color="primary" variant="flat" size="large" @click="openGenerateSceneIdeasDialog" block>
            <IconSparkles size="20" class="mr-2" />
            Écrire une scène
          </v-btn>
        </v-card>
      </v-col>
      <!-- D'autres outils d'assistance pour les scènes pourraient être ajoutés ici à l'avenir -->
    </v-row>

    <!-- Boîte de dialogue pour générer des idées de scènes -->
    <generate-scene-ideas-dialog 
      v-model="isGenerateDialogVisible" 
      @ideas-generated="handleIdeasGenerated" 
    />
  </v-container>
</template>

<script setup>
import { logger } from '@/utils/logger.js';
import { ref } from 'vue';
import { VContainer, VRow, VCol, VCard, VBtn, VAvatar } from 'vuetify/components';
import { IconBulb, IconSparkles } from '@tabler/icons-vue';
import GenerateSceneIdeasDialog from './dialogs/GenerateSceneIdeasDialog.vue'; // Importer la dialogue

// State pour la visibilité du dialogue
const isGenerateDialogVisible = ref(false);

const openGenerateSceneIdeasDialog = () => {
  isGenerateDialogVisible.value = true;
};

const handleIdeasGenerated = (ideas) => {
  logger.log('Idées de scènes reçues dans SceneIdeasManager:', ideas);
  // Pour l'instant, les idées sont affichées dans la dialogue elle-même.
  // On pourrait ajouter une logique ici si nécessaire (ex: les stocker, les afficher différemment).
  // displaySnackbar(`${ideas.length} idée(s) générée(s) !`, 'success');
};

// Import du snackbar si nécessaire pour des notifications directes depuis ce composant
// import { useSnackbar } from '@/composables/useSnackbar';
// const { displaySnackbar } = useSnackbar();

</script>

<style scoped>
.scene-ideas-manager {
  padding: 24px;
  height: 100%;
  overflow-y: auto;
  max-width: 1120px;
}
.scene-intro {
  max-width: 65ch;
  line-height: 1.65;
}
.scene-card {
  border: 1px solid rgba(var(--v-theme-on-surface), 0.1);
  border-radius: 16px;
  background-color: rgb(var(--v-theme-surface));
  transition: box-shadow 0.25s ease-in-out;
}
.scene-card:hover {
  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.12) !important;
}
</style>