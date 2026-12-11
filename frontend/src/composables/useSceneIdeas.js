import { ref } from 'vue';
import { ideasApi } from '@/api/ideas.js';
import { useSnackbar } from '@/composables/useSnackbar'; // Assurez-vous que le chemin est correct

export function useSceneIdeas() {
    const isLoading = ref(false);
    const generatedIdeas = ref([]);
    const error = ref(null);
    const abortController = ref(null);
    // Correction: utiliser displaySnackbar et le renommer en showSnackbar pour l'appel local si souhaité,
    // ou utiliser directement displaySnackbar. Ici, nous allons le renommer pour minimiser les changements dans le reste du fichier.
    const { displaySnackbar: showSnackbar } = useSnackbar(); // Renommer displaySnackbar en showSnackbar localement

    async function generateIdeas(requestData) {
        isLoading.value = true;
        generatedIdeas.value = [];
        error.value = null;
        const controller = new AbortController();
        abortController.value = controller;

        try {
            const data = await ideasApi.generateSceneIdeas(requestData, controller.signal);

            if (data && data.ideas) {
                generatedIdeas.value = data.ideas;
                if (generatedIdeas.value.length === 0) {
                    showSnackbar('Aucune idée n\'a été générée.', 'info');
                }
            } else {
                throw new Error("Réponse invalide du serveur pour la génération d'idées.");
            }
        } catch (err) {
            if (err && err.name === 'AbortError') {
                // Arrêt demandé par l'utilisateur : pas une erreur, juste un retour à l'état libre.
                generatedIdeas.value = [];
                showSnackbar('Génération arrêtée.', 'info');
                return;
            }
            console.error("Erreur lors de la génération d'idées de scènes:", err);
            let errorMessage = "Une erreur est survenue lors de la génération des idées.";
            if (err.response && err.response.data && err.response.data.detail) {
                errorMessage = err.response.data.detail;
            } else if (err.message) {
                errorMessage = err.message;
            }
            error.value = errorMessage;
            showSnackbar(errorMessage, 'error');
            generatedIdeas.value = []; // S'assurer que les idées sont vides en cas d'erreur
        } finally {
            isLoading.value = false;
            if (abortController.value === controller) {
                abortController.value = null;
            }
        }
    }

    /** Arrête la génération en cours (requête HTTP abandonnée côté navigateur). */
    function cancelGeneration() {
        if (abortController.value) {
            abortController.value.abort();
        }
    }

    function copyToClipboard(textToCopy) {
        if (navigator.clipboard && window.isSecureContext) {
            navigator.clipboard.writeText(textToCopy)
                .then(() => {
                    showSnackbar('Idée copiée dans le presse-papiers !', 'success');
                })
                .catch(err => {
                    console.error('Erreur lors de la copie dans le presse-papiers:', err);
                    showSnackbar('Erreur lors de la copie.', 'error');
                    // Fallback pour les navigateurs non sécurisés ou sans API clipboard (moins probable avec les navigateurs modernes)
                    fallbackCopyToClipboard(textToCopy);
                });
        } else {
            // Fallback pour HTTP ou contextes non sécurisés
            fallbackCopyToClipboard(textToCopy);
        }
    }

    function fallbackCopyToClipboard(text) {
        const textArea = document.createElement('textarea');
        textArea.value = text;
        textArea.style.position = 'fixed'; // Empêche le défilement en haut de la page
        textArea.style.left = '-9999px'; // Déplace hors de l'écran
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();
        try {
            const successful = document.execCommand('copy');
            if (successful) {
                showSnackbar('Idée copiée (fallback) !', 'success');
            } else {
                showSnackbar('La copie (fallback) a échoué.', 'error');
            }
        } catch (err) {
            console.error('Erreur lors du fallback de copie:', err);
            showSnackbar('Erreur lors de la copie (fallback).', 'error');
        }
        document.body.removeChild(textArea);
    }


    return {
        isLoading,
        generatedIdeas,
        error,
        generateIdeas,
        cancelGeneration,
        copyToClipboard,
    };
}