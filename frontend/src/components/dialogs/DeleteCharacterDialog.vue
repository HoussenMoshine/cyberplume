<template>
  <v-dialog v-model="isOpen" persistent max-width="400px">
    <v-card>
      <v-card-title class="text-h5 error--text d-flex align-center">
        <IconAlertCircle size="24" class="mr-2" color="error"/>
        Confirmer la suppression
      </v-card-title>
      <v-card-text>
        Êtes-vous sûr de vouloir supprimer le personnage "<strong>{{ deletingCharacter?.name }}</strong>" ?
        <br>
        <strong>Cette action est irréversible.</strong>
      </v-card-text>
      <v-card-actions>
        <v-spacer></v-spacer>
        <v-btn color="grey darken-1" text @click="closeDeleteConfirmDialog" :disabled="isDeleting">
          Annuler
        </v-btn>
        <v-btn
          color="error"
          text
          @click="confirmDeleteCharacter"
          :loading="isDeleting"
        >
          Supprimer
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { ref, computed } from 'vue';
import { charactersApi } from '@/api/characters.js';
import { handleApiError } from '@/utils/errorHandler.js';
import { useSnackbar } from '@/composables/useSnackbar.js';
import { IconAlertCircle } from '@tabler/icons-vue';
import {
  VSpacer, VBtn, VDialog, VCard, VCardTitle, VCardText, VCardActions
} from 'vuetify/components';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  character: { type: Object, default: null },
});
const emit = defineEmits(['update:modelValue', 'deleted']);
const isOpen = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
});
const deletingCharacter = computed(() => props.character);
const { displaySnackbar: showSnackbar } = useSnackbar();

const isDeleting = ref(false);

const closeDeleteConfirmDialog = () => {
  isOpen.value = false;
};

// Confirmation de suppression (reprend confirmDeleteCharacter du parent).
const confirmDeleteCharacter = async () => {
  if (!deletingCharacter.value) return;

  isDeleting.value = true;
  try {
    await charactersApi.remove(deletingCharacter.value.id);
    closeDeleteConfirmDialog();
    emit('deleted');
    showSnackbar('Personnage supprimé avec succès.', 'success');
  } catch (error) {
    const deleteErrorMsg = handleApiError(error, 'suppression du personnage');
    showSnackbar(deleteErrorMsg, 'error');
    console.error("Delete character error:", error);
    closeDeleteConfirmDialog();
  } finally {
    isDeleting.value = false;
  }
};
</script>
