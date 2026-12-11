"""Idées de scènes : scènes COMPLÈTES (plusieurs paragraphes) et découpage.

Régression couverte : l'ancien routeur demandait « au moins 50 mots » par
idée, plafonnait à 500 tokens, puis découpait la réponse sur les doubles
sauts de ligne — avec une scène demandée, seul le premier paragraphe
(une ligne) survivait.
"""
import pytest

from backend.routers import ideas as ideas_router
from backend.routers.ideas import build_scene_prompt, split_generated_scenes
from backend.schemas import SceneIdeaRequest


# --- Découpage -------------------------------------------------------------

def test_single_scene_keeps_all_paragraphs():
    raw = "Paragraphe un.\n\nParagraphe deux.\n\nParagraphe trois."
    assert split_generated_scenes(raw, 1) == [raw]


def test_multiple_scenes_split_on_separator_keeping_paragraphs():
    raw = "Scène A paragraphe 1.\n\nScène A paragraphe 2.\n=== SCÈNE ===\nScène B paragraphe 1.\n\nScène B paragraphe 2."
    scenes = split_generated_scenes(raw, 2)
    assert scenes == [
        "Scène A paragraphe 1.\n\nScène A paragraphe 2.",
        "Scène B paragraphe 1.\n\nScène B paragraphe 2.",
    ]


def test_empty_response_gives_no_scene():
    assert split_generated_scenes("   \n\n ", 1) == []


def test_no_separator_means_one_scene_even_if_more_requested():
    # Les paragraphes ne sont pas des frontières de scènes : sans séparateur,
    # tout le texte est une scène (une requête = une scène côté routeur).
    raw = "Paragraphe un.\n\nParagraphe deux."
    assert split_generated_scenes(raw, 3) == [raw]


# --- Prompt ----------------------------------------------------------------

def test_prompt_asks_complete_scene_not_one_line_idea():
    request = SceneIdeaRequest(
        ai_provider="gemini",
        genre="Fantasy",
        main_theme="L'exil",
        number_of_ideas=1,
        scene_type="Dialogue",
        involved_characters=["Alice", "Karim"],
    )
    prompt = build_scene_prompt(request)
    assert "plusieurs paragraphes" in prompt
    assert "pas un résumé" in prompt
    assert "350 et 550 mots" in prompt
    assert "Type de scène souhaité: Dialogue" in prompt
    assert "Alice, Karim" in prompt


# --- Endpoint (adaptateur mocké) -------------------------------------------

class _FakeAdapter:
    def __init__(self, canned):
        self.canned = canned
        self.last_request = None
        self.calls = 0

    async def generate(self, request):
        self.calls += 1
        self.last_request = request
        return self.canned


def _install_fake(monkeypatch, canned):
    fake = _FakeAdapter(canned)

    def fake_resolver(db, provider, model=None, settings_fallback=None):
        return fake, None

    monkeypatch.setattr(ideas_router, "create_resolved_adapter", fake_resolver)
    return fake


@pytest.mark.asyncio
async def test_endpoint_returns_full_multi_paragraph_scene(client, monkeypatch):
    canned = (
        "L'aube rougeoyait sur les toits.\n\n"
        "« Tu pars vraiment ? » demanda-t-elle.\n\n"
        "Il hocha la tête sans répondre, puis boucla son sac."
    )
    fake = _install_fake(monkeypatch, canned)

    response = await client.post(
        "/api/ideas/scene/generate",
        json={
            "ai_provider": "gemini",
            "model": "gemini-3.5-flash",
            "genre": "Fantasy",
            "main_theme": "Le départ",
            "number_of_ideas": 1,
            "story_context": "Un royaume au bord de la guerre.",
        },
    )

    assert response.status_code == 200, response.text
    ideas = response.json()["ideas"]
    # Toute la scène, pas seulement le premier paragraphe.
    assert ideas == [canned]
    # Budget par scène relevé : les modèles « thinking » consomment ~70 % du
    # plafond en réflexion (à 1200 il restait 48 tokens pour écrire).
    assert fake.calls == 1
    assert fake.last_request.max_tokens >= 4096


@pytest.mark.asyncio
async def test_endpoint_two_scenes_split_on_separator(client, monkeypatch):
    canned = "Début A.\n\nSuite A.\n=== SCÈNE ===\nDébut B.\n\nSuite B."
    fake = _install_fake(monkeypatch, canned)

    response = await client.post(
        "/api/ideas/scene/generate",
        json={
            "ai_provider": "gemini",
            "model": "gemini-3.5-flash",
            "genre": "Fantasy",
            "main_theme": "Le départ",
            "number_of_ideas": 2,
            "involved_characters": ["Alice"],
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["ideas"] == ["Début A.\n\nSuite A.", "Début B.\n\nSuite B."]
    # Une requête par scène, chacune avec le budget complet.
    assert fake.calls == 2
    assert fake.last_request.max_tokens >= 4096
    assert "Alice" in fake.last_request.prompt
