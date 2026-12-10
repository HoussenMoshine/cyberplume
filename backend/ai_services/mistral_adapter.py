import asyncio
import logging
from typing import List

from mistralai import Mistral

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


class MistralAdapter(AIAdapter):
    def __init__(self, api_key: str, model: str = None):
        # timeout_ms : le SDK 1.7 l'accepte au constructeur.
        self.client = Mistral(
            api_key=api_key, timeout_ms=settings.ai_timeout_seconds * 1000
        )
        self.model = model or settings.default_mistral_model
        logger.info(f"MistralAdapter initialized with model: {self.model}")

    async def list_models(self) -> List[ModelInfo]:
        try:
            response = await asyncio.to_thread(self.client.models.list)
        except Exception as e:
            status_code = normalize_status(getattr(e, "status_code", None))
            raise AIProviderError(
                "mistral",
                f"Erreur lors de la récupération des modèles Mistral: {e}",
                status_code=status_code,
                retryable=is_retryable(status_code),
            ) from e

        models: List[ModelInfo] = []
        if hasattr(response, "data") and isinstance(response.data, list):
            for model_data in response.data:
                model_id = getattr(model_data, "id", None)
                if model_id:
                    models.append(
                        {
                            "id": model_id,
                            "name": model_id,
                            "description": (
                                f"Propriétaire: {getattr(model_data, 'owned_by', 'N/A')}, "
                                f"Créé: {getattr(model_data, 'created', 'N/A')}"
                            ),
                        }
                    )
                else:
                    logger.warning(f"Skipping model data without id: {model_data}")
        else:
            logger.warning(f"Unexpected response structure from Mistral models.list(): {response}")
        logger.info(f"Successfully fetched {len(models)} models from Mistral.")
        return models

    async def generate(self, request: GenerationRequest) -> str:
        built = build_prompt(request)
        messages = []
        if built.style_instruction:
            messages.append({"role": "system", "content": built.style_instruction})
        messages.append({"role": "user", "content": built.user_prompt})

        api_params = {
            "model": self.model,
            "messages": messages,
            # safe_prompt est valide sur mistralai 1.7 (vérifié par
            # introspection) ; il disparaît dans la migration 3.9, tâche
            # SDK restante de la phase 4. Désactivé pour les styles
            # explicites et le style personnalisé, comme avant.
            "safe_prompt": not built.explicit,
        }
        if request.max_tokens is not None:
            api_params["max_tokens"] = request.max_tokens
        if request.temperature is not None:
            api_params["temperature"] = request.temperature

        logger.info(
            "Calling Mistral API with model %s for action %s, style %s (prompt: %d caractères)",
            self.model,
            request.action or "default",
            built.style_name,
            len(built.user_prompt),
        )
        try:
            chat_response = await self.client.chat.complete_async(**api_params)
        except Exception as e:
            status_code = normalize_status(getattr(e, "status_code", None))
            raise AIProviderError(
                "mistral",
                f"Erreur lors de l'appel à l'API Mistral ({self.model}): {e}",
                status_code=status_code,
                retryable=is_retryable(status_code),
            ) from e

        if chat_response.choices:
            content = chat_response.choices[0].message.content
            return str(content).strip()
        raise AIProviderError(
            "mistral",
            f"Réponse inattendue de l'API Mistral avec le modèle {self.model}: aucun choix.",
            status_code=502,
            retryable=True,
        )
