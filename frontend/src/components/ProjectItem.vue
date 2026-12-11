<template>
  <v-card
    class="mb-3 project-card"
    variant="outlined"
    elevation="1"
  >
    <v-list-item
      class="list-item-hover-actions project-header pa-2"
      density="default"
      min-height="52px"
      @click.prevent="$emit('chapters-requested', project.id)" 
    >
      <template v-slot:prepend>
        <v-checkbox-btn
          :model-value="selectedProjectIds.includes(project.id)"
          @update:model-value="$emit('toggle-selection', project.id)"
          density="default"
          @click.stop
          class="mr-2 flex-grow-0"
        ></v-checkbox-btn>
        <span class="folder-badge mr-2"><IconFolder size="21" /></span>
      </template>

      <v-list-item-title class="text-subtitle-1 font-weight-bold">{{ project.title }}</v-list-item-title>
      <v-list-item-subtitle v-if="project.description" class="project-description">{{ project.description }}</v-list-item-subtitle>

      <template v-slot:append>
        <v-menu location="bottom end">
          <template v-slot:activator="{ props }">
            <v-btn
              icon
              density="default"
              variant="text"
              v-bind="props"
              @click.stop
              title="Actions Projet"
              class="action-menu-btn"
              size="default"
            >
              <IconDotsVertical size="22" />
            </v-btn>
          </template>
          <v-list density="compact">
            <v-list-item @click="$emit('open-edit', project)" title="Renommer le projet">
              <template v-slot:prepend>
                <IconPencil size="20" class="mr-3" />
              </template>
              <v-list-item-title>Renommer</v-list-item-title>
            </v-list-item>
            <v-list-item @click="$emit('open-analysis', project.id)" title="Analyser la cohérence du projet">
               <template v-slot:prepend>
                 <IconScan size="20" class="mr-3"/>
               </template>
              <v-list-item-title>Analyser la cohérence</v-list-item-title>
            </v-list-item>

            <v-divider class="my-1"></v-divider>
            <v-list-subheader>Exporter le projet</v-list-subheader>
            <v-list-item
              @click="$emit('handle-export', { projectId: project.id, format: 'docx' })"
              :disabled="!!exportingProjectId"
              title="Exporter Projet en DOCX"
            >
              <template v-slot:prepend>
                 <IconFileText size="20" class="mr-3"/>
              </template>
              <v-list-item-title>DOCX</v-list-item-title>
              <template v-slot:append v-if="exportingProjectId === project.id && exportingFormat === 'docx'">
                <v-progress-circular indeterminate size="16" width="2" color="primary"></v-progress-circular>
              </template>
            </v-list-item>
             <v-list-item
              @click="$emit('handle-export', { projectId: project.id, format: 'pdf' })"
              :disabled="!!exportingProjectId"
              title="Exporter Projet en PDF"
            >
              <template v-slot:prepend>
                 <IconFileTypePdf size="20" class="mr-3"/>
              </template>
              <v-list-item-title>PDF</v-list-item-title>
               <template v-slot:append v-if="exportingProjectId === project.id && exportingFormat === 'pdf'">
                 <v-progress-circular indeterminate size="16" width="2" color="primary"></v-progress-circular>
               </template>
             </v-list-item>
             <v-list-item
              @click="$emit('handle-export', { projectId: project.id, format: 'txt' })"
              :disabled="!!exportingProjectId"
              title="Exporter Projet en TXT"
            >
               <template v-slot:prepend>
                 <IconFileText size="20" class="mr-3"/>
               </template>
              <v-list-item-title>TXT</v-list-item-title>
               <template v-slot:append v-if="exportingProjectId === project.id && exportingFormat === 'txt'">
                 <v-progress-circular indeterminate size="16" width="2" color="primary"></v-progress-circular>
               </template>
             </v-list-item>
             <v-list-item
              @click="$emit('handle-export', { projectId: project.id, format: 'epub' })"
              :disabled="!!exportingProjectId"
              title="Exporter Projet en EPUB"
            >
               <template v-slot:prepend>
                 <IconBook size="20" class="mr-3"/>
               </template>
              <v-list-item-title>EPUB</v-list-item-title>
               <template v-slot:append v-if="exportingProjectId === project.id && exportingFormat === 'epub'">
                 <v-progress-circular indeterminate size="16" width="2" color="primary"></v-progress-circular>
               </template>
             </v-list-item>

            <v-divider class="my-1"></v-divider>
            <v-list-item @click="$emit('open-delete', project, 'project')" title="Supprimer le projet" class="text-error">
               <template v-slot:prepend>
                 <IconTrash size="20" class="mr-3" />
               </template>
              <v-list-item-title>Supprimer</v-list-item-title>
            </v-list-item>
          </v-list>
        </v-menu>
      </template>
    </v-list-item>

    <slot name="chapter-list"></slot>

  </v-card>
</template>

<script setup>
import { defineProps, defineEmits, onMounted } from 'vue'; // Ajout de onMounted
import {
  VCard, VListItem, VListItemTitle, VListItemSubtitle, VListSubheader,
  VBtn, VMenu, VDivider, VCheckboxBtn, VProgressCircular, VList
} from 'vuetify/components';

import {
  IconFolder, IconDotsVertical, IconScan, IconPencil, IconTrash,
  IconFileText, IconFileTypePdf, IconBook
} from '@tabler/icons-vue';

const props = defineProps({
  project: {
    type: Object,
    required: true
  },
  selectedProjectIds: {
    type: Array,
    default: () => []
  },
  exportingProjectId: {
    type: [Number, null],
    default: null
  },
  exportingFormat: {
    type: [String, null],
    default: null
  }
});

const emit = defineEmits([
  'toggle-selection',
  'open-edit',
  'open-analysis',
  'handle-export',
  'open-delete',
  'chapters-requested' // Ajout de l'événement ici
]);

// Émettre 'chapters-requested' lorsque le composant ProjectItem est monté
// Cela garantit que les chapitres sont chargés pour chaque projet affiché.
onMounted(() => {
  if (props.project && props.project.id) {
    emit('chapters-requested', props.project.id);
  }
});

</script>

<style scoped>
.project-card {
  border-radius: 12px;
  overflow: hidden;
  border-color: rgba(var(--v-theme-on-surface), 0.12);
  background-color: rgb(var(--v-theme-surface));
}

.project-header {
  border-bottom: 1px solid rgba(var(--v-theme-on-surface), 0.09);
  cursor: pointer;
}

.folder-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background-color: rgba(var(--v-theme-primary), 0.12);
  color: rgb(var(--v-theme-primary-darken-1, var(--v-theme-primary)));
  flex-shrink: 0;
}

.project-description {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  white-space: normal;
  margin-top: 2px;
}

/* Le bouton de menu reste perceptible (voir app.css : .action-menu-btn). */
</style>