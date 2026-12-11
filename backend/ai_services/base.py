"""Base commune de la couche IA (phase 4 du plan de refactorisation).

- ``GenerationRequest`` : demande de génération interne, indépendante du
  schéma API (``backend.schemas.GenerationRequest``), que les routeurs et
  services traduisent en celui-ci avant d'appeler un adaptateur.
- ``AIProviderError`` : erreur normalisée des fournisseurs, avec un code
  HTTP suggéré. Sous-classe de ``ValueError`` pour rester compatible avec
  les routeurs existants qui capturent ``ValueError`` ; les points
  d'entrée principaux la capturent en premier et utilisent
  ``status_code``.
- ``ModelInfo`` : forme des modèles décrits par ``list_models()``,
  sérialisée telle quelle par ``GET /api/models/{provider}``.
"""

from dataclasses import dataclass
from typing import List, Optional, TypedDict

from ..schemas import CharacterContext


class ModelInfo(TypedDict, total=False):
    id: str
    name: str
    description: str
    version: str


@dataclass
class GenerationRequest:
    """Demande de génération transmise aux adaptateurs."""

    prompt: str
    action: Optional[str] = None
    style: Optional[str] = None
    characters: Optional[List[str]] = None
    scene_goal: Optional[str] = None
    key_elements: Optional[str] = None
    custom_style_description: Optional[str] = None
    character_context: Optional[List[CharacterContext]] = None
    max_tokens: Optional[int] = None
    # Budget de réflexion/calcul intermédiaire (Gemini uniquement pour
    # l'instant : les autres adaptateurs ignorent ce champ). Sans lui, les
    # modèles « thinking » consomment ~70 % de max_tokens avant d'écrire,
    # ce qui tronque les réponses en pleine phrase.
    thinking_budget: Optional[int] = None
    temperature: Optional[float] = None


class AIProviderError(ValueError):
    """Erreur d'un fournisseur IA, normalisée pour les routeurs."""

    def __init__(
        self,
        provider: str,
        message: str,
        status_code: int = 502,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.provider = provider
        self.message = message
        self.status_code = status_code
        self.retryable = retryable

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.message


def normalize_status(code: Optional[int]) -> int:
    """Traduit un code HTTP fournisseur en code HTTP pour notre API.

    Clé invalide/interdite -> 401 ; quota -> 429 ; modèle absent -> 404 ;
    autres 4xx fournisseurs conservés ; reste -> 502.
    """
    if code in (401, 403):
        return 401
    if code == 429:
        return 429
    if code == 404:
        return 404
    if code is not None and 400 <= code < 500:
        return code
    return 502


def is_retryable(status_code: int) -> bool:
    """Vrai pour les erreurs transitoires (quota, 5xx fournisseur, timeout)."""
    return status_code in (429, 502, 503, 504)
