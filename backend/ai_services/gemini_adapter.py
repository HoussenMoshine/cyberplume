import asyncio
import logging
from typing import List

import google.generativeai as genai
from google.api_core.exceptions import GoogleAPIError
from google.generativeai.types import (
    GenerationConfig,
    HarmBlockThreshold,
    HarmCategory,
)

from ..config import settings
from .ai_adapter import AIAdapter
from .base import (
    AIProviderError,
    GenerationRequest,
    ModelInfo,
    is_retryable,
    normalize_status,
)
from .prompt_builder import EXPLICIT_STYLES, build_prompt

logger = logging.getLogger(__name__)


class GeminiAdapter(AIAdapter):
    def __init__(self, api_key: str, model: str = None):
        # SDK google-generativeai 0.8.x : configuration globale, pas de
        # client par instance. La migration vers google-genai (client par
        # instance) est la tâche SDK restante de la phase 4.
        genai.configure(api_key=api_key)
        self.model = model or settings.default_gemini_model
        logger.info(f"GeminiAdapter initialized with model: {self.model}")

    async def list_models(self) -> List[ModelInfo]:
        try:
            return await asyncio.to_thread(self._list_models_sync)
        except Exception as e:
            code = getattr(e, "code", None)
            raise AIProviderError(
                "gemini",
                f"Erreur lors de la récupération des modèles Gemini: {e}",
                status_code=normalize_status(code),
                retryable=is_retryable(normalize_status(code)),
            ) from e

    def _list_models_sync(self) -> List[ModelInfo]:
        models = genai.list_models()
        gemini_models: List[ModelInfo] = []
        for model_obj in models:
            if "generateContent" in model_obj.supported_generation_methods:
                gemini_models.append(
                    {
                        "id": model_obj.name,
                        "name": model_obj.display_name,
                        "description": model_obj.description,
                        "version": model_obj.version,
                    }
                )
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

        generation_config = GenerationConfig(
            candidate_count=1,
            max_output_tokens=request.max_tokens or 1024,
            temperature=request.temperature if request.temperature is not None else 0.7,
        )
        # Plus permissif pour les styles explicites (adulte, langage cru, custom).
        threshold = (
            HarmBlockThreshold.BLOCK_NONE
            if built.explicit
            else HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
        )
        safety_settings = {
            HarmCategory.HARM_CATEGORY_HARASSMENT: threshold,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: threshold,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: threshold,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: threshold,
        }

        try:
            model_instance = genai.GenerativeModel(
                model_name=self.model,
                generation_config=generation_config,
                safety_settings=safety_settings,
            )
            response = await asyncio.wait_for(
                model_instance.generate_content_async(final_prompt),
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
        except GoogleAPIError as e:
            code = getattr(e, "code", None)
            status_code = normalize_status(code)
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

        generated_text = ""
        if response.parts:
            generated_text = "".join(
                part.text for part in response.parts if hasattr(part, "text")
            )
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
