from contextlib import asynccontextmanager
import logging
from typing import Optional # Ajouté pour Optional[str]

from fastapi import FastAPI, HTTPException, Depends, status, APIRouter
from fastapi.middleware.cors import CORSMiddleware

# Utilisation exclusive d'imports relatifs pour les modules locaux
from .ai_services.base import AIProviderError
from .ai_services.base import GenerationRequest as AIGenerationRequest
from .config import settings
from .provider_resolver import ProviderConfigurationError, create_resolved_adapter, resolve_provider
from .schemas import GenerationRequest
# Routeurs métier : projects, characters, export, scenes, analysis, style, api_keys_config, ideas
from .routers import projects, chapters, characters, export, scenes, analysis, style, api_keys_config, ideas, auth, custom_providers
from .database import create_tables, get_db # Importer la fonction pour créer les tables
from .security import verify_api_key # Authentification par clé API partagée

# Configure logging
# logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s') # Géré par log_config.yaml


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Cycle de vie de l'application (remplace `@app.on_event("startup")`)."""
    logging.info("Application startup: Creating database tables...")
    create_tables()
    logging.info("Database tables checked/created.")
    yield


app = FastAPI(
    title="CyberPlume",
    description="API principale pour l'application CyberPlume",
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,
    # La documentation interactive n'est exposée qu'en développement.
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
)

# Configuration du port
import uvicorn
if __name__ == "__main__":
    # Note: Ce bloc n'est généralement pas exécuté par uvicorn backend.main:app
    # Il est utile si on lance directement `python backend/main.py` (ce qui causerait des erreurs d'import relatif)
    uvicorn.run("main:app", host="127.0.0.1", port=8080, reload=True)

# Configuration CORS
# Liste explicite : le serveur de développement Vite écoute sur 5173, joignable
# via localhost ou 127.0.0.1. Aucun joker "*" (incompatible avec credentials).
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# Convention unique : toutes les routes métier vivent sous /api.
# Un routeur parent évite de réécrire les chemins internes des routeurs.
# Seuls /, /status (version minimale), /api/auth/* et la doc (en debug) restent
# publics ; tout le reste exige une clé API ou une session.
api = APIRouter(prefix="/api")

# Authentification : publique par nature (login, logout, état de session).
api.include_router(auth.router)

_protected = [Depends(verify_api_key)]
api.include_router(projects.router, dependencies=_protected)
api.include_router(chapters.router, dependencies=_protected)
api.include_router(characters.router, dependencies=_protected)
api.include_router(export.router, dependencies=_protected)
api.include_router(scenes.router, dependencies=_protected)
api.include_router(analysis.router, dependencies=_protected)
api.include_router(style.router, dependencies=_protected)
api.include_router(api_keys_config.router, dependencies=_protected)
api.include_router(custom_providers.router, dependencies=_protected)
api.include_router(ideas.router, prefix="/ideas", tags=["ideas"], dependencies=_protected)

@app.get("/")
async def root():
    return {"message": "Bienvenue sur CyberPlume API"}

from sqlalchemy.orm import Session # Ajout pour Depends(get_db)
from .database import get_db # Assurer l'import de get_db

@app.get("/status")
async def get_application_status():
    """Statut public minimal, sans détail d'infrastructure.

    Le détail des fournisseurs IA est réservé à `GET /api-keys-config/status`,
    qui exige la clé API.
    """
    return {
        "status": "ok",
        "version": "0.1.0",
        "api_key_set": bool(settings.api_key),
    }

@api.get("/models/{provider}")
async def get_model_info(
    provider: str,
    _: str = Depends(verify_api_key),
    db: Session = Depends(get_db) # Injection de la session DB
):
    """
    Retourne les informations sur les modèles disponibles pour un provider donné
    avec leurs metadata (description, capacités, etc.)
    La clé vient de la base puis du .env (natifs) ou de la configuration du
    fournisseur personnalisé — résolution unique dans provider_resolver.
    """
    try:
        resolved = resolve_provider(db, provider, settings_fallback=settings)
    except ProviderConfigurationError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    provider_lower = resolved.provider_id
    key_source = resolved.key_source

    try:
        logging.info(f"Creating adapter for provider: {provider_lower} using key from {key_source}")
        adapter, _ = create_resolved_adapter(
            db, provider_lower, settings_fallback=settings
        )
        models = await adapter.list_models()
        logging.debug(f"Retrieved models for {provider_lower}: {models}")

        return {
            "provider": provider_lower,
            "status": "active", # Pourrait être amélioré pour indiquer la source de la clé
            "key_source": key_source,
            "models": models
        }
    except AIProviderError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    except ValueError as e: # Erreurs de create_adapter
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logging.error(f"Erreur lors de la récupération des modèles pour {provider_lower}: {str(e)}")
        logging.exception("Stack trace complet:")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Erreur interne du serveur lors de la récupération des modèles pour {provider_lower}.")

def generation_budget_for_action(action: Optional[str]) -> dict:
    """Budget de génération pour les actions d'écriture de l'éditeur.

    Continuer/Développer doivent produire 1 à 2 paragraphes COMPLETS :
    sans max_tokens explicite, Gemini plafonne à 1024 tokens dont ~70 %
    partent en réflexion « thinking » (réponse tronquée en pleine phrase
    ou réduite à quelques lignes). 2500 tokens avec une réflexion
    plafonnée à 1024 laisse ~1400 tokens d'écriture, très au-delà des
    ~450 tokens de 2 paragraphes. Les autres actions gardent les
    défauts des adaptateurs.
    """
    if action in ("continuer", "développer"):
        return {"max_tokens": 2500, "thinking_budget": 1024}
    return {}


@api.post("/generate/text")
async def generate_text(
    request: GenerationRequest,
    _: str = Depends(verify_api_key),
    db: Session = Depends(get_db) # Injection de la session DB
):
    """
    Génère du texte en utilisant le provider, le modèle, l'action et le style spécifiés.
    Provider résolu de façon unique dans provider_resolver (natifs :
    base puis .env ; personnalisés : leur configuration en base).
    """
    provider_lower = request.provider.lower()

    logging.info(
        f"generate_text: provider={provider_lower}, model={request.model}, "
        f"action={request.action}, style={request.style}, "
        f"custom_style={bool(request.custom_style_description)}, "
        f"character_context_present={bool(request.character_context)}"
    )
    if request.action == "generer_scene":
        logging.info(f"  Scene Goal: {request.scene_goal}")
        logging.info(f"  Characters: {request.characters}")
        logging.info(f"  Key Elements: {request.key_elements}")
    elif request.character_context:
         logging.info(f"  Character Context: {[c.name for c in request.character_context]}")

    try:
        adapter, resolved = create_resolved_adapter(
            db, provider_lower, model=request.model, settings_fallback=settings
        )
        logging.info(
            f"Adapter for provider: {provider_lower} using key from {resolved.key_source} for text generation"
        )
        budget = generation_budget_for_action(request.action)
        generated_text = await adapter.generate(
            AIGenerationRequest(
                prompt=request.prompt,
                action=request.action,
                style=request.style,
                characters=request.characters,
                scene_goal=request.scene_goal,
                key_elements=request.key_elements,
                custom_style_description=request.custom_style_description,
                character_context=request.character_context,
                max_tokens=budget.get("max_tokens"),
                thinking_budget=budget.get("thinking_budget"),
            )
        )
        return {"generated_text": generated_text, "raw_response": getattr(adapter, 'raw_response', None)}
    except AIProviderError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    except ProviderConfigurationError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    except ValueError as e: # Erreurs de create_adapter
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) # Ici status est bien l'objet importé
    except Exception as e:
        logging.error(f"Erreur lors de la génération de texte pour {provider_lower}: {str(e)}")
        logging.exception("Stack trace complet:")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Erreur interne du serveur lors de la génération de texte: {e}") # Ici status est bien l'objet importé

# TODO: Ajouter un endpoint pour récupérer la configuration des clés API (juste si elles sont set, pas les clés elles-mêmes)
# Le routeur api_keys_config.router gère déjà cela avec /status.
# L'endpoint /status global pourrait être mis à jour pour utiliser ce nouveau service.

# Monté en dernier : les routes ajoutées au routeur parent après cet appel
# ne seraient pas enregistrées.
app.include_router(api)