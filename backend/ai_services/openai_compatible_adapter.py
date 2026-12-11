"""Adaptateur générique OpenAI-compatible (fournisseurs personnalisés).

Couvre toute API exposant ``GET /models`` et ``POST /chat/completions``
au format OpenAI : OpenAI lui-même, DeepSeek, Groq, Together, xAI, les
gateways internes, et les serveurs locaux (Ollama, LM Studio, vLLM).
C'est l'équivalent, côté CyberPlume, du package
``openai-compatible`` d'OpenCode : l'utilisateur fournit un identifiant,
un nom, une URL de base et éventuellement une clé ; aucun modèle n'est
codé en dur ici (le modèle vient de la sélection ou du défaut configuré
sur le fournisseur personnalisé).

La clé est optionnelle : les serveurs locaux n'en demandent souvent pas.
"""

import asyncio
import logging
from typing import List, Optional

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

# Un réessai après une erreur transitoire (429, 5xx, timeout), comme OpenRouter.
_MAX_ATTEMPTS = 2
_RETRY_DELAY_SECONDS = 1.5


def _error_message(response: httpx.Response) -> str:
    """Extrait le message d'erreur structuré (format OpenAI), si présent."""
    try:
        data = response.json()
        error = data.get("error") if isinstance(data, dict) else None
        if isinstance(error, dict) and error.get("message"):
            return str(error["message"])
        if isinstance(error, str) and error:
            return error
        if isinstance(data, dict) and data.get("message"):
            return str(data["message"])
    except Exception:
        pass
    return response.text or f"HTTP {response.status_code}"


def _extract_content(payload) -> Optional[str]:
    """Extrait le texte d'une réponse chat/completions.

    Le contenu arrive le plus souvent en chaîne ; certains fournisseurs
    compatibles renvoient une liste de parties (``{"type": "text", ...}``).
    """
    choices = payload.get("choices") if isinstance(payload, dict) else None
    if not choices:
        return None
    message = choices[0].get("message") or {}
    # Certains fournisseurs mettent le texte directement sur le choix.
    content = message.get("content", choices[0].get("text"))
    if isinstance(content, str):
        return content or None
    if isinstance(content, list):
        parts = [
            str(part.get("text", ""))
            for part in content
            if isinstance(part, dict) and part.get("text")
        ]
        text = "".join(parts).strip()
        return text or None
    return None


class OpenAICompatibleAdapter(AIAdapter):
    """Adaptateur pour un fournisseur personnalisé OpenAI-compatible."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: str = "",
        provider_id: str = "custom",
        display_name: Optional[str] = None,
    ):
        self.api_key = (api_key or "").strip() or None
        self.base_url = (base_url or "").rstrip("/")
        self.provider_id = provider_id
        self.display_name = display_name or provider_id
        # Aucun défaut codé en dur : None = pas de modèle choisi (le
        # résolveur passe le défaut configuré sur le fournisseur).
        self.model = model or None
        logger.info(
            "OpenAICompatibleAdapter initialized for provider: %s (base_url: %s, model: %s)",
            self.provider_id,
            self.base_url,
            self.model,
        )

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _label(self) -> str:
        return self.display_name or self.provider_id

    async def list_models(self) -> List[ModelInfo]:
        try:
            async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
                response = await client.get(
                    f"{self.base_url}/models", headers=self._headers()
                )
                response.raise_for_status()
        except httpx.TimeoutException as e:
            raise AIProviderError(
                self.provider_id,
                f"Délai dépassé lors de la récupération des modèles {self._label()}.",
                status_code=504,
                retryable=True,
            ) from e
        except httpx.HTTPStatusError as e:
            status = normalize_status(e.response.status_code)
            raise AIProviderError(
                self.provider_id,
                f"Erreur lors de la récupération des modèles {self._label()}: {_error_message(e.response)}",
                status_code=status,
                retryable=is_retryable(status),
            ) from e
        except Exception as e:
            raise AIProviderError(
                self.provider_id,
                f"Erreur lors de la récupération des modèles {self._label()}: {e}",
            ) from e

        data = response.json()
        # Format OpenAI : {"data": [...]} ; Ollama natif : {"models": [...]}.
        raw_models = []
        if isinstance(data, dict):
            if isinstance(data.get("data"), list):
                raw_models = data["data"]
            elif isinstance(data.get("models"), list):
                raw_models = data["models"]
        models: List[ModelInfo] = []
        for model_data in raw_models:
            if isinstance(model_data, str):
                model_id = model_data
                name = model_data
                detail = ""
            elif isinstance(model_data, dict):
                model_id = model_data.get("id") or model_data.get("name")
                if not model_id:
                    continue
                name = model_data.get("name") or model_id
                detail = str(model_data.get("owned_by") or "")
            else:
                continue
            models.append(
                {"id": str(model_id), "name": str(name), "description": detail}
            )
        logger.info(
            "Successfully fetched %d models from %s.", len(models), self.provider_id
        )
        return models

    async def generate(self, request: GenerationRequest) -> str:
        if not self.base_url:
            raise AIProviderError(
                self.provider_id,
                f"URL de base non configurée pour le fournisseur {self._label()}.",
                status_code=400,
            )
        if not self.model:
            raise AIProviderError(
                self.provider_id,
                f"Aucun modèle sélectionné pour {self._label()} : choisissez un "
                "modèle dans le listing ou définissez un modèle par défaut "
                "dans la configuration du fournisseur.",
                status_code=400,
            )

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
            "Generating text with %s model: %s for action: %s, style: %s (prompt: %d caractères)",
            self.provider_id,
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
                    self.provider_id,
                    f"Délai dépassé ({settings.ai_timeout_seconds}s) lors de la génération "
                    f"avec {self._label()} ({self.model}).",
                    status_code=504,
                    retryable=True,
                ) from e
            except httpx.HTTPError as e:
                # Erreur de transport (connexion refusée, DNS, serveur local
                # éteint...) : transitoire, un réessai puis 502.
                last_transient_error = e
                if attempt < _MAX_ATTEMPTS:
                    await asyncio.sleep(_RETRY_DELAY_SECONDS)
                    continue
                raise AIProviderError(
                    self.provider_id,
                    f"Impossible de joindre {self._label()} ({self.base_url}) : {e}",
                    status_code=502,
                    retryable=True,
                ) from e

            if response.status_code == 429 or response.status_code >= 500:
                status_code = normalize_status(response.status_code)
                if attempt < _MAX_ATTEMPTS:
                    await asyncio.sleep(_RETRY_DELAY_SECONDS)
                    continue
                raise AIProviderError(
                    self.provider_id,
                    f"Erreur {self._label()} avec le modèle {self.model} après réessai: {_error_message(response)}",
                    status_code=status_code,
                    retryable=True,
                )

            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                status_code = normalize_status(e.response.status_code)
                raise AIProviderError(
                    self.provider_id,
                    f"Erreur lors de la génération avec {self._label()} ({self.model}): {_error_message(e.response)}",
                    status_code=status_code,
                    retryable=is_retryable(status_code),
                ) from e

            content = _extract_content(response.json())
            if content:
                return str(content)
            raise AIProviderError(
                self.provider_id,
                f"Réponse inattendue de l'API {self._label()} avec le modèle {self.model}.",
                status_code=502,
                retryable=True,
            )

        # Inaccessible : la boucle lève toujours au dernier essai. Garde-fou.
        raise AIProviderError(
            self.provider_id,
            f"Erreur inattendue lors de la génération avec {self._label()} ({self.model}): {last_transient_error}",
        )
