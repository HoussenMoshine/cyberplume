"""Tests d'authentification : clé API, cookie de session, refus anonyme."""

import pytest
from httpx import ASGITransport, AsyncClient

from backend.config import settings
from backend.main import app
from backend.security import SESSION_COOKIE


@pytest.mark.asyncio
async def test_projects_without_credentials_returns_401(override_get_db):
    """Sans en-tête ni cookie, l'API refuse la requête."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/projects")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_projects_with_bad_key_returns_401(override_get_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/projects", headers={"x-api-key": "mauvaise-cle"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_sets_http_only_cookie_and_grants_access(override_get_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login = await ac.post("/api/auth/login", json={"api_key": settings.api_key})
        assert login.status_code == 200
        assert login.json() == {"authenticated": True}

        set_cookie = login.headers.get("set-cookie", "")
        assert SESSION_COOKIE in set_cookie
        assert "HttpOnly" in set_cookie
        assert "SameSite=strict" in set_cookie.replace("samesite", "SameSite")

        # Le cookie est conservé par le client : plus besoin d'en-tête.
        response = await ac.get("/api/projects")
        assert response.status_code == 200


@pytest.mark.asyncio
async def test_login_with_bad_key_returns_401(override_get_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/auth/login", json={"api_key": "mauvaise-cle"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_clears_session(override_get_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/api/auth/login", json={"api_key": settings.api_key})
        assert (await ac.get("/api/auth/session")).json() == {"authenticated": True}

        logout = await ac.post("/api/auth/logout")
        assert logout.status_code == 200
        assert (await ac.get("/api/auth/session")).json() == {"authenticated": False}
        assert (await ac.get("/api/projects")).status_code == 401
