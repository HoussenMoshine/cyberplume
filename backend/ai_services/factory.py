from typing import Optional

from .gemini_adapter import GeminiAdapter
from .mistral_adapter import MistralAdapter
from .openai_compatible_adapter import OpenAICompatibleAdapter
from .openrouter_adapter import OpenRouterAdapter


def create_adapter(
    provider: str,
    api_key: Optional[str] = None,
    model: str = None,
    *,
    base_url: Optional[str] = None,
    display_name: Optional[str] = None,
):
    """
    Crée et retourne l'adaptateur approprié selon le provider.

    Les fournisseurs natifs ont leur adaptateur dédié. Tout autre
    identifiant devient un fournisseur OpenAI-compatible générique dès
    qu'une ``base_url`` est fournie (fournisseurs personnalisés, résolus
    en base par ``backend.provider_resolver``).
    """
    provider_id = (provider or "").strip().lower()
    adapters = {
        "mistral": lambda: MistralAdapter(api_key, model),
        "gemini": lambda: GeminiAdapter(api_key, model),
        "openrouter": lambda: OpenRouterAdapter(api_key, model),
    }

    if provider_id in adapters:
        return adapters[provider_id]()

    if base_url:
        return OpenAICompatibleAdapter(
            api_key=api_key,
            model=model,
            base_url=base_url,
            provider_id=provider_id or "custom",
            display_name=display_name,
        )

    raise ValueError(f"Provider {provider} non supporté")
