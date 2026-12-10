"""Analyses de cohérence (spaCy) et de contenu (IA).

Le routeur `routers/analysis.py` ne fait plus que déclarer les endpoints ;
toute la logique vit ici.
"""

import json
import logging
import re
from typing import Dict, List, Optional

import spacy
from bs4 import BeautifulSoup
from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from .. import models
from ..ai_services.factory import create_adapter
from ..ai_services.base import GenerationRequest
from ..config import settings
from ..crud_api_keys import get_decrypted_api_key
from ..schemas import (
    ChapterAnalysisResponse,
    ChapterAnalysisStats,
    ConsistencyAnalysisResponse,
    EntityInfo,
    Suggestion,
)

logger = logging.getLogger(__name__)


def _load_spacy():
    """Charge le meilleur modèle français disponible, ou None."""
    for model_name in ("fr_core_news_md", "fr_core_news_sm"):
        try:
            nlp = spacy.load(model_name)
            logger.info("Modèle spaCy '%s' chargé.", model_name)
            return nlp
        except OSError:
            continue
    logger.error(
        "Aucun modèle spaCy français trouvé. "
        "Installez-en un : python -m spacy download fr_core_news_md (ou sm)"
    )
    return None


nlp = _load_spacy()


def _html_to_text(html_content: Optional[str]) -> str:
    soup = BeautifulSoup(html_content or "", "html.parser")
    return soup.get_text(separator=" ", strip=True)


def analyze_project_consistency(db: Session, project_id: int) -> ConsistencyAnalysisResponse:
    """Analyse les entités nommées d'un projet entier."""
    if nlp is None:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Service d'analyse NLP non disponible (modèle spaCy manquant).",
        )

    logger.info("Starting consistency analysis for project_id: %s", project_id)

    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    chapters = db.query(models.Chapter).filter(models.Chapter.project_id == project_id).all()
    if not chapters:
        return ConsistencyAnalysisResponse(
            project_id=project_id,
            total_chapters=0,
            total_words=0,
            warnings=["Aucun chapitre trouvé pour ce projet."],
        )

    full_text = ""
    for chapter in chapters:
        if chapter.content:
            full_text += (
                f"\n\n--- CHAPITRE: {chapter.title} ---\n\n"
                + _html_to_text(chapter.content)
            )

    if not full_text.strip():
        return ConsistencyAnalysisResponse(
            project_id=project_id,
            total_chapters=len(chapters),
            total_words=0,
            warnings=["Les chapitres de ce projet sont vides."],
        )

    logger.info("Processing text with spaCy (length: %s chars)...", len(full_text))
    doc = nlp(full_text)
    logger.info("spaCy processing complete.")

    entity_counts: Dict[tuple, int] = {}
    total_words = 0
    for token in doc:
        if not token.is_punct and not token.is_space:
            total_words += 1

    for ent in doc.ents:
        if ent.label_ in ("PER", "LOC", "ORG"):
            key = (ent.text.lower(), ent.label_)
            entity_counts[key] = entity_counts.get(key, 0) + 1

    entities_response: List[EntityInfo] = [
        EntityInfo(text=text, label=label, count=count)
        for (text, label), count in sorted(
            entity_counts.items(), key=lambda item: item[1], reverse=True
        )
    ]

    logger.info(
        "Analysis complete for project %s. Found %s unique entities.",
        project_id,
        len(entities_response),
    )

    return ConsistencyAnalysisResponse(
        project_id=project_id,
        total_chapters=len(chapters),
        total_words=total_words,
        entities=entities_response,
        warnings=[],
    )


async def _call_ai(ai_service, prompt: str, provider: str) -> str:
    """Appelle l'adaptateur IA et renvoie le texte brut."""
    if not hasattr(ai_service, "generate"):
        raise NotImplementedError(
            f"Le service IA {provider} ne supporte pas de méthode de génération reconnue."
        )
    response_obj = await ai_service.generate(GenerationRequest(prompt=prompt))
    return response_obj.text if hasattr(response_obj, "text") else str(response_obj)


def _extract_json_payload(raw_response: str) -> str:
    """Isole un bloc JSON d'une réponse LLM, en tolérant les fences Markdown."""
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```|([\s\S]*)", raw_response.strip(), re.DOTALL)
    if not match:
        return raw_response.strip()
    content = match.group(1) if match.group(1) is not None else match.group(2)
    json_start = re.search(r"\[|\{", content)
    return content[json_start.start():] if json_start else content


def _parse_suggestions(raw_response: str) -> List[Suggestion]:
    """Parse la réponse IA en suggestions, avec réparation d'un JSON tronqué."""
    json_str = _extract_json_payload(raw_response)
    if not json_str.strip():
        logger.error("Aucun contenu JSON valide dans la réponse de l'IA.")
        logger.error("Réponse brute de l'IA: %s", raw_response)
        raise HTTPException(status_code=500, detail="La réponse de l'IA ne contenait pas de JSON valide.")

    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError as exc:
        logger.warning("Parsing JSON direct échoué: %s. Tentative de réparation.", exc)
        last_brace_index = json_str.rfind("}")
        if last_brace_index == -1:
            logger.error("Aucun objet JSON partiel à réparer.")
            raise HTTPException(
                status_code=500,
                detail="La réponse de l'IA ne contenait pas de JSON valide.",
            )
        repaired = json_str[: last_brace_index + 1] + "]"
        try:
            parsed = json.loads(repaired)
        except json.JSONDecodeError as exc2:
            logger.error("JSON invalide même après réparation: %s", exc2)
            logger.error("Chaîne JSON extraite: %s", json_str)
            raise HTTPException(
                status_code=500,
                detail="La réponse de l'IA n'était pas un JSON valide, même après tentative de réparation.",
            )

    suggestions: List[Suggestion] = []
    for item in parsed:
        try:
            suggestions.append(Suggestion(**item))
        except ValidationError as exc:
            logger.warning("Suggestion invalide de l'IA ignorée : %s. Erreur: %s", item, exc)
    return suggestions


async def analyze_chapter_content(
    db: Session, chapter_id: int, provider: str, model: Optional[str] = None
) -> ChapterAnalysisResponse:
    """Analyse un chapitre et renvoie statistiques + suggestions IA."""
    logger.info("Starting content analysis for chapter_id: %s", chapter_id)

    chapter = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")

    if not (chapter.content or "").strip():
        logger.warning("Chapter %s content is empty. Returning basic stats.", chapter_id)
        return ChapterAnalysisResponse(
            chapter_id=chapter_id,
            stats=ChapterAnalysisStats(word_count=0),
            suggestions=[],
        )

    content_plain_text = _html_to_text(chapter.content)
    logger.info(
        "Plain text for analysis (chapter %s, length: %s): %s...",
        chapter_id,
        len(content_plain_text),
        content_plain_text[:500],
    )

    previous_chapter_summary_context = ""
    if chapter.order is not None and chapter.order > 0:
        previous_chapter = (
            db.query(models.Chapter)
            .filter(
                models.Chapter.project_id == chapter.project_id,
                models.Chapter.order == chapter.order - 1,
            )
            .first()
        )
        if previous_chapter and previous_chapter.summary:
            previous_chapter_summary_context = f"""
CONTEXTE DU CHAPITRE PRÉCÉDENT ({previous_chapter.title}):
---
{previous_chapter.summary}
---

Vous analysez maintenant le CHAPITRE ACTUEL ({chapter.title}).
"""
            logger.info(
                "Injecting summary of previous chapter (ID: %s, Title: %s) into AI prompt.",
                previous_chapter.id,
                previous_chapter.title,
            )

    stats = ChapterAnalysisStats(word_count=len(content_plain_text.split()))

    try:
        provider_lower = provider.lower()
        model_name_to_use = model

        api_key_to_use = get_decrypted_api_key(db, provider_lower, settings_fallback=settings)
        if not api_key_to_use:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Clé API pour le fournisseur '{provider_lower}' non configurée "
                    "dans la base de données ou le fichier .env."
                ),
            )

        if not model_name_to_use:
            default_model_key = f"{provider_lower}_analysis_model_name"
            fallback_model_key = f"{provider_lower}_model_name"
            model_name_to_use = getattr(
                settings, default_model_key, getattr(settings, fallback_model_key, None)
            )

        ai_service = create_adapter(provider_lower, api_key=api_key_to_use, model=model_name_to_use)
        if not ai_service:
            raise HTTPException(
                status_code=500,
                detail=f"Impossible d'initialiser le service IA pour {provider_lower}",
            )

        prompt = f"""
        {previous_chapter_summary_context}
        <instruction>
        Tu es un assistant d'écriture expert. Analyse le texte du CHAPITRE ACTUEL ci-dessous.
        Identifie les fautes de grammaire, d'orthographe, les problèmes de style (répétitions, phrases maladroites), et les incohérences.
        Pour chaque problème identifié, fournis une suggestion d'amélioration.
        Ta réponse DOIT être un objet JSON valide, qui est une liste de suggestions.
        Chaque suggestion dans la liste doit être un objet JSON avec les clés suivantes :
        - "original_text": Le segment de texte exact à corriger.
        - "start_index": L'index de début du segment dans le texte original.
        - "end_index": L'index de fin du segment dans le texte original.
        - "suggested_text": La version corrigée ou améliorée du segment.
        - "explanation": Une brève explication de la raison de la suggestion.
        - "suggestion_type": Une catégorie pour la suggestion (par exemple, "Grammaire", "Style", "Orthographe", "Clarté", "Incohérence").

        Exemple de format de sortie JSON attendu :
        [
            {{
                "original_text": "Il sont aller au marché.",
                "start_index": 10,
                "end_index": 32,
                "suggested_text": "Ils sont allés au marché.",
                "explanation": "Accord du participe passé avec l'auxiliaire 'être' et correction du pronom sujet.",
                "suggestion_type": "Grammaire"
            }},
            {{
                "original_text": "Le grand homme grand.",
                "start_index": 45,
                "end_index": 64,
                "suggested_text": "L'homme de grande taille.",
                "explanation": "Répétition du mot 'grand'.",
                "suggestion_type": "Style"
            }}
        ]
        Ne fournis AUCUN texte en dehors de cet objet JSON. La réponse doit commencer par `[` et se terminer par `]`.
        </instruction>
        <texte_original_a_analyser>
        {content_plain_text}
        </texte_original_a_analyser>
        """

        logger.info("Sending prompt to %s (model: %s)...", provider_lower, model_name_to_use)
        ai_response_text = await _call_ai(ai_service, prompt, provider_lower)
        logger.info("Raw AI response: %s...", ai_response_text[:500])

        suggestions = _parse_suggestions(ai_response_text)

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(
            "Erreur inattendue lors de l'analyse du chapitre %s: %s",
            chapter_id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Erreur inattendue du serveur lors de l'analyse: {exc}",
        )

    return ChapterAnalysisResponse(
        chapter_id=chapter_id, stats=stats, suggestions=suggestions
    )
