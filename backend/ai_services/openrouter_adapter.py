import asyncio
import logging
from typing import List

import httpx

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

OPENROUTER_HEADERS = {
    "HTTP-Referer": "https://github.com/HoussenMoshine/cyberplume",
    "X-Title": "CyberPlume",
}

# Un réessai après une erreur transitoire (429, 5xx, timeout).
_MAX_ATTEMPTS = 2
_RETRY_DELAY_SECONDS = 1.5


def _error_message(response: httpx.Response) -> str:
    """Extrait le message d'erreur structuré d'OpenRouter, si présent."""
    try:
        data = response.json()
        message = data.get("error", {}).get("message")
        if message:
            return str(message)
    except Exception:
        pass
    return response.text or f"HTTP {response.status_code}"


class OpenRouterAdapter(AIAdapter):
    def __init__(self, api_key: str, model: str = None):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = model or settings.default_openrouter_model
        logger.info(f"OpenRouterAdapter initialized with model: {self.model}")

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            **OPENROUTER_HEADERS,
        }

    async def list_models(self) -> List[ModelInfo]:
        try:
            async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
                response = await client.get(
                    f"{self.base_url}/models", headers=self._headers()
                )
                response.raise_for_status()
        except httpx.TimeoutException as e:
            raise AIProviderError(
                "openrouter",
                f"Délai dépassé lors de la récupération des modèles OpenRouter.",
                status_code=504,
                retryable=True,
            ) from e
        except httpx.HTTPStatusError as e:
            status_code = normalize_status(e.response.status_code)
            raise AIProviderError(
                "openrouter",
                f"Erreur lors de la récupération des modèles OpenRouter: {_error_message(e.response)}",
                status_code=status_code,
                retryable=is_retryable(status_code),
            ) from e
        except Exception as e:
            raise AIProviderError(
                "openrouter",
                f"Erreur lors de la récupération des modèles OpenRouter: {e}",
            ) from e

        data = response.json()
        models: List[ModelInfo] = []
        if isinstance(data.get("data"), list):
            for model_data in data["data"]:
                model_id = model_data.get("id")
                if not model_id:
                    continue
                description_parts = []
                context = model_data.get("context_length", "N/A")
                if context != "N/A":
                    description_parts.append(f"Context: {context}")
                pricing = model_data.get("pricing", {})
                if pricing.get("prompt", "N/A") != "N/A" or pricing.get("completion", "N/A") != "N/A":
                    description_parts.append(
                        f"Price(prompt/completion): ${pricing.get('prompt', 'N/A')}/${pricing.get('completion', 'N/A')} per MTok"
                    )
                models.append(
                    {
                        "id": model_id,
                        "name": model_data.get("name", model_id),
                        "description": ", ".join(description_parts) if description_parts else "No details available",
                    }
                )
        else:
            logger.warning(f"Unexpected response structure from OpenRouter API models: {data}")
        logger.info(f"Successfully fetched {len(models)} models from OpenRouter.")
        return models

    async def generate(self, request: GenerationRequest) -> str:
        built = build_prompt(request)
        final_prompt = built.with_style_prefix()
        data = {
            "model": self.model,
            "messages": [{"role": "user", "content": final_prompt}],
        }
        if request.temperature is not None:
            data["temperature"] = request.temperature
        if request.max_tokens is not None:
            data["max_tokens"] = request.max_tokens

        logger.info(
            "Generating text with OpenRouter model: %s for action: %s, style: %s (prompt: %d caractères)",
            self.model,
            request.action or "default",
            built.style_name,
            len(final_prompt),
        )

        last_transient_error: Exception | None = None
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
                    response = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers=self._headers(),
                        json=data,
                    )
            except httpx.TimeoutException as e:
                last_transient_error = e
                if attempt < _MAX_ATTEMPTS:
                    await asyncio.sleep(_RETRY_DELAY_SECONDS)
                    continue
                raise AIProviderError(
                    "openrouter",
                    f"Délai dépassé ({settings.ai_timeout_seconds}s) lors de la génération "
                    f"avec OpenRouter ({self.model}).",
                    status_code=504,
                    retryable=True,
                ) from e

            if response.status_code == 429 or response.status_code >= 500:
                status_code = normalize_status(response.status_code)
                if attempt < _MAX_ATTEMPTS:
                    await asyncio.sleep(_RETRY_DELAY_SECONDS)
                    continue
                raise AIProviderError(
                    "openrouter",
                    f"Erreur OpenRouter avec le modèle {self.model} après réessai: {_error_message(response)}",
                    status_code=status_code,
                    retryable=True,
                )

            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                status_code = normalize_status(e.response.status_code)
                raise AIProviderError(
                    "openrouter",
                    f"Erreur lors de la génération avec OpenRouter ({self.model}): {_error_message(e.response)}",
                    status_code=status_code,
                    retryable=is_retryable(status_code),
                ) from e

            result = response.json()
            choices = result.get("choices") or []
            content = choices[0].get("message", {}).get("content") if choices else None
            if content:
                return str(content)
            raise AIProviderError(
                "openrouter",
                f"Réponse inattendue de l'API OpenRouter avec le modèle {self.model}.",
                status_code=502,
                retryable=True,
            )

        # Inaccessible : la boucle lève toujours au dernier essai. Garde-fou.
        raise AIProviderError(
            "openrouter",
            f"Erreur inattendue lors de la génération avec OpenRouter ({self.model}): {last_transient_error}",
        )
