"""Tests des adaptateurs IA sur SDK mockés (phase 4, migrations SDK).

Aucun appel réseau : les méthodes des clients SDK sont remplacées par
des mocks. Couvre le succès, le mapping d'erreurs fournisseur ->
AIProviderError, le blocage sécurité et le timeout, pour les SDK
google-genai 2.x et mistralai 3.x.
"""

import asyncio
from unittest.mock import AsyncMock

import pytest
from google.genai import errors, types

from backend.ai_services.base import AIProviderError, GenerationRequest
from backend.ai_services.gemini_adapter import GeminiAdapter
from backend.ai_services.mistral_adapter import MistralAdapter
from backend.config import settings


def _gemini_text_response(text: str) -> types.GenerateContentResponse:
    return types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(parts=[types.Part(text=text)], role="model")
            )
        ]
    )


# --- Gemini (google-genai) -------------------------------------------------

def test_gemini_generate_success_mocked():
    adapter = GeminiAdapter("cle-factice")
    adapter.client.aio.models.generate_content = AsyncMock(
        return_value=_gemini_text_response("Bonjour mocké")
    )
    result = asyncio.run(adapter.generate(GenerationRequest(prompt="Dis bonjour")))
    assert result == "Bonjour mocké"


def test_gemini_thinking_budget_forwarded_when_set():
    adapter = GeminiAdapter("cle-factice")
    adapter.client.aio.models.generate_content = AsyncMock(
        return_value=_gemini_text_response("Suite")
    )
    result = asyncio.run(
        adapter.generate(
            GenerationRequest(prompt="Suite.", max_tokens=2500, thinking_budget=1024)
        )
    )
    assert result == "Suite"
    config = adapter.client.aio.models.generate_content.call_args.kwargs["config"]
    assert config.max_output_tokens == 2500
    assert config.thinking_config is not None
    assert config.thinking_config.thinking_budget == 1024


def test_gemini_no_thinking_config_by_default():
    adapter = GeminiAdapter("cle-factice")
    adapter.client.aio.models.generate_content = AsyncMock(
        return_value=_gemini_text_response("Suite")
    )
    asyncio.run(adapter.generate(GenerationRequest(prompt="Suite.")))
    config = adapter.client.aio.models.generate_content.call_args.kwargs["config"]
    assert config.thinking_config is None


def test_gemini_client_error_mapped_to_401():
    adapter = GeminiAdapter("cle-factice")
    adapter.client.aio.models.generate_content = AsyncMock(
        side_effect=errors.ClientError(403, {"error": {"message": "API key invalid"}})
    )
    with pytest.raises(AIProviderError) as excinfo:
        asyncio.run(adapter.generate(GenerationRequest(prompt="Test")))
    assert excinfo.value.status_code == 401
    assert excinfo.value.provider == "gemini"


def test_gemini_blocked_content_mapped_to_422():
    adapter = GeminiAdapter("cle-factice")
    blocked = types.GenerateContentResponse(
        prompt_feedback=types.GenerateContentResponsePromptFeedback(
            block_reason=types.BlockedReason.SAFETY,
            block_reason_message="contenu bloqué",
        )
    )
    adapter.client.aio.models.generate_content = AsyncMock(return_value=blocked)
    with pytest.raises(AIProviderError) as excinfo:
        asyncio.run(adapter.generate(GenerationRequest(prompt="Test")))
    assert excinfo.value.status_code == 422


def test_gemini_timeout_mapped_to_504(monkeypatch):
    adapter = GeminiAdapter("cle-factice")

    async def hang(**kwargs):
        await asyncio.sleep(10)

    adapter.client.aio.models.generate_content = hang
    monkeypatch.setattr(settings, "ai_timeout_seconds", 1)
    with pytest.raises(AIProviderError) as excinfo:
        asyncio.run(adapter.generate(GenerationRequest(prompt="Test")))
    assert excinfo.value.status_code == 504
    assert excinfo.value.retryable is True


def test_gemini_list_models_mocked_filters_generate_content():
    adapter = GeminiAdapter("cle-factice")

    class FakePager:
        def __init__(self, items):
            self._items = iter(items)

        def __aiter__(self):
            return self

        async def __anext__(self):
            try:
                return next(self._items)
            except StopIteration:
                raise StopAsyncIteration

    async def fake_list():
        return FakePager(
            [
                types.Model(
                    name="models/gemini-x",
                    display_name="Gemini X",
                    supported_actions=["generateContent"],
                ),
                types.Model(
                    name="models/embed-y",
                    display_name="Embed Y",
                    supported_actions=["embedContent"],
                ),
            ]
        )

    adapter.client.aio.models.list = fake_list
    models = asyncio.run(adapter.list_models())
    assert [m["id"] for m in models] == ["models/gemini-x"]


# --- Mistral (mistralai 3.x) -------------------------------------------------

def _mistral_fake_response(text: str):
    message = type("Msg", (), {"content": text})()
    choice = type("Choice", (), {"message": message})()
    return type("Resp", (), {"choices": [choice]})()


def test_mistral_generate_success_and_safe_prompt_flag():
    adapter = MistralAdapter("cle-factice")
    captured = {}

    async def fake_complete(**kwargs):
        captured.update(kwargs)
        return _mistral_fake_response(" Réponse mockée ")

    adapter.client.chat.complete_async = fake_complete

    result = asyncio.run(
        adapter.generate(GenerationRequest(prompt="Bonjour", style="adulte"))
    )
    assert result == "Réponse mockée"
    assert captured["safe_prompt"] is False  # style explicite
    assert [m["role"] for m in captured["messages"]] == ["system", "user"]

    asyncio.run(adapter.generate(GenerationRequest(prompt="Bonjour", style="normal")))
    assert captured["safe_prompt"] is True


def test_mistral_empty_choices_mapped_to_502():
    adapter = MistralAdapter("cle-factice")

    async def fake_complete(**kwargs):
        return type("Resp", (), {"choices": []})()

    adapter.client.chat.complete_async = fake_complete
    with pytest.raises(AIProviderError) as excinfo:
        asyncio.run(adapter.generate(GenerationRequest(prompt="Test")))
    assert excinfo.value.status_code == 502
    assert excinfo.value.retryable is True


def test_mistral_http_error_status_mapped():
    adapter = MistralAdapter("cle-factice")

    class FakeHttpError(Exception):
        status_code = 401

    async def fake_complete(**kwargs):
        raise FakeHttpError("clé invalide")

    adapter.client.chat.complete_async = fake_complete
    with pytest.raises(AIProviderError) as excinfo:
        asyncio.run(adapter.generate(GenerationRequest(prompt="Test")))
    assert excinfo.value.status_code == 401
    assert excinfo.value.provider == "mistral"
