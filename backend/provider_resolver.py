"""Résolution unique fournisseur -> adaptateur IA.

Point d'entrée commun de tous les appels IA (routeurs, services) :
- un fournisseur natif (gemini, mistral, openrouter) lit sa clé en base
  puis dans les variables d'env (``crud_api_keys.get_decrypted_api_key``) ;
- un fournisseur personnalisé pointe sur sa ligne ``custom_providers``
  (URL de base, clé éventuelle, modèle par défaut).

C'est ici — et non plus dans chaque routeur — que vit le repli
base/env, clé requise ou non, et choix du modèle par défaut.
"""

import logging
from dataclasses import dataclass
from typing import List, Optional

from sqlalchemy.orm import Session

from . import crud_api_keys, crud_custom_providers, schemas
from .ai_services.factory import create_adapter
from .config import Settings, settings as app_settings

logger = logging.getLogger(__name__)

NATIVE_PROVIDER_INFO = {
    "gemini": {"title": "Google Gemini", "description": "Modèle avancé de Google"},
    "mistral": {"title": "Mistral AI", "description": "Modèles open-source performants"},
    "openrouter": {"title": "OpenRouter", "description": "Accès unifié à plusieurs modèles"},
}

_NATIVE_DEFAULT_MODEL_ATTR = {
    "gemini": "default_gemini_model",
    "mistral": "default_mistral_model",
    "openrouter": "default_openrouter_model",
}


class ProviderConfigurationError(ValueError):
    """Fournisseur inconnu ou clé requise absente (statut HTTP suggéré)."""

    def __init__(self, message: str, status_code: int = 404):
        super().__init__(message)
        self.status_code = status_code


@dataclass
class ResolvedProvider:
    provider_id: str
    display_name: str
    kind: str  # "native" ou "openai-compatible"
    api_key: Optional[str]
    base_url: str = ""
    default_model: Optional[str] = None
    requires_api_key: bool = True
    has_key_set: bool = False
    key_source: str = "none"
    is_custom: bool = False

    @property
    def configured(self) -> bool:
        """Utilisable tel quel : clé présente, ou aucune clé requise."""
        return self.has_key_set or not self.requires_api_key


def _native_default_model(provider_id: str, cfg: Settings) -> Optional[str]:
    attr = _NATIVE_DEFAULT_MODEL_ATTR.get(provider_id)
    return getattr(cfg, attr, None) if attr else None


def resolve_provider(
    db: Session,
    provider_id: str,
    settings_fallback: Optional[Settings] = None,
) -> ResolvedProvider:
    """Résout un identifiant de fournisseur sans créer d'adaptateur.

    Lève ``ProviderConfigurationError`` si le fournisseur est inconnu ou
    si une clé est requise mais absente (base et .env pour les natifs).
    """
    cfg = settings_fallback or app_settings
    normalized = crud_custom_providers.normalize_provider_id(provider_id)

    if normalized in crud_api_keys.SUPPORTED_PROVIDERS:
        api_key = crud_api_keys.get_decrypted_api_key(
            db, normalized, settings_fallback=cfg
        )
        if not api_key:
            raise ProviderConfigurationError(
                f"Clé API non configurée pour le fournisseur '{normalized}'. "
                "Configurez-la dans l'onglet Configuration ou dans backend/.env."
            )
        entry = crud_api_keys.get_api_key_entry(db, normalized)
        key_source = (
            "database"
            if entry is not None and entry.encrypted_api_key
            else "env_file"
        )
        return ResolvedProvider(
            provider_id=normalized,
            display_name=NATIVE_PROVIDER_INFO.get(normalized, {}).get("title", normalized),
            kind="native",
            api_key=api_key,
            default_model=_native_default_model(normalized, cfg),
            requires_api_key=True,
            has_key_set=True,
            key_source=key_source,
        )

    entry = crud_custom_providers.get_custom_provider(db, normalized)
    if entry is None:
        known = ", ".join(crud_api_keys.SUPPORTED_PROVIDERS)
        raise ProviderConfigurationError(
            f"Fournisseur inconnu : '{provider_id}'. "
            f"Fournisseurs natifs : {known} ; fournisseurs personnalisés : "
            "onglet Configuration.",
            status_code=400,
        )

    api_key = crud_custom_providers.get_decrypted_custom_key(entry)
    requires = bool(entry.requires_api_key)
    if requires and not api_key:
        raise ProviderConfigurationError(
            f"Clé API non configurée pour le fournisseur '{normalized}' "
            f"({entry.display_name}). Configurez-la dans l'onglet Configuration."
        )
    return ResolvedProvider(
        provider_id=normalized,
        display_name=entry.display_name,
        kind="openai-compatible",
        api_key=api_key,
        base_url=entry.base_url,
        default_model=entry.default_model,
        requires_api_key=requires,
        has_key_set=bool(api_key or entry.encrypted_api_key),
        key_source="database" if entry.encrypted_api_key else "none",
        is_custom=True,
    )


def create_resolved_adapter(
    db: Session,
    provider_id: str,
    model: Optional[str] = None,
    settings_fallback: Optional[Settings] = None,
):
    """Crée l'adaptateur du fournisseur résolu (modèle explicite prioritaire,
    sinon modèle par défaut du fournisseur)."""
    resolved = resolve_provider(db, provider_id, settings_fallback=settings_fallback)
    effective_model = model or resolved.default_model
    logger.info(
        "Provider résolu : %s (%s) via %s, modèle: %s",
        resolved.provider_id,
        resolved.display_name,
        resolved.key_source,
        effective_model or "listing",
    )
    adapter = create_adapter(
        resolved.provider_id,
        resolved.api_key,
        effective_model,
        base_url=resolved.base_url or None,
        display_name=resolved.display_name,
    )
    return adapter, resolved


def list_provider_catalog(
    db: Session, settings_fallback: Optional[Settings] = None
) -> List[schemas.ProviderCatalogEntry]:
    """Catalogue des fournisseurs sélectionnables : natifs puis personnalisés."""
    cfg = settings_fallback or app_settings
    entries: List[schemas.ProviderCatalogEntry] = []
    for provider_id in crud_api_keys.SUPPORTED_PROVIDERS:
        info = NATIVE_PROVIDER_INFO.get(provider_id, {"title": provider_id, "description": ""})
        api_key = crud_api_keys.get_decrypted_api_key(db, provider_id, settings_fallback=cfg)
        entries.append(
            schemas.ProviderCatalogEntry(
                value=provider_id,
                title=info["title"],
                description=info["description"],
                kind="native",
                base_url="",
                has_key_set=bool(api_key),
                requires_api_key=True,
                configured=bool(api_key),
                default_model=_native_default_model(provider_id, cfg),
                is_custom=False,
            )
        )
    for custom in crud_custom_providers.list_custom_providers(db):
        entries.append(
            schemas.ProviderCatalogEntry(
                value=custom.provider_id,
                title=custom.display_name,
                description=custom.base_url,
                kind=custom.kind,
                base_url=custom.base_url,
                has_key_set=custom.has_key_set,
                requires_api_key=custom.requires_api_key,
                configured=custom.has_key_set or not custom.requires_api_key,
                default_model=custom.default_model,
                is_custom=True,
            )
        )
    return entries
