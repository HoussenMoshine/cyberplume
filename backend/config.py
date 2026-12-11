import logging
import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from typing import Optional
from cryptography.fernet import Fernet

# Déterminer le répertoire du fichier config.py
CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
# Construire le chemin vers le fichier .env dans le même répertoire
ENV_FILE_PATH = os.path.join(CONFIG_DIR, '.env')

class Settings(BaseSettings):
    api_key: str = Field(..., validation_alias="API_KEY")
    debug: bool = True
    mistral_api_key: Optional[str] = Field(None, validation_alias="MISTRAL_API_KEY")
    gemini_api_key: Optional[str] = Field(None, validation_alias="GEMINI_API_KEY")
    openrouter_api_key: Optional[str] = Field(None, validation_alias="OPENROUTER_API_KEY")
    # Tokens PAR SCÈNE générée (une requête par scène dans le routeur).
    # Mesuré le 11/12 sur gemini-3.5-flash : les modèles « thinking »
    # consomment ~70 % du budget en réflexion (à 1200 : 1148 de réflexion,
    # 48 tokens d'écriture, texte tronqué en pleine phrase) — il faut un
    # plafond large pour obtenir une scène complète de ~500 mots.
    default_max_tokens_scene_ideas: int = Field(default=4096, validation_alias="DEFAULT_MAX_TOKENS_SCENE_IDEAS")
    cyberplume_fernet_key: Optional[str] = Field(None, validation_alias="CYBERPLUME_FERNET_KEY")
    # Cookie de session : Secure uniquement derrière HTTPS (défaut : HTTP local).
    cookie_secure: bool = Field(default=False, validation_alias="CYBERPLUME_COOKIE_SECURE")
    # Mode invité : accès local sans saisir la clé API de l'application
    # (bouton « Continuer en invité »). Défaut true pour l'usage local
    # mono-utilisateur ; false pour exiger la connexion par clé API.
    allow_guest_mode: bool = Field(default=True, validation_alias="CYBERPLUME_ALLOW_GUEST")
    # Timeout (secondes) appliqué aux appels des fournisseurs IA.
    ai_timeout_seconds: int = Field(default=90, validation_alias="AI_TIMEOUT_SECONDS")
    # Modèles de repli si l'interface n'en sélectionne aucun. La source de vérité
    # reste le listing GET /api/models/{provider} ; ces valeurs ne sont là que
    # pour les appels programmatiques sans modèle explicite. Surchargeables par env.
    default_gemini_model: str = Field(default="gemini-3.5-flash", validation_alias="DEFAULT_GEMINI_MODEL")
    default_mistral_model: str = Field(default="mistral-small-latest", validation_alias="DEFAULT_MISTRAL_MODEL")
    default_openrouter_model: str = Field(default="openai/gpt-4o-mini", validation_alias="DEFAULT_OPENROUTER_MODEL")

    @field_validator('cyberplume_fernet_key', mode='before')
    @classmethod
    def check_fernet_key(cls, v: Optional[str], info) -> str: # info est requis par Pydantic v2 pour les validateurs de champ
        if v is None:
            key_bytes = Fernet.generate_key()
            key_str = key_bytes.decode('utf-8')
            logging.warning(
                "CYBERPLUME_FERNET_KEY non définie : une clé de chiffrement temporaire a été générée. "
                "Ajoutez CYBERPLUME_FERNET_KEY=%s dans backend/.env pour la conserver.",
                key_str,
            )
            return key_str
        # S'assurer que la clé fournie est une chaîne valide pour Fernet (encodée base64 URL-safe)
        try:
            Fernet(v.encode('utf-8'))
        except Exception as e:
            # Si la clé n'est pas valide, on pourrait soit lever une erreur, soit en générer une nouvelle.
            # Pour l'instant, on va lever une erreur pour forcer l'utilisateur à fournir une clé correcte.
            raise ValueError(f"CYBERPLUME_FERNET_KEY fournie n'est pas une clé Fernet valide: {e}")
        return v

    model_config = SettingsConfigDict(env_file=ENV_FILE_PATH, extra="ignore")


settings = Settings()

def get_settings():
    return settings