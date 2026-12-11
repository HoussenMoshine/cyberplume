import logging # Ajout du module logging
import re
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from backend.database import get_db
from backend.provider_resolver import ProviderConfigurationError, create_resolved_adapter
from backend.ai_services.base import AIProviderError, GenerationRequest
from backend.schemas import SceneIdeaRequest, SceneIdeaResponse
from backend.config import Settings, get_settings

router = APIRouter()

# Séparateur demandé au modèle entre scènes multiples : une ligne seule.
# Il permet de découper sans casser les paragraphes internes à chaque scène
# (l'ancien découpage sur les doubles sauts de ligne ne gardait que le
# premier paragraphe quand une seule scène était demandée).
SCENE_SEPARATOR = re.compile(r"(?m)^[ \t]*===+\s*SC[ÈE]NE\s*===+[ \t]*$")

# (Le plafond de tokens s'applique par scène : le routeur fait une requête
# par scène, chacune avec le budget complet de settings.)


def split_generated_scenes(raw: str, number_of_ideas: int) -> List[str]:
    """Découpe une réponse du modèle en scènes complètes.

    Seul le séparateur explicite découpe : les doubles sauts de ligne sont
    des frontières de PARAGRAPHES à l'intérieur d'une scène, jamais de
    scènes (l'ancien repli sur ``\\n\\n`` ne gardait que le premier
    paragraphe). Sans séparateur, tout le texte forme une seule scène.
    """
    text = (raw or "").strip()
    if not text:
        return []
    parts = [part.strip() for part in SCENE_SEPARATOR.split(text) if part.strip()]
    if len(parts) > 1:
        return parts[:number_of_ideas]
    return [text]


def build_scene_prompt(request_data: SceneIdeaRequest) -> str:
    """Prompt demandant UNE scène COMPLÈTE en prose (plusieurs paragraphes),
    pas une idée d'une ligne ni un résumé. Le routeur appelle le modèle une
    fois par scène demandée, chacune avec son propre budget de tokens."""
    parts = [
        "Écris une scène complète de roman, en prose narrative rédigée — pas un résumé, "
        "pas une liste d'idées, pas un plan.",
        "La scène doit faire entre 350 et 550 mots, répartis sur plusieurs paragraphes "
        "séparés par une ligne vide, avec narration, détails sensoriels et dialogues si la "
        "situation s'y prête. Elle doit avancer et se terminer sur un état changé "
        "(décision, révélation, tension nouée ou dénouée).",
        "Écris uniquement le texte de la scène : aucun titre, aucune introduction, "
        "aucun commentaire.",
    ]
    parts += [
        "Aucun titre, aucune introduction, aucun commentaire : uniquement le texte des scènes.",
        f"Genre: {request_data.genre}",
        f"Thème principal: {request_data.main_theme}",
        f"Éléments clés à inclure: {', '.join(request_data.key_elements) if request_data.key_elements else 'Non spécifié'}",
        f"Style d'écriture souhaité: {request_data.writing_style}",
        f"Ton: {request_data.tone}",
        f"Contexte général de l'histoire (si fourni): {request_data.story_context or 'Non fourni'}",
    ]
    if request_data.scene_type:
        parts.append(f"Type de scène souhaité: {request_data.scene_type}")
    if request_data.involved_characters:
        parts.append(
            f"Personnages à mettre en scène: {', '.join(request_data.involved_characters)}"
        )
    return "\n".join(parts)


@router.post("/scene/generate", response_model=SceneIdeaResponse)
async def generate_scene_ideas(
    request_data: SceneIdeaRequest = Body(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings)
):
    """
    Écrit une ou plusieurs scènes complètes (plusieurs paragraphes) selon les
    paramètres fournis.
    """
    logging.info(f"Received scene idea generation request: {request_data}")
    try:
        logging.info(f"Attempting to create AI adapter for provider: {request_data.ai_provider}, model: {request_data.model}")

        # Résolution unique du fournisseur (natif ou personnalisé) :
        # lève ProviderConfigurationError si la clé requise est absente.
        ai_service, _resolved = create_resolved_adapter(
            db,
            request_data.ai_provider,
            model=request_data.model,
            settings_fallback=settings,
        )

        full_prompt = build_scene_prompt(request_data)
        max_tokens = settings.default_max_tokens_scene_ideas

        logging.debug(f"Full prompt for scene ideas: {full_prompt}")
        logging.info(f"Calling AI service. Provider: {request_data.ai_provider}, Model: {request_data.model}, Max Tokens/scène: {max_tokens}, Scènes: {request_data.number_of_ideas}, Temperature: {request_data.temperature}")

        # Une requête par scène, chacune avec le budget complet : les modèles
        # « thinking » consomment l'essentiel d'un budget partagé en réflexion
        # (mesuré : 1148 tokens de réflexion sur 1200, 48 pour écrire), et une
        # seule méga-requête multi-scènes dépasserait le timeout par appel.
        ideas: List[str] = []
        last_error: Exception | None = None
        for _scene_index in range(max(1, request_data.number_of_ideas)):
            try:
                generated_raw = await ai_service.generate(
                    GenerationRequest(
                        prompt=full_prompt,
                        action="generer_idees_scene", # Action spécifique pour utiliser le prompt tel quel
                        max_tokens=max_tokens,
                        temperature=request_data.temperature,
                    )
                )
            except (AIProviderError, ValueError) as exc:
                last_error = exc
                if ideas:
                    # Des scènes sont déjà là : on rend ce qui a réussi plutôt
                    # que de tout perdre sur un échec en cours de série.
                    logging.warning(f"Scene generation stopped after {len(ideas)} scene(s): {exc}")
                break
            if isinstance(generated_raw, str):
                # Le prompt ne demande qu'une scène ; le séparateur reste
                # toléré si le modèle en met quand même (on garde ses parties).
                ideas.extend(split_generated_scenes(generated_raw, request_data.number_of_ideas))
            elif isinstance(generated_raw, list):
                ideas.extend(str(idea).strip() for idea in generated_raw if str(idea).strip())
            else:
                last_error = ValueError("Format de réponse inattendu du fournisseur IA.")
                break

        if not ideas:
            if isinstance(last_error, AIProviderError):
                raise last_error
            if last_error is not None:
                raise ValueError(str(last_error))
            ideas = ["Erreur lors de la récupération des idées ou format inattendu."]

        return SceneIdeaResponse(ideas=ideas[:request_data.number_of_ideas])

    except AIProviderError as e:
        logging.error(f"AIProviderError in generate_scene_ideas: {e}", exc_info=True)
        raise HTTPException(status_code=e.status_code, detail=str(e))
    except ValueError as ve:
        logging.error(f"ValueError in generate_scene_ideas: {ve}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(ve))
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logging.exception(f"Unexpected error in generate_scene_ideas: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate scene ideas due to an unexpected server error.")
