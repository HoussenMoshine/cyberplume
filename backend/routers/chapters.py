import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from .. import models, schemas
from ..database import get_db
from ..schemas import ReorderItemsSchema
from ..services import summary_service

logger = logging.getLogger(__name__)


router = APIRouter(tags=["Chapters"])

# --- Endpoints pour les Chapitres ---

# Correction: Imbriquer la route sous /projects/{project_id}/chapters
@router.post("/projects/{project_id}/chapters", response_model=schemas.ChapterRead, status_code=status.HTTP_201_CREATED)
async def create_chapter_for_project(project_id: int, chapter_data: schemas.ChapterCreateNoProjectId, db: Session = Depends(get_db)):
    """
    Crée un nouveau chapitre associé à un projet existant (identifié par l'URL).
    L'ordre initial sera déterminé automatiquement (ajout à la fin).
    """
    # Vérifier si le projet parent existe
    db_project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if db_project is None:
        raise HTTPException(status_code=404, detail=f"Project with id {project_id} not found")

    # Vérifier si le personnage POV existe (si fourni)
    if chapter_data.pov_character_id:
        db_character = db.query(models.Character).filter(models.Character.id == chapter_data.pov_character_id).first()
        if db_character is None:
             raise HTTPException(status_code=404, detail=f"Character with id {chapter_data.pov_character_id} not found")

    # Déterminer le prochain ordre
    last_chapter = db.query(models.Chapter).filter(models.Chapter.project_id == project_id).order_by(models.Chapter.order.desc()).first()
    next_order = (last_chapter.order + 1) if last_chapter else 0

    # Créer l'objet Chapter en ajoutant project_id et order
    chapter_dict = chapter_data.model_dump()
    chapter_dict.pop('order', None) # Retirer l'ordre du payload s'il est présent
    db_chapter = models.Chapter(**chapter_dict, project_id=project_id, order=next_order)
    db.add(db_chapter)
    db.commit()
    db.refresh(db_chapter)
    return db_chapter

@router.get("/projects/{project_id}/chapters", response_model=List[schemas.ChapterReadBasic])
async def read_project_chapters(project_id: int, db: Session = Depends(get_db)):
    """
    Récupère la liste des chapitres (informations de base) pour un projet donné,
    triés par leur ordre.
    """
    db_project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if db_project is None:
        raise HTTPException(status_code=404, detail=f"Project with id {project_id} not found")

    # Le tri est géré par la relation `order_by='Chapter.order'` dans models/
    chapters = db.query(models.Chapter).filter(models.Chapter.project_id == project_id).order_by(models.Chapter.order).all()
    return chapters

# IMPORTANT : déclarée AVANT /chapters/{chapter_id} pour ne pas être masquée.
@router.delete("/chapters/batch-delete", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chapters_batch(batch_data: schemas.DeleteBatchSchema, db: Session = Depends(get_db)):
    """
    Supprime plusieurs chapitres en une seule fois.
    """
    chapters_to_delete = db.query(models.Chapter).filter(models.Chapter.id.in_(batch_data.ids)).all()

    if not chapters_to_delete:
        return None # Ou lever une 404 si aucun ID n'est trouvé ? Pour l'instant, silencieux.

    # Optionnel: Logguer si certains IDs n'ont pas été trouvés
    if len(chapters_to_delete) != len(set(batch_data.ids)):
        found_ids = {c.id for c in chapters_to_delete}
        not_found_ids = [id for id in set(batch_data.ids) if id not in found_ids]
        logger.warning("Chapters with IDs %s not found for batch delete.", not_found_ids)

    for chapter in chapters_to_delete:
        db.delete(chapter)

    db.commit()
    return None


@router.get("/chapters/{chapter_id}", response_model=schemas.ChapterRead)
async def read_chapter(chapter_id: int, db: Session = Depends(get_db)):
    """
    Récupère un chapitre spécifique par son ID, incluant son contenu et ses scènes (triées).
    """
    db_chapter = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
    if db_chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found")
    # Le tri des scènes est géré par la relation `order_by='Scene.order'` dans models/
    return db_chapter

# Correction: Utiliser ChapterUpdate pour la mise à jour partielle
@router.put("/chapters/{chapter_id}", response_model=schemas.ChapterRead)
async def update_chapter(chapter_id: int, chapter_update: schemas.ChapterUpdate, db: Session = Depends(get_db)):
    """
    Met à jour un chapitre existant (titre, contenu, personnage POV, ordre).
    Ne permet pas de changer le projet associé.
    ATTENTION: La mise à jour de l'ordre ici peut désynchroniser l'ordre global.
              Préférez utiliser la route /reorder pour les changements d'ordre.
    """
    db_chapter = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
    if db_chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found")

    # Vérifier si le nouveau personnage POV existe (si fourni et différent)
    new_pov_id = getattr(chapter_update, 'pov_character_id', None)
    if new_pov_id is not None and new_pov_id != db_chapter.pov_character_id:
        db_character = db.query(models.Character).filter(models.Character.id == new_pov_id).first()
        if db_character is None:
             raise HTTPException(status_code=404, detail=f"Character with id {new_pov_id} not found")

    # Mettre à jour les champs fournis
    update_data = chapter_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_chapter, key, value)

    db.add(db_chapter)
    db.commit()
    db.refresh(db_chapter)
    return db_chapter

@router.delete("/chapters/{chapter_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chapter(chapter_id: int, db: Session = Depends(get_db)):
    """
    Supprime un chapitre spécifique par son ID.
    """
    logger.info("Attempting to delete chapter with ID: %s", chapter_id)
    try:
        db_chapter = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
        if db_chapter is None:
            logger.warning("Chapter with ID %s not found for deletion.", chapter_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chapter not found")

        # Supprimer les scènes associées manuellement
        num_deleted_scenes = db.query(models.Scene).filter(models.Scene.chapter_id == chapter_id).delete(synchronize_session='evaluate')
        logger.info("Deleted %s scenes associated with chapter ID %s.", num_deleted_scenes, chapter_id)

        db.delete(db_chapter)
        db.commit()
        logger.info("Successfully deleted chapter with ID: %s", chapter_id)
        return None # HTTP 204 ne retourne pas de contenu
    except HTTPException: # Re-lever les HTTPException pour que FastAPI les gère
        raise
    except Exception as exc:
        logger.exception("Erreur lors de la suppression du chapitre %s", chapter_id)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during chapter deletion.",
        )


@router.post("/projects/{project_id}/chapters/reorder", status_code=status.HTTP_204_NO_CONTENT)
async def reorder_project_chapters(project_id: int, reorder_data: ReorderItemsSchema, db: Session = Depends(get_db)):
    """
    Réordonne les chapitres d'un projet donné.
    La liste `ordered_ids` doit contenir tous les IDs des chapitres du projet,
    dans le nouvel ordre souhaité.
    """
    db_project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if db_project is None:
        raise HTTPException(status_code=404, detail=f"Project with id {project_id} not found")

    # Vérifier que tous les chapitres du projet sont présents dans la liste et vice-versa
    current_chapter_ids = {chapter.id for chapter in db_project.chapters}
    provided_chapter_ids = set(reorder_data.ordered_ids)

    if current_chapter_ids != provided_chapter_ids:
        missing_ids = current_chapter_ids - provided_chapter_ids
        extra_ids = provided_chapter_ids - current_chapter_ids
        detail = "Mismatch in chapter IDs for reordering. "
        if missing_ids:
            detail += f"Missing from payload: {missing_ids}. "
        if extra_ids:
            detail += f"Unknown in project: {extra_ids}."
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)

    # Mettre à jour l'ordre
    for i, chapter_id in enumerate(reorder_data.ordered_ids):
        chapter = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
        if chapter: # Devrait toujours être vrai à cause de la vérification ci-dessus
            chapter.order = i
            db.add(chapter)

    db.commit()
    return None

# --- Endpoint pour la Génération de Résumé de Chapitre ---

@router.post("/chapters/{chapter_id}/generate-summary", response_model=schemas.ChapterRead, status_code=status.HTTP_200_OK)
async def generate_chapter_summary_route(chapter_id: int, request: schemas.SummaryGenerateRequest, db: Session = Depends(get_db)):
    """
    Déclenche la génération et la sauvegarde du résumé pour un chapitre spécifique.
    Retourne le chapitre avec son résumé (potentiellement mis à jour).
    """
    db_chapter = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
    if db_chapter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chapter not found")

    try:
        await summary_service.generate_and_save_summary(db_chapter, db, provider=request.provider, model=request.model)
    except HTTPException as e:
        # Propage l'exception HTTP levée par le service (ex: erreur IA, configuration)
        raise e
    except Exception as e:
        logger.exception("Erreur inattendue lors de la génération du résumé pour le chapitre %s", chapter_id)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Erreur interne lors de la génération du résumé: {str(e)}")

    return db_chapter
