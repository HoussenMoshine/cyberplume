import asyncio
import logging
from typing import List

from google import genai
from google.genai import errors, types

from ..config import settings
from .ai_adapter import AIAdapter
from .base import (
    AIProviderError,
    GenerationRequest,
    ModelInfo,
    is_retryable,
    normalize_status,
)
from .prompt_builder import build_prompt

logger = logging.getLogger(__name__)


class GeminiAdapter(AIAdapter):
    def __init__(self, api_key: str, model: str = None):
        # google-genai (phase 4) : un client par instance, plus de
        # configuration globale. Timeout HTTP au niveau client (ms),
        # doublé par un asyncio.wait_for dans generate().
        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=settings.ai_timeout_seconds * 1000),
        )
        self.model = model or settings.default_gemini_model
        logger.info(f"GeminiAdapter initialized with model: {self.model}")

    async def list_models(self) -> List[ModelInfo]:
        try:
            pager = await asyncio.wait_for(
                self.client.aio.models.list(), timeout=settings.ai_timeout_seconds
            )
            gemini_models: List[ModelInfo] = []
            async for model_obj in pager:
                if "generateContent" in (model_obj.supported_actions or []):
                    gemini_models.append(
                        {
                            "id": model_obj.name,
                            "name": model_obj.display_name or model_obj.name,
                            "description": model_obj.description or "",
                            "version": model_obj.version or "",
                        }
                    )
        except asyncio.TimeoutError:
            raise AIProviderError(
                "gemini",
                f"Délai dépassé ({settings.ai_timeout_seconds}s) lors de la récupération des modèles Gemini.",
                status_code=504,
                retryable=True,
            )
        except errors.APIError as e:
            status_code = normalize_status(e.code)
            raise AIProviderError(
                "gemini",
                f"Erreur lors de la récupération des modèles Gemini: {e}",
                status_code=status_code,
                retryable=is_retryable(status_code),
            ) from e
        except Exception as e:
            raise AIProviderError(
                "gemini",
                f"Erreur lors de la récupération des modèles Gemini: {e}",
            ) from e

        logger.info(f"Successfully fetched {len(gemini_models)} usable models from Gemini.")
        return gemini_models

    async def generate(self, request: GenerationRequest) -> str:
        built = build_prompt(request)
        final_prompt = built.with_style_prefix()
        logger.info(
            "Generating text with Gemini model: %s for action: %s, style: %s (prompt: %d caractères)",
            self.model,
            request.action or "default",
            built.style_name,
            len(final_prompt),
        )

        # Plus permissif pour les styles explicites (adulte, langage cru, custom).
        threshold = (
            types.HarmBlockThreshold.BLOCK_NONE
            if built.explicit
            else types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
        )
        safety_settings = [
            types.SafetySetting(category=category, threshold=threshold)
            for category in (
                types.HarmCategory.HARM_CATEGORY_HARASSMENT,
                types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
                types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
            )
        ]
        # Budget de réflexion explicite (demandes qui en fixent un) : sans
        # plafond, le modèle « thinking » consomme ~70 % de
        # max_output_tokens en réflexion et la réponse est tronquée en
        # pleine phrase (mesuré le 11/12 : 1148/1200 en réflexion).
        thinking_config = (
            types.ThinkingConfig(thinking_budget=request.thinking_budget)
            if request.thinking_budget is not None
            else None
        )
        config = types.GenerateContentConfig(
            candidate_count=1,
            max_output_tokens=request.max_tokens or 1024,
            temperature=request.temperature if request.temperature is not None else 0.7,
            safety_settings=safety_settings,
            thinking_config=thinking_config,
        )

        try:
            response = await asyncio.wait_for(
                self.client.aio.models.generate_content(
                    model=self.model, contents=final_prompt, config=config
                ),
                timeout=settings.ai_timeout_seconds,
            )
        except asyncio.TimeoutError:
            raise AIProviderError(
                "gemini",
                f"Délai dépassé ({settings.ai_timeout_seconds}s) lors de la génération "
                f"avec le modèle {self.model}.",
                status_code=504,
                retryable=True,
            )
        except errors.APIError as e:
            status_code = normalize_status(e.code)
            raise AIProviderError(
                "gemini",
                f"Erreur de l'API Google avec le modèle {self.model}: {e}",
                status_code=status_code,
                retryable=is_retryable(status_code),
            ) from e
        except Exception as e:
            raise AIProviderError(
                "gemini",
                f"Erreur inattendue lors de la génération avec Gemini ({self.model}): {e}",
            ) from e

        generated_text = response.text or ""
        if generated_text:
            return generated_text

        feedback = response.prompt_feedback
        if feedback and feedback.block_reason:
            block_message = feedback.block_reason_message or "Contenu bloqué par les filtres de sécurité."
            raise AIProviderError(
                "gemini",
                f"Contenu bloqué par les filtres de sécurité: {block_message}",
                status_code=422,
            )
        raise AIProviderError(
            "gemini",
            f"Réponse vide ou inattendue de l'IA (modèle {self.model}).",
            status_code=502,
            retryable=True,
        )
