import { ref, reactive } from 'vue';
import { projectsApi } from '@/api/projects.js';
import { handleApiError } from '@/utils/errorHandler.js';
import { logger } from '@/utils/logger.js';

export function useProjects() {
  const projects = ref([]);
  const loadingProjects = ref(false);
  const errorProjects = ref(null);
  const submittingProject = ref(false);
  const deletingItem = reactive({ type: null, id: null });

  const exportingProjectId = ref(null);
  const exportingFormat = ref(null);
  const exportError = ref(null);

  async function fetchProjects() {
    logger.log('useProjects: Fetching projects...');
    loadingProjects.value = true;
    errorProjects.value = null;
    try {
      projects.value = await projectsApi.list();
      logger.log('useProjects: Projects fetched successfully.', projects.value.length);
    } catch (error) {
      errorProjects.value = handleApiError(error, 'récupération des projets');
      console.error('useProjects: Failed to fetch projects:', error);
    } finally {
      loadingProjects.value = false;
    }
  }

  async function addProject(projectData) {
    logger.log('useProjects: Adding project...', projectData);
    submittingProject.value = true;
    errorProjects.value = null;
    try {
      const newProject = await projectsApi.create(projectData);
      projects.value.push(newProject);
      logger.log('useProjects: Project added successfully.', newProject);
      return newProject;
    } catch (error) {
      errorProjects.value = handleApiError(error, 'ajout du projet');
      console.error('useProjects: Failed to add project:', error);
      return null;
    } finally {
      submittingProject.value = false;
    }
  }

  async function updateProject(projectId, projectData) {
    logger.log(`useProjects: Updating project ${projectId}...`, projectData);
    submittingProject.value = true;
    errorProjects.value = null;
    try {
      const updatedProject = await projectsApi.update(projectId, projectData);
      const index = projects.value.findIndex(p => p.id === projectId);
      if (index !== -1) {
        projects.value[index] = updatedProject;
      }
      logger.log('useProjects: Project updated successfully.', updatedProject);
      return updatedProject;
    } catch (error) {
      errorProjects.value = handleApiError(error, `mise à jour du projet ${projectId}`);
      console.error(`useProjects: Failed to update project ${projectId}:`, error);
      return null;
    } finally {
      submittingProject.value = false;
    }
  }

  async function deleteProject(projectId) {
    logger.log(`useProjects: Deleting project ${projectId}...`);
    deletingItem.type = 'project';
    deletingItem.id = projectId;
    errorProjects.value = null;
    try {
      await projectsApi.remove(projectId);
      projects.value = projects.value.filter(p => p.id !== projectId);
      logger.log(`useProjects: Project ${projectId} deleted successfully.`);
      return true;
    } catch (error) {
      if (error.response?.status === 404) {
        console.warn(`useProjects: Project ${projectId} not found for deletion (maybe already deleted).`);
        projects.value = projects.value.filter(p => p.id !== projectId);
        return true;
      }
      errorProjects.value = handleApiError(error, `suppression du projet ${projectId}`);
      console.error(`useProjects: Failed to delete project ${projectId}:`, error);
      return false;
    } finally {
      deletingItem.type = null;
      deletingItem.id = null;
    }
  }

  async function exportProject(projectId, format) {
    logger.log(`useProjects: Exporting project ${projectId} as ${format}...`);
    exportingProjectId.value = projectId;
    exportingFormat.value = format;
    exportError.value = null;

    try {
      const filename = await projectsApi.export(projectId, format);
      logger.log(`useProjects: Project ${projectId} exported successfully as ${filename}.`);
      return true;
    } catch (error) {
      exportError.value = handleApiError(error, `export du projet ${projectId} en ${format}`);
      console.error(`useProjects: Failed to export project ${projectId} as ${format}:`, error);
      return false;
    } finally {
      exportingProjectId.value = null;
      exportingFormat.value = null;
    }
  }

  function getProjectById(projectId) {
    return projects.value.find(p => p.id === projectId);
  }

  return {
    projects,
    loadingProjects,
    errorProjects,
    submittingProject,
    deletingItem,
    exportingProjectId,
    exportingFormat,
    exportError,
    fetchProjects,
    addProject,
    updateProject,
    deleteProject,
    exportProject,
    getProjectById,
  };
}
