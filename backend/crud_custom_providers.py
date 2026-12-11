"""CRUD des fournisseurs IA personnalisés (OpenAI-compatibles).

Les fournisseurs natifs (gemini, mistral, openrouter) restent gérés par
``crud_api_keys`` ; ceux-ci vivent dans leur propre table car ils portent
une URL de base et un modèle par défaut en plus de la clé (chiffrée de la
même façon). Aucune clé n'est jamais renvoyée en lecture.
"""

import logging
import re
from typing import List, Optional
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from . import models, schemas
from .crud_api_keys import SUPPORTED_PROVIDERS, decrypt_key, encrypt_key

logger = logging.getLogger(__name__)

_PROVIDER_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,49}$")


class DuplicateProviderError(ValueError):
    """Un fournisseur personnalisé porte déjà cet identifiant (-> 409)."""


def normalize_provider_id(provider_id: str) -> str:
    """Minuscule + nettoyage des espaces, sans autre transformation."""
    return (provider_id or "").strip().lower()


def validate_provider_id(provider_id: str) -> str:
    normalized = normalize_provider_id(provider_id)
    if not _PROVIDER_ID_RE.match(normalized):
        raise ValueError(
            "Identifiant invalide : lettres minuscules, chiffres, '-' et '_' "
            f"(50 caractères max), en commençant par une lettre ou un chiffre. Reçu : {provider_id!r}"
        )
    if normalized in SUPPORTED_PROVIDERS:
        raise ValueError(
            f"Identifiant réservé : '{normalized}' est un fournisseur natif "
            "(configurez sa clé dans la section des fournisseurs natifs)."
        )
    return normalized


def validate_base_url(base_url: str) -> str:
    cleaned = (base_url or "").strip().rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(
            "URL de base invalide : fournissez une URL http(s) complète, "
            f"ex: https://api.deepseek.com/v1. Reçu : {base_url!r}"
        )
    if parsed.username or parsed.password:
        raise ValueError("URL de base invalide : n'incluez pas d'identifiants dans l'URL.")
    return cleaned


def _clean_optional(value: Optional[str]) -> Optional[str]:
    cleaned = (value or "").strip()
    return cleaned or None


def get_custom_provider(db: Session, provider_id: str) -> Optional[models.CustomProvider]:
    return (
        db.query(models.CustomProvider)
        .filter(models.CustomProvider.provider_id == normalize_provider_id(provider_id))
        .first()
    )


def get_decrypted_custom_key(entry: models.CustomProvider) -> Optional[str]:
    if not entry.encrypted_api_key:
        return None
    try:
        return decrypt_key(entry.encrypted_api_key)
    except Exception as e:  # pragma: no cover - clé illisible (Fernet changée...)
        logger.warning(
            "Erreur lors du déchiffrement de la clé pour %s: %s", entry.provider_id, e
        )
        return None


def to_read(entry: models.CustomProvider) -> schemas.CustomProviderRead:
    return schemas.CustomProviderRead(
        id=entry.id,
        provider_id=entry.provider_id,
        display_name=entry.display_name,
        base_url=entry.base_url,
        default_model=entry.default_model,
        requires_api_key=bool(entry.requires_api_key),
        has_key_set=bool(entry.encrypted_api_key),
        is_custom=True,
        kind="openai-compatible",
    )


def list_custom_providers(db: Session) -> List[schemas.CustomProviderRead]:
    entries = (
        db.query(models.CustomProvider)
        .order_by(models.CustomProvider.display_name)
        .all()
    )
    return [to_read(entry) for entry in entries]


def create_custom_provider(
    db: Session, payload: schemas.CustomProviderCreate
) -> schemas.CustomProviderRead:
    provider_id = validate_provider_id(payload.provider_id)
    if get_custom_provider(db, provider_id) is not None:
        raise DuplicateProviderError(
            f"Un fournisseur personnalisé '{provider_id}' existe déjà : "
            "modifiez-le ou choisissez un autre identifiant."
        )
    display_name = (payload.display_name or "").strip()
    if not display_name:
        raise ValueError("Nom affiché requis.")
    api_key = _clean_optional(payload.api_key)
    entry = models.CustomProvider(
        provider_id=provider_id,
        display_name=display_name[:100],
        base_url=validate_base_url(payload.base_url),
        encrypted_api_key=encrypt_key(api_key) if api_key else None,
        default_model=_clean_optional(payload.default_model),
        requires_api_key=bool(payload.requires_api_key),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    logger.info("Fournisseur personnalisé créé : %s (%s)", entry.provider_id, entry.base_url)
    return to_read(entry)


def update_custom_provider(
    db: Session, provider_id: str, payload: schemas.CustomProviderUpdate
) -> Optional[schemas.CustomProviderRead]:
    entry = get_custom_provider(db, provider_id)
    if entry is None:
        return None
    if payload.display_name is not None:
        display_name = payload.display_name.strip()
        if not display_name:
            raise ValueError("Nom affiché requis.")
        entry.display_name = display_name[:100]
    if payload.base_url is not None:
        entry.base_url = validate_base_url(payload.base_url)
    # Clé vide/absente = conserver l'existante (le formulaire ne renvoie
    # jamais la clé déjà enregistrée).
    api_key = _clean_optional(payload.api_key)
    if api_key:
        entry.encrypted_api_key = encrypt_key(api_key)
    if payload.default_model is not None:
        entry.default_model = _clean_optional(payload.default_model)
    if payload.requires_api_key is not None:
        entry.requires_api_key = bool(payload.requires_api_key)
    db.commit()
    db.refresh(entry)
    return to_read(entry)


def delete_custom_provider(db: Session, provider_id: str) -> bool:
    entry = get_custom_provider(db, provider_id)
    if entry is None:
        return False
    db.delete(entry)
    db.commit()
    logger.info("Fournisseur personnalisé supprimé : %s", entry.provider_id)
    return True
