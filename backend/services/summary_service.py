import logging
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from .. import models
from ..ai_services.factory import create_adapter
from ..ai_services.base import GenerationRequest
from ..config import settings
from ..crud_api_keys import get_decrypted_api_key
from ..utils.text_extractor import extract_text_from_html

logger = logging.getLogger(__name__)


async def generate_and_save_summary(
    db_chapter: models.Chapter,
    db: Session,
    provider: str,
    model: Optional[str] = None,
) -> str:
    """Génère un résumé du chapitre, le sauvegarde en base et le renvoie."""
    if not db_chapter.content:
        return _store_summary(db_chapter, db, "")

    plain_text_content = extract_text_from_html(db_chapter.content)
    if not plain_text_content.strip():
        return _store_summary(db_chapter, db, "")

    provider_name = provider
    model_name = model
    try:
        api_key = get_decrypted_api_key(db, provider_name, settings_fallback=settings)
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"API key for provider '{provider_name}' not configured in DB or .env.",
            )
        ai_service = create_adapter(provider_name, api_key=api_key, model=model_name)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI service provider '{provider_name}' not found or misconfigured: {exc}",
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception(
            "Erreur inattendue lors de l'initialisation du service IA pour %s", provider_name
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error initializing AI service for {provider_name}: {exc}",
        )

    if not ai_service:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not initialize AI service for {provider_name}",
        )

    prompt = f"""
&lt;instruction&gt;
Tu es un synthétiseur de texte expert. Ta seule fonction est de produire un résumé d'un seul paragraphe du texte fourni.
Le résumé doit capturer les points essentiels de l'intrigue, les développements de personnages et les informations clés.
NE PAS inclure de titres, de listes, de suggestions de reformulation, ou tout autre texte en dehors du paragraphe de résumé.
La sortie doit être un unique paragraphe de texte brut.
&lt;/instruction&gt;

&lt;texte_a_resumer&gt;
{plain_text_content}
&lt;/texte_a_resumer&gt;

&lt;resume_un_paragraphe&gt;
"""

    try:
        response_obj = await ai_service.generate(GenerationRequest(prompt=prompt))
        generated_summary = (
            response_obj.text if hasattr(response_obj, "text") else str(response_obj)
        )
        if not generated_summary.strip():
            logger.warning(
                "Le résumé généré pour le chapitre %s est vide.", db_chapter.id
            )
            generated_summary = (
                "Le résumé n'a pas pu être généré ou le contenu était insuffisant."
            )
    except Exception as exc:
        logger.exception(
            "Erreur lors de la génération du résumé pour le chapitre %s avec %s",
            db_chapter.id,
            provider_name,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Erreur du service IA lors de la génération du résumé: {exc}",
        )

    return _store_summary(db_chapter, db, generated_summary.strip())


def _store_summary(db_chapter: models.Chapter, db: Session, summary: str) -> str:
    db_chapter.summary = summary
    db.add(db_chapter)
    db.commit()
    db.refresh(db_chapter)
    return db_chapter.summary
