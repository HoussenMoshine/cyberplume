"""Authentification par session pour le navigateur.

Le frontend n'embarque plus la clé API : l'utilisateur la saisit une fois sur
la page de connexion, le serveur pose un cookie ``HttpOnly`` signé, et toutes
les requêtes suivantes sont authentifiées par ce cookie.

Ces routes sont publiques par nature (on ne peut pas exiger une session pour
se connecter) ; elles ne révèlent rien d'autre que « la clé est-elle bonne ».
"""

import logging

from fastapi import APIRouter, Cookie, HTTPException, Response, status
from pydantic import BaseModel

from ..config import settings
from ..security import (
    SESSION_COOKIE,
    SESSION_MAX_AGE,
    check_api_key,
    create_session_token,
    verify_session_token,
)

router = APIRouter(prefix="/auth", tags=["Authentification"])


class LoginRequest(BaseModel):
    api_key: str


@router.post("/login")
async def login(payload: LoginRequest, response: Response):
    """Valide la clé API et pose le cookie de session."""
    if not settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API_KEY non configurée côté serveur.",
        )
    if not check_api_key(payload.api_key):
        logging.warning("Échec de connexion : clé API invalide.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API invalide.",
        )

    response.set_cookie(
        key=SESSION_COOKIE,
        value=create_session_token(),
        max_age=SESSION_MAX_AGE,
        httponly=True,
        samesite="strict",
        secure=settings.cookie_secure,  # True uniquement derrière HTTPS (CYBERPLUME_COOKIE_SECURE).
        path="/",
    )
    return {"authenticated": True}


@router.post("/logout")
async def logout(response: Response):
    """Efface le cookie de session."""
    response.delete_cookie(
        key=SESSION_COOKIE, path="/", samesite="strict", secure=settings.cookie_secure
    )
    return {"authenticated": False}


@router.get("/session")
async def session(
    cyberplume_session: str | None = Cookie(default=None, alias=SESSION_COOKIE)
):
    """Indique si la requête porte une session valide (jamais 401)."""
    return {"authenticated": verify_session_token(cyberplume_session)}
