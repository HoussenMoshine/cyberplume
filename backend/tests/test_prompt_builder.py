"""Tests unitaires de la couche IA (phase 4) : prompt_builder et base.

Aucun appel réseau : seules les fonctions pures et l'initialisation des
adaptateurs (aucun appel API) sont exercées.
"""

import pytest

from backend.ai_services.base import (
    AIProviderError,
    GenerationRequest,
    is_retryable,
    normalize_status,
)
from backend.ai_services.prompt_builder import build_prompt
from backend.config import settings
from backend.schemas import CharacterContext


def _char(name="Alice"):
    return CharacterContext(name=name, description="Modeste", backstory="Un passé.")


# --- Style ---------------------------------------------------------------

def test_custom_style_has_priority_over_standard_style():
    built = build_prompt(
        GenerationRequest(
            prompt="Texte",
            action="reformuler",
            style="formel",
            custom_style_description="ton sec et bref",
        )
    )
    assert built.style_name == "custom"
    assert "ton sec et bref" in built.style_instruction
    assert built.explicit is True


def test_standard_style_applied():
    built = build_prompt(GenerationRequest(prompt="Texte", style="creatif"))
    assert built.style_name == "creatif"
    assert built.style_instruction.startswith("Adopte un style")
    assert built.with_style_prefix().startswith(built.style_instruction)
    assert built.explicit is False


def test_normal_and_unknown_styles_apply_nothing():
    for style in (None, "normal", "inexistant"):
        built = build_prompt(GenerationRequest(prompt="Texte", style=style))
        assert built.style_name == "normal"
        assert built.style_instruction == ""
        assert built.with_style_prefix() == built.user_prompt


def test_explicit_styles_are_marked_explicit():
    for style in ("adulte", "langage_cru"):
        built = build_prompt(GenerationRequest(prompt="Texte", style=style))
        assert built.explicit is True


# --- Contexte personnage ---------------------------------------------------

def test_character_context_injected_for_continuer():
    built = build_prompt(
        GenerationRequest(
            prompt="Il entra.", action="continuer", character_context=[_char()]
        )
    )
    assert "Contexte des personnages pertinents" in built.user_prompt
    assert "- Nom: Alice" in built.user_prompt
    assert "Modeste" in built.user_prompt


def test_character_context_not_injected_for_generer_personnage():
    built = build_prompt(
        GenerationRequest(
            prompt="Prompt du routeur",
            action="generer_personnage",
            character_context=[_char()],
        )
    )
    assert built.user_prompt == "Prompt du routeur"


# --- Actions ---------------------------------------------------------------

def test_continuer_prompt_asks_one_or_two_complete_paragraphs():
    built = build_prompt(
        GenerationRequest(prompt="Il entra dans l'auberge.", action="continuer")
    )
    assert "200 à 300 mots" in built.user_prompt
    assert "1 ou 2 paragraphes" in built.user_prompt
    assert "phrase complète" in built.user_prompt


def test_developper_prompt_bounded_to_one_or_two_paragraphs():
    built = build_prompt(
        GenerationRequest(prompt="Elle était fatiguée.", action="développer")
    )
    assert "150 à 300 mots" in built.user_prompt
    assert "1 ou 2 paragraphes" in built.user_prompt
    assert "phrase complète" in built.user_prompt


def test_generation_budget_for_editor_actions():
    from backend.main import generation_budget_for_action

    assert generation_budget_for_action("continuer") == {
        "max_tokens": 2500,
        "thinking_budget": 1024,
    }
    assert generation_budget_for_action("développer") == {
        "max_tokens": 2500,
        "thinking_budget": 1024,
    }
    # Les autres actions gardent les défauts des adaptateurs.
    assert generation_budget_for_action("reformuler") == {}
    assert generation_budget_for_action(None) == {}


def test_generer_scene_canonical_prompt():
    built = build_prompt(
        GenerationRequest(
            prompt="Un grenier poussiéreux.",
            action="generer_scene",
            characters=["Alice", "Karim"],
            scene_goal="Découvrir la vérité",
            key_elements="une clé en laiton",
        )
    )
    assert "point de vue de Alice" in built.user_prompt
    assert "Karim" in built.user_prompt
    assert "Découvrir la vérité" in built.user_prompt
    assert "une clé en laiton" in built.user_prompt
    assert "Un grenier poussiéreux." in built.user_prompt


def test_generer_idees_scene_passthrough():
    built = build_prompt(
        GenerationRequest(prompt="Prompt détaillé du routeur.", action="generer_idees_scene")
    )
    assert built.user_prompt == "Prompt détaillé du routeur."


def test_empty_prompt_rejected_except_scene_with_context():
    with pytest.raises(ValueError):
        build_prompt(GenerationRequest(prompt="   ", action="continuer"))
    with pytest.raises(ValueError):
        build_prompt(GenerationRequest(prompt="", action="generer_scene"))
    built = build_prompt(
        GenerationRequest(prompt="", action="generer_scene", characters=["Alice"])
    )
    assert "Alice" in built.user_prompt


# --- Erreurs normalisées -----------------------------------------------------

def test_ai_provider_error_semantics():
    err = AIProviderError("mistral", "Quota dépassé", status_code=429, retryable=True)
    assert isinstance(err, ValueError)  # compat avec les routeurs existants
    assert err.provider == "mistral"
    assert err.status_code == 429
    assert err.retryable is True
    assert str(err) == "Quota dépassé"


@pytest.mark.parametrize(
    "code,expected",
    [(401, 401), (403, 401), (429, 429), (404, 404), (400, 400), (500, 502), (None, 502)],
)
def test_normalize_status(code, expected):
    assert normalize_status(code) == expected


@pytest.mark.parametrize("status_code,expected", [(429, True), (503, True), (504, True), (401, False), (422, False)])
def test_is_retryable(status_code, expected):
    assert is_retryable(status_code) is expected


# --- Modèles par défaut : plus rien de codé en dur dans les adaptateurs ------

def test_adapter_default_models_come_from_settings():
    from backend.ai_services.gemini_adapter import GeminiAdapter
    from backend.ai_services.mistral_adapter import MistralAdapter
    from backend.ai_services.openrouter_adapter import OpenRouterAdapter

    assert GeminiAdapter("clé factice").model == settings.default_gemini_model
    assert MistralAdapter("clé factice").model == settings.default_mistral_model
    assert OpenRouterAdapter("clé factice").model == settings.default_openrouter_model


def test_adapter_explicit_model_respected():
    from backend.ai_services.openrouter_adapter import OpenRouterAdapter

    adapter = OpenRouterAdapter("clé factice", model="fournisseur/modèle-x")
    assert adapter.model == "fournisseur/modèle-x"
