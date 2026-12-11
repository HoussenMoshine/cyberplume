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
        assert login.json() == {"authenticated": True, "guest": False}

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
        session = (await ac.get("/api/auth/session")).json()
        assert session["authenticated"] is True
        assert session["guest"] is False

        logout = await ac.post("/api/auth/logout")
        assert logout.status_code == 200
        assert (await ac.get("/api/auth/session")).json()["authenticated"] is False
        assert (await ac.get("/api/projects")).status_code == 401


@pytest.mark.asyncio
async def test_guest_login_grants_access_without_api_key(override_get_db):
    """Mode invité : aucune clé à fournir, même accès local que la session."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        guest = await ac.post("/api/auth/guest")
        assert guest.status_code == 200
        assert guest.json() == {"authenticated": True, "guest": True}

        set_cookie = guest.headers.get("set-cookie", "")
        assert SESSION_COOKIE in set_cookie
        assert "HttpOnly" in set_cookie

        session = (await ac.get("/api/auth/session")).json()
        assert session["authenticated"] is True
        assert session["guest"] is True
        assert session["guest_enabled"] is True

        # L'invité voit et édite comme une session complète.
        assert (await ac.get("/api/projects")).status_code == 200
        created = await ac.post(
            "/api/projects", json={"title": "Projet invité", "description": ""}
        )
        assert created.status_code == 201

        await ac.post("/api/auth/logout")
        assert (await ac.get("/api/projects")).status_code == 401


@pytest.mark.asyncio
async def test_guest_login_refused_when_disabled(override_get_db, monkeypatch):
    monkeypatch.setattr(settings, "allow_guest_mode", False)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        guest = await ac.post("/api/auth/guest")
        assert guest.status_code == 403
        session = (await ac.get("/api/auth/session")).json()
        assert session["guest_enabled"] is False
        assert (await ac.get("/api/projects")).status_code == 401
