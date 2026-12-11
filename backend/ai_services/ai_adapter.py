"""Contrat commun des adaptateurs de fournisseurs IA.

La construction du prompt est centralisée dans ``prompt_builder`` et les
erreurs sont normalisées en ``AIProviderError`` (voir ``base``) : les
adaptateurs ne font qu'appeler leur SDK/API et traduire le résultat.
"""

from abc import ABC, abstractmethod
from typing import List

from .base import GenerationRequest, ModelInfo


class AIAdapter(ABC):
    """Classe de base abstraite pour tous les adaptateurs d'IA."""

    @abstractmethod
    async def generate(self, request: GenerationRequest) -> str:
        """Génère du texte pour la demande donnée.

        Lève ``AIProviderError`` en cas d'échec du fournisseur (clé
        invalide, quota, timeout, réponse vide...) — ne jamais renvoyer
        une chaîne d'erreur comme résultat.
        """
        pass

    @abstractmethod
    async def list_models(self) -> List[ModelInfo]:
        """Retourne les modèles disponibles chez le fournisseur.

        Asynchrone : la recherche ne doit pas bloquer la boucle
        d'événements. Lève ``AIProviderError`` en cas d'échec.
        """
        pass

    @staticmethod
    def get_providers() -> list[str]:
        """Fournisseurs natifs. Les fournisseurs personnalisés
        (OpenAI-compatibles, en base) s'y ajoutent via
        ``backend.provider_resolver.list_provider_catalog``."""
        return ["mistral", "gemini", "openrouter"]
