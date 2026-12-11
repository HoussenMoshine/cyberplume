"""Fournisseurs IA : catalogue commun et fournisseurs personnalisés.

- ``GET /providers`` alimente les sélecteurs IA du frontend (natifs +
  personnalisés, avec l'état de configuration de chacun).
- ``/custom-providers`` gère les fournisseurs OpenAI-compatibles saisis
  dans l'interface (création en quelques clics depuis un raccourci).

Le routeur n'a pas de préfixe propre : il est monté sous ``/api``.
"""

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import crud_custom_providers, schemas
from ..config import Settings, get_settings
from ..database import get_db
from ..provider_resolver import list_provider_catalog

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Fournisseurs IA"])


@router.get("/providers", response_model=List[schemas.ProviderCatalogEntry])
def list_providers(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Tous les fournisseurs sélectionnables (natifs + personnalisés)."""
    return list_provider_catalog(db, settings_fallback=settings)


@router.get("/custom-providers", response_model=List[schemas.CustomProviderRead])
def list_custom_providers(db: Session = Depends(get_db)):
    """Les fournisseurs personnalisés enregistrés (sans les clés)."""
    return crud_custom_providers.list_custom_providers(db)


@router.post(
    "/custom-providers",
    response_model=schemas.CustomProviderRead,
    status_code=status.HTTP_201_CREATED,
)
def create_custom_provider(
    payload: schemas.CustomProviderCreate,
    db: Session = Depends(get_db),
):
    """Enregistre un fournisseur personnalisé OpenAI-compatible."""
    try:
        return crud_custom_providers.create_custom_provider(db, payload)
    except crud_custom_providers.DuplicateProviderError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception:
        logger.exception("Erreur lors de la création du fournisseur personnalisé")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur interne lors de la création du fournisseur.",
        )


@router.put(
    "/custom-providers/{provider_id}",
    response_model=schemas.CustomProviderRead,
)
def update_custom_provider(
    provider_id: str,
    payload: schemas.CustomProviderUpdate,
    db: Session = Depends(get_db),
):
    """Modifie un fournisseur personnalisé (clé vide = inchangée)."""
    try:
        updated = crud_custom_providers.update_custom_provider(db, provider_id, payload)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception:
        logger.exception("Erreur lors de la mise à jour du fournisseur personnalisé")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur interne lors de la mise à jour du fournisseur.",
        )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Fournisseur personnalisé inconnu : {provider_id}",
        )
    return updated


@router.delete(
    "/custom-providers/{provider_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_custom_provider(provider_id: str, db: Session = Depends(get_db)):
    """Supprime un fournisseur personnalisé et sa clé chiffrée."""
    if not crud_custom_providers.delete_custom_provider(db, provider_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Fournisseur personnalisé inconnu : {provider_id}",
        )
    return None
