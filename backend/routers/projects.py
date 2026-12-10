from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import logging

# Importer les modèles SQLAlchemy, les schémas Pydantic et la dépendance get_db
from .. import models, schemas
from ..database import get_db

logger = logging.getLogger(__name__)


router = APIRouter(tags=["Projects"])

# --- Endpoints pour les Projets ---

@router.post("/projects", response_model=schemas.ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(project: schemas.ProjectCreate, db: Session = Depends(get_db)):
    """
    Crée un nouveau projet.
    """
    db_project = models.Project(**project.model_dump()) # Utiliser model_dump pour Pydantic v2+
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project

@router.get("/projects", response_model=List[schemas.ProjectRead])
async def read_projects(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Récupère une liste de projets avec pagination.
    Inclut les informations de base des chapitres associés, triés par leur ordre.
    """
    projects = db.query(models.Project).offset(skip).limit(limit).all()
    # Le tri est géré par la relation `order_by='Chapter.order'` dans models/
    return projects

@router.get("/projects/{project_id}", response_model=schemas.ProjectRead)
async def read_project(project_id: int, db: Session = Depends(get_db)):
    """
    Récupère un projet spécifique par son ID, incluant les informations
    de base de ses chapitres, triés par leur ordre.
    """
    db_project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if db_project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    # Le tri est géré par la relation `order_by='Chapter.order'` dans models/
    return db_project

@router.put("/projects/{project_id}", response_model=schemas.ProjectRead)
async def update_project(project_id: int, project_update: schemas.ProjectUpdate, db: Session = Depends(get_db)):
    """
    Met à jour un projet existant.
    """
    db_project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if db_project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    # Mettre à jour les champs fournis
    update_data = project_update.model_dump(exclude_unset=True) # Utiliser model_dump pour Pydantic v2+
    for key, value in update_data.items():
        setattr(db_project, key, value)

    db.add(db_project) # Ajoute l'objet modifié à la session
    db.commit()
    db.refresh(db_project)
    return db_project

# IMPORTANT : la route batch doit être déclarée AVANT /projects/{project_id},
# sinon Starlette associe "batch" à project_id et renvoie 422.
@router.delete("/projects/batch", status_code=status.HTTP_204_NO_CONTENT)
async def delete_projects_batch(batch_data: schemas.DeleteBatchSchema, db: Session = Depends(get_db)):
    """
    Supprime plusieurs projets et leurs chapitres associés en une seule fois.
    """
    projects_to_delete = db.query(models.Project).filter(models.Project.id.in_(batch_data.ids)).all()

    if not projects_to_delete:
        return None

    # Optionnel: Logguer si certains IDs n'ont pas été trouvés
    if len(projects_to_delete) != len(set(batch_data.ids)):
        found_ids = {p.id for p in projects_to_delete}
        not_found_ids = [id for id in set(batch_data.ids) if id not in found_ids]
        logger.warning("Projects with IDs %s not found for batch delete.", not_found_ids)

    for project in projects_to_delete:
        db.delete(project) # Assumant cascade delete

    db.commit()
    return None


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: int, db: Session = Depends(get_db)):
    """
    Supprime un projet et potentiellement ses chapitres associés (selon la configuration de la relation).
    """
    logger.info("Attempting to delete project with ID: %s", project_id)
    db_project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if db_project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    # Assumant que la cascade delete est configurée dans models/ pour les chapitres
    db.delete(db_project)
    db.commit()
    return None
