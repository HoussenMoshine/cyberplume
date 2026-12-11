"""Tests des fournisseurs personnalisés OpenAI-compatibles et du catalogue.

Aucun appel réseau : l'adaptateur est testé sur un transport httpx
mocké, et les endpoints sur l'ASGI avec la base de test.
"""

import asyncio
import json

import httpx
import pytest

from backend.ai_services import openai_compatible_adapter as adapter_module
from backend.ai_services.base import AIProviderError, GenerationRequest
from backend.ai_services.factory import create_adapter
from backend.ai_services.openai_compatible_adapter import OpenAICompatibleAdapter


_REAL_ASYNC_CLIENT = httpx.AsyncClient


def _mock_client(monkeypatch, handler):
    def factory(timeout=None, **kwargs):
        return _REAL_ASYNC_CLIENT(
            transport=httpx.MockTransport(handler), timeout=timeout
        )

    monkeypatch.setattr(adapter_module.httpx, "AsyncClient", factory)
    monkeypatch.setattr(adapter_module, "_RETRY_DELAY_SECONDS", 0)


# --- Adaptateur générique ----------------------------------------------------

def test_list_models_openai_format(monkeypatch):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(
            200,
            json={
                "data": [
                    {"id": "deepseek-chat", "owned_by": "deepseek"},
                    {"id": "deepseek-reasoner"},
                ]
            },
        )

    _mock_client(monkeypatch, handler)
    adapter = OpenAICompatibleAdapter(
        api_key="cle-test", base_url="https://api.deepseek.com/v1/", provider_id="deepseek"
    )
    models = asyncio.run(adapter.list_models())
    assert [m["id"] for m in models] == ["deepseek-chat", "deepseek-reasoner"]
    assert seen["url"] == "https://api.deepseek.com/v1/models"
    assert seen["auth"] == "Bearer cle-test"
    assert adapter.base_url == "https://api.deepseek.com/v1"


def test_list_models_ollama_format_without_key(monkeypatch):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(200, json={"models": [{"name": "qwen3:8b"}]})

    _mock_client(monkeypatch, handler)
    adapter = OpenAICompatibleAdapter(
        base_url="http://127.0.0.1:11434/v1", provider_id="ollama"
    )
    models = asyncio.run(adapter.list_models())
    assert models == [{"id": "qwen3:8b", "name": "qwen3:8b", "description": ""}]
    assert seen["auth"] is None  # serveur local : pas d'en-tête d'auth


def test_generate_success_with_content_parts(monkeypatch):
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": [
                                {"type": "text", "text": "Bonjour "},
                                {"type": "text", "text": "mocké"},
                            ]
                        }
                    }
                ]
            },
        )

    _mock_client(monkeypatch, handler)
    adapter = OpenAICompatibleAdapter(
        api_key="k", model="modele-x", base_url="http://local/v1", provider_id="custom"
    )
    result = asyncio.run(adapter.generate(GenerationRequest(prompt="Dis bonjour")))
    assert result == "Bonjour mocké"
    assert captured["model"] == "modele-x"
    assert captured["messages"][0]["role"] == "user"


def test_generate_401_mapped(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401, json={"error": {"message": "clé invalide"}}
        )

    _mock_client(monkeypatch, handler)
    adapter = OpenAICompatibleAdapter(
        api_key="mauvaise", model="m", base_url="http://local/v1", provider_id="custom"
    )
    with pytest.raises(AIProviderError) as excinfo:
        asyncio.run(adapter.generate(GenerationRequest(prompt="Test")))
    assert excinfo.value.status_code == 401
    assert excinfo.value.provider == "custom"
    assert "clé invalide" in str(excinfo.value)


def test_generate_retries_once_on_429_then_succeeds(monkeypatch):
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, json={"error": {"message": "quota"}})
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "OK après réessai"}}]}
        )

    _mock_client(monkeypatch, handler)
    adapter = OpenAICompatibleAdapter(
        api_key="k", model="m", base_url="http://local/v1", provider_id="custom"
    )
    assert asyncio.run(adapter.generate(GenerationRequest(prompt="Test"))) == "OK après réessai"
    assert calls["n"] == 2


def test_generate_without_model_fails_cleanly():
    adapter = OpenAICompatibleAdapter(base_url="http://local/v1", provider_id="custom")
    with pytest.raises(AIProviderError) as excinfo:
        asyncio.run(adapter.generate(GenerationRequest(prompt="Test")))
    assert excinfo.value.status_code == 400


def test_factory_creates_generic_adapter_with_base_url():
    adapter = create_adapter(
        "mon-gateway", api_key=None, model="m", base_url="http://gw/v1"
    )
    assert isinstance(adapter, OpenAICompatibleAdapter)
    assert adapter.provider_id == "mon-gateway"


def test_factory_unknown_provider_without_base_url_raises():
    with pytest.raises(ValueError):
        create_adapter("inconnu", api_key="k")


# --- CRUD + catalogue + génération bout-en-bout ------------------------------

@pytest.mark.asyncio
async def test_custom_provider_crud_and_catalog(client):
    created = await client.post(
        "/api/custom-providers",
        json={
            "provider_id": "Ollama",
            "display_name": "Ollama (local)",
            "base_url": "http://127.0.0.1:11434/v1/",
            "api_key": "",
            "default_model": "qwen3:8b",
            "requires_api_key": False,
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["provider_id"] == "ollama"  # normalisé en minuscules
    assert body["base_url"] == "http://127.0.0.1:11434/v1"
    assert body["has_key_set"] is False
    assert body["requires_api_key"] is False
    assert "api_key" not in body  # jamais de clé en lecture

    # Doublon -> 409, identifiant natif -> 400, URL invalide -> 400.
    duplicate = await client.post(
        "/api/custom-providers",
        json={
            "provider_id": "ollama",
            "display_name": "Autre",
            "base_url": "http://127.0.0.1:11434/v1",
        },
    )
    assert duplicate.status_code == 409

    native_collision = await client.post(
        "/api/custom-providers",
        json={
            "provider_id": "gemini",
            "display_name": "Faux Gemini",
            "base_url": "https://example.com/v1",
        },
    )
    assert native_collision.status_code == 400

    bad_url = await client.post(
        "/api/custom-providers",
        json={
            "provider_id": "badurl",
            "display_name": "Bad",
            "base_url": "ftp://example.com/v1",
        },
    )
    assert bad_url.status_code == 400

    # Le catalogue expose le natif et le personnalisé (local = configuré).
    catalog = await client.get("/api/providers")
    assert catalog.status_code == 200
    by_value = {e["value"]: e for e in catalog.json()}
    assert by_value["gemini"]["kind"] == "native"
    assert by_value["ollama"]["kind"] == "openai-compatible"
    assert by_value["ollama"]["configured"] is True
    assert by_value["ollama"]["default_model"] == "qwen3:8b"
    assert by_value["ollama"]["is_custom"] is True

    # Mise à jour : la clé vide conserve l'existante (ici : aucune).
    updated = await client.put(
        "/api/custom-providers/ollama",
        json={"default_model": "llama3.1", "api_key": ""},
    )
    assert updated.status_code == 200
    assert updated.json()["default_model"] == "llama3.1"
    assert updated.json()["has_key_set"] is False

    await client.delete("/api/custom-providers/ollama")
    catalog = await client.get("/api/providers")
    assert "ollama" not in {e["value"] for e in catalog.json()}


@pytest.mark.asyncio
async def test_custom_provider_with_key_is_stored_encrypted(client):
    created = await client.post(
        "/api/custom-providers",
        json={
            "provider_id": "deepseek",
            "display_name": "DeepSeek",
            "base_url": "https://api.deepseek.com/v1",
            "api_key": "sk-test-1234",
            "requires_api_key": True,
        },
    )
    assert created.status_code == 201
    assert created.json()["has_key_set"] is True

    catalog = await client.get("/api/providers")
    entry = next(e for e in catalog.json() if e["value"] == "deepseek")
    assert entry["configured"] is True

    # Modification de la clé : remplace, toujours masquée en lecture.
    updated = await client.put(
        "/api/custom-providers/deepseek", json={"api_key": "sk-nouvelle"}
    )
    assert updated.json()["has_key_set"] is True
    assert "sk-" not in updated.text


@pytest.mark.asyncio
async def test_generate_text_via_custom_provider(client, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode("utf-8"))
        assert payload["model"] == "qwen3:8b"  # modèle par défaut du fournisseur
        assert request.headers.get("authorization") is None  # local sans clé
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "Texte mocké local"}}]}
        )

    _mock_client(monkeypatch, handler)

    created = await client.post(
        "/api/custom-providers",
        json={
            "provider_id": "ollama",
            "display_name": "Ollama (local)",
            "base_url": "http://127.0.0.1:11434/v1",
            "default_model": "qwen3:8b",
            "requires_api_key": False,
        },
    )
    assert created.status_code == 201

    response = await client.post(
        "/api/generate/text",
        json={
            "provider": "ollama",
            "model": None,
            "prompt": "Écris une phrase.",
            "action": "continuer",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["generated_text"] == "Texte mocké local"

    # Listing des modèles via le même fournisseur.
    def models_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": [{"id": "qwen3:8b"}]})

    _mock_client(monkeypatch, models_handler)
    listing = await client.get("/api/models/ollama")
    assert listing.status_code == 200
    assert listing.json()["models"] == [
        {"id": "qwen3:8b", "name": "qwen3:8b", "description": ""}
    ]


@pytest.mark.asyncio
async def test_unknown_provider_returns_clear_400(client):
    response = await client.get("/api/models/fournisseur-inconnu")
    assert response.status_code == 400
    assert "inconnu" in response.json()["detail"]


@pytest.mark.asyncio
async def test_custom_endpoints_require_auth(override_get_db):
    from httpx import ASGITransport, AsyncClient

    from backend.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        assert (await ac.get("/api/providers")).status_code == 401
        assert (await ac.get("/api/custom-providers")).status_code == 401
        assert (await ac.post("/api/auth/guest")).status_code == 200
        # L'invité peut gérer ses fournisseurs personnalisés.
        created = await ac.post(
            "/api/custom-providers",
            json={
                "provider_id": "invite-test",
                "display_name": "Invité",
                "base_url": "http://127.0.0.1:1234/v1",
                "requires_api_key": False,
            },
        )
        assert created.status_code == 201
