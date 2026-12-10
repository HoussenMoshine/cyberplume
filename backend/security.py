"""Authentification de l'API CyberPlume.

Deux moyens équivalents, pour une application mono-utilisateur locale :

1. l'en-tête ``x-api-key`` (curl, scripts, tests) ;
2. un cookie de session ``HttpOnly`` posé par ``POST /api/auth/login``
   (navigateur).

Le cookie ne contient jamais la clé : c'est un jeton dérivé par HMAC-SHA256
de ``API_KEY``. Il n'est donc ni lisible en clair dans le navigateur ni
réutilisable si la clé change.
"""

import hashlib
import hmac
import logging

from fastapi import Cookie, Header, HTTPException, status

from .config import settings

API_KEY_HEADER = "x-api-key"
SESSION_COOKIE = "cyberplume_session"
SESSION_MAX_AGE = 60 * 60 * 24 * 30  # 30 jours
_SESSION_CONTEXT = b"cyberplume-session-v1"


def _keys_match(provided: str, expected: str) -> bool:
    """Comparaison à temps constant pour ne pas fuiter la clé par timing."""
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


def check_api_key(provided: str | None) -> bool:
    """Vérifie une clé fournie contre ``settings.api_key``."""
    expected = settings.api_key
    if not expected or not provided:
        return False
    return _keys_match(provided, expected)


def create_session_token() -> str:
    """Jeton de session dérivé de la clé API (jamais la clé elle-même)."""
    if not settings.api_key:
        raise RuntimeError("API_KEY non configurée : impossible de créer une session.")
    return hmac.new(
        settings.api_key.encode("utf-8"), _SESSION_CONTEXT, hashlib.sha256
    ).hexdigest()


def verify_session_token(token: str | None) -> bool:
    """Vérifie un jeton de session sans lever d'exception."""
    if not token or not settings.api_key:
        return False
    try:
        expected = create_session_token()
    except RuntimeError:
        return False
    return hmac.compare_digest(token.encode("utf-8"), expected.encode("utf-8"))


async def verify_api_key(
    x_api_key: str | None = Header(
        default=None,
        alias=API_KEY_HEADER,
        description="Clé API de l'application (voir API_KEY dans backend/.env)",
    ),
    session: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> str:
    """Dépendance FastAPI : refuse la requête sans clé ni session valide (401)."""
    if not settings.api_key:
        # Ne jamais laisser passer silencieusement si la configuration est vide.
        logging.error("API_KEY absente de la configuration : requêtes refusées.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API_KEY non configurée côté serveur.",
        )

    if verify_session_token(session):
        return "session"

    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentification requise.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    if not _keys_match(x_api_key, settings.api_key):
        logging.warning("Tentative d'accès avec une clé API invalide.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API invalide.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    return x_api_key
