<template>
  <v-dialog v-model="isOpen" persistent max-width="600px">
    <v-card>
      <v-card-title>
        <span class="text-h5">{{ editingCharacter && editingCharacter.id ? 'Modifier' : 'Ajouter' }} un Personnage</span>
      </v-card-title>
      <v-card-text>
        <v-container>
          <v-row>
            <v-col cols="12">
              <v-text-field
                v-model="editFormData.name"
                label="Nom*"
                required
                :error-messages="editErrors.name"
                @input="editErrors.name = ''"
              ></v-text-field>
            </v-col>
            <v-col cols="12">
              <v-textarea
                v-model="editFormData.description"
                label="Description"
                rows="3"
                auto-grow
              ></v-textarea>
            </v-col>
            <v-col cols="12">
              <v-textarea
                v-model="editFormData.backstory"
                label="Backstory"
                rows="5"
                auto-grow
              ></v-textarea>
            </v-col>
          </v-row>
          <v-alert v-if="editError" type="error" density="comfortable" variant="tonal" class="mt-2">
            {{ editError }}
          </v-alert>
        </v-container>
        <small>*champ requis</small>
      </v-card-text>
      <v-card-actions>
        <v-spacer></v-spacer>
        <v-btn variant="text" @click="closeEditDialog" :disabled="isEditing">
          Annuler
        </v-btn>
        <v-btn
          color="primary"
          @click="submitEditCharacter"
          :loading="isEditing"
          :disabled="isEditing || !editFormData.name"
        >
          Enregistrer
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue';
import { charactersApi } from '@/api/characters.js';
import { handleApiError } from '@/utils/errorHandler.js';
import { useSnackbar } from '@/composables/useSnackbar.js';
import {
  VContainer, VSpacer, VBtn, VRow, VCol,
  VDialog, VCard, VCardTitle, VCardText, VTextarea, VCardActions, VAlert, VTextField
} from 'vuetify/components';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  // null = ajout manuel, objet = édition (repris de l'ancien editingCharacter).
  character: { type: Object, default: null },
});
const emit = defineEmits(['update:modelValue', 'saved']);
const isOpen = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
});
const editingCharacter = computed(() => props.character);
const { displaySnackbar: showSnackbar } = useSnackbar();

const editFormData = reactive({ id: null, name: '', description: '', backstory: '' });
const isEditing = ref(false);
const editError = ref(null);
const editErrors = reactive({ name: '' });

const closeEditDialog = () => {
  isOpen.value = false;
};

// Ouverture : pré-remplir depuis la prop (reprend openEditDialog du parent).
watch(() => props.modelValue, (open) => {
  if (!open) return;
  editError.value = null;
  editErrors.name = '';
  const character = props.character;
  if (character) {
    editFormData.id = character.id;
    editFormData.name = character.name;
    editFormData.description = character.description || '';
    editFormData.backstory = character.backstory || '';
  } else {
    editFormData.id = null;
    editFormData.name = '';
    editFormData.description = '';
    editFormData.backstory = '';
  }
});

const submitEditCharacter = async () => {
  if (!editFormData.name) {
    editErrors.name = 'Le nom est requis.';
    return;
  }
  await saveCharacter({ ...editFormData });
};

// Sauvegarde créer/mettre à jour (branche édition de l'ancien
// saveCharacter du parent ; l'erreur reste affichée dans la dialogue).
const saveCharacter = async (characterData) => {
  const isUpdate = !!characterData.id;
  isEditing.value = true;
  editError.value = null;

  try {
    if (isUpdate) {
      await charactersApi.update(characterData.id, characterData);
    } else {
      await charactersApi.create({
        name: characterData.name,
        description: characterData.description,
        backstory: characterData.backstory,
      });
    }
    closeEditDialog();
    emit('saved');
    showSnackbar(`Personnage ${isUpdate ? 'mis à jour' : 'ajouté'} avec succès !`, 'success');
  } catch (error) {
    editError.value = handleApiError(error, `${isUpdate ? 'mise à jour' : 'ajout'} du personnage`);
    console.error("Save character error:", error);
  } finally {
    isEditing.value = false;
  }
};
</script>
