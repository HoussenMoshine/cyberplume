# Ajouter un fournisseur IA — guide des normes actuelles

**État au 10/12/2026.** Ce guide fait foi pour ajouter un fournisseur dans CyberPlume.
Il actualise la « Partie 3 » de [`ia-integration-guide.md`](ia-integration-guide.md),
qui décrivait l’architecture d’origine (avant la refactorisation P4) : le patron
général y est identique (adaptateur + factory), mais les signatures, la
construction des prompts et la gestion d’erreurs ont changé. En cas de doute,
le code de référence est `backend/ai_services/` (OpenRouter = modèle HTTP,
Gemini/Mistral = modèles SDK officiels).

## 0. Le contrat d’un adaptateur

Chaque fournisseur est une classe dans `backend/ai_services/<nom>_adapter.py`
qui hérite de `AIAdapter` (`ai_adapter.py`) et implémente exactement deux
méthodes asynchrones :

```python
async def generate(self, request: GenerationRequest) -> str
async def list_models(self) -> list[ModelInfo]   # dicts {id, name, description, ...}
```

- `GenerationRequest` (`base.py`) porte prompt, action, style, contexte
  personnage, `max_tokens`, `temperature`. Les routeurs/services le construisent ;
  l’adaptateur ne voit jamais le schéma API.
- `create_adapter(provider, api_key, model)` (`factory.py`) instancie la classe.

## 1. Écrire l’adaptateur (normes P4, non négociables)

Squelette de référence (variante HTTP, sur le modèle d’`openrouter_adapter.py`) :

```python
import asyncio, logging
import httpx
from ..config import settings
from .ai_adapter import AIAdapter
from .base import AIProviderError, GenerationRequest, ModelInfo, is_retryable, normalize_status
from .prompt_builder import build_prompt

logger = logging.getLogger(__name__)

class NouvelAdapter(AIAdapter):
    def __init__(self, api_key: str, model: str = None):
        self.api_key = api_key
        self.base_url = "https://api.nouveau-fournisseur.example/v1"
        # Défaut depuis la CONFIG, jamais codé en dur dans l'adaptateur :
        self.model = model or settings.default_nouveau_model
        logger.info(f"NouvelAdapter initialized with model: {self.model}")

    async def list_models(self) -> list[ModelInfo]:
        try:
            async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
                response = await client.get(f"{self.base_url}/models", headers=self._headers())
                response.raise_for_status()
        except httpx.TimeoutException as e:
            raise AIProviderError("nouveau", "Délai dépassé...", status_code=504, retryable=True) from e
        except httpx.HTTPStatusError as e:
            status = normalize_status(e.response.status_code)
            raise AIProviderError("nouveau", f"...", status_code=status, retryable=is_retryable(status)) from e
        # ... parser la réponse en [{"id": ..., "name": ..., "description": ...}, ...]

    async def generate(self, request: GenerationRequest) -> str:
        built = build_prompt(request)            # prompts UNIQUES : ne jamais
                                                 # réimplémenter la logique ici
        final_prompt = built.with_style_prefix() # ou built.style_instruction en
                                                 # message "system" si l'API le préfère
        data = {"model": self.model,
                "messages": [{"role": "user", "content": final_prompt}]}
        if request.max_tokens is not None: data["max_tokens"] = request.max_tokens
        if request.temperature is not None: data["temperature"] = request.temperature
        try:
            async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
                response = await client.post(f"{self.base_url}/chat/completions",
                                             headers=self._headers(), json=data)
                response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except AIProviderError:
            raise
        except httpx.HTTPStatusError as e:   # mapper via normalize_status(...)
            ...
        except httpx.TimeoutException as e:  # 504 retryable
            ...
        except Exception as e:               # 502 par défaut
            ...
```

Règles qui en découlent :

1. **Prompts** : toujours `prompt_builder.build_prompt(request)` — instructions de
   style, contexte personnage et prompts par action vivent là, en un seul endroit.
   L’adaptateur choisit seulement la forme d’envoi (préfixe ou message système).
2. **Erreurs** : lever `AIProviderError(provider, message, status_code, retryable)`,
   jamais retourner une chaîne d’erreur (`"Erreur…"`). Mapping fourni par
   `base.normalize_status()` (401 clé, 429 quota, 404 modèle, 504 timeout,
   422 contenu bloqué, 502 reste) et `is_retryable()`.
3. **Timeout obligatoire** : `settings.ai_timeout_seconds` (défaut 90) —
   `httpx.AsyncClient(timeout=…)`, paramètre SDK (`timeout_ms`), ou
   `asyncio.wait_for` selon le client. Aucun appel ne doit pouvoir bloquer indéfiniment.
4. **Modèle par défaut** : `model or settings.default_<fournisseur>_model`.
   Aucun identifiant de modèle dans l’adaptateur (ils meurent vite : voir §7).
5. **Async réel** : pas d’appel réseau synchrone bloquant dans `generate`/`list_models` ;
   SDK synchrone toléré uniquement via `asyncio.to_thread(...)`.
6. **Logs** : jamais le contenu du prompt ou la clé — longueurs et métadonnées seulement.
7. **Retry** : un réessai sur erreur transitoire (429/5xx/timeout) est le modèle
   OpenRouter ; les SDK qui ont leur propre retry le configurent dans le client.

## 2. Enregistrer le fournisseur (backend)

| Fichier | Modification |
|---|---|
| `backend/ai_services/factory.py` | Ajouter l’entrée dans le dict `adapters` |
| `backend/ai_services/ai_adapter.py` | Ajouter le nom dans `get_providers()` (liste aujourd’hui inutilisée, cohérence) |
| `backend/crud_api_keys.py` | Ajouter à `SUPPORTED_PROVIDERS` **et** une branche dans le fallback `settings_fallback.<fournisseur>_api_key` de `get_decrypted_api_key()` |
| `backend/config.py` | Champs `<fournisseur>_api_key` (env `<FOURNISSEUR>_API_KEY`, optionnel) et `default_<fournisseur>_model` (env `DEFAULT_<FOURNISSEUR>_MODEL`, défaut = modèle **vérifié au listing**, voir §7) |
| `backend/.env.example` | Lignes commentées pour les deux variables |
| `backend/routers/style.py` | Optionnel : ajouter le fournisseur à la chaîne de repli `get_configured_ai_service()` (choix du provider d’analyse de style depuis l’env) |

> **Dite préalable — FAITE le 10/12/2026** : `main.py` ne duplique plus le
> fallback clé. Tous les appels IA passent par
> `provider_resolver.create_resolved_adapter(db, provider, model)` (base →
> .env pour les natifs, ligne `custom_providers` pour les personnalisés).
> Un nouveau fournisseur ne touche donc plus qu’à `crud_api_keys.py` (natifs)
> — voir §7 pour les fournisseurs saisis sans code.

## 3. Frontend

| Fichier | Modification |
|---|---|
| `frontend/src/config.js` | Entrée `providers.<fournisseur> = { defaultModel: null }` (null = premier modèle du listing `/api/models/{provider}`) |
| `frontend/src/composables/useAIModels.js` | Entrée dans `providerInfo` : `{ title, description }` (alimente les sélecteurs IA) |
| `frontend/src/components/ApiKeysManager.vue` | Entrée dans le tableau `providers` : `{ name, displayName, apiKeyInput: '', isSet: false, showKey: false, isSaving: false, isDeleting: false }` (la page de gestion des clés) |
| `frontend/src/composables/useCharacterGeneration.js` | Entrée dans son `providerInfo` local (dialogue de génération de personnage — doublon historique à connaître) |

Aucun autre branchement : les appels passent par `create_adapter` côté backend
et par les sélecteurs génériques côté frontend.

## 4. Dépendances

- **Préférer `httpx`** (déjà installé, modèle OpenRouter) ou une API compatible
  OpenAI : zéro nouvelle dépendance.
- SDK officiel seulement si l’API l’exige vraiment : version **épinglée exacte**
  dans `backend/requirements.txt`, taille vérifiée avant installation
  (bande passante limitée), installation au premier plan avec garde-fou
  `timeout` uniquement, jamais de boucle non bornée (dans les tests/mocks).
- Ne jamais ajouter de modèle de langage local / modèle spaCy supplémentaire
  sans demande explicite (poids).

## 5. Tests et validation (definition of done)

1. **Tests mockés** dans `backend/tests/test_ai_adapters.py` (patron existant) :
   génération réussie sur client mocké, erreur fournisseur mappée en
   `AIProviderError` (statut attendu), modèle par défaut = celui de `settings`.
   Tous hors-ligne, aucun appel réseau.
2. **Suite complète** : `timeout 280 venv/bin/python -m pytest backend/tests -q`
   → tout vert. Frontend touché ⇒ `npm run lint` (0 erreur) et `npm run build`.
3. **Smoke réel borné** (avec l’autorisation de l’utilisateur) : listing via
   l’adaptateur + une génération courte (`max_tokens` adapté — les modèles
   « à réflexion » consomment leur budget en tokens invisibles, prévoir ≥512),
   clé lue via `crud_api_keys.get_decrypted_api_key` (jamais affichée) ;
   puis une génération avec clé factice pour vérifier l’erreur claire.
4. **Choisir le défaut depuis le listing réel**, pas depuis la documentation du
   fournisseur : les identifiants retirés renvoient 404 alors qu’ils figurent
   parfois encore au listing (vécu le 10/12/2026 : `gemini-1.5-flash-latest`,
   `gemini-2.5-flash`, `openai/gpt-3.5-turbo`).

## 6. Checklist récapitulative

- [ ] `<fournisseur>_adapter.py` (contrat §0, règles §1)
- [ ] `factory.py` + `get_providers()`
- [ ] `crud_api_keys.py` (SUPPORTED_PROVIDERS + fallback)
- [ ] `config.py` (clé env + modèle par défaut) + `.env.example`
- [ ] `requirements.txt` si SDK ajouté (épinglé, taille vérifiée)
- [ ] Frontend : `config.js`, `useAIModels.providerInfo`, `ApiKeysManager`, `useCharacterGeneration.providerInfo`
- [ ] Tests mockés + suite complète verte ; lint/build si frontend touché
- [ ] Smoke réel (listing + génération courte + clé factice), défaut choisi au listing
- [ ] Documentation : cette page mise à jour (commit séparé)

## 7. Fournisseur personnalisé à l'exécution (sans code, depuis 10/12/2026)

Le chemin le plus fréquent n'exige **aucune** modification de code : tout
fournisseur exposant une API compatible OpenAI
(`GET <base>/models`, `POST <base>/chat/completions`) peut être enregistré
depuis l'onglet **Configuration** → « Ajouter un fournisseur » (inspiré des
*custom providers* d'OpenCode : identifiant + nom + URL + clé + modèle).

- **Backend** : table `custom_providers` (`provider_id` slug unique, hors
  natifs ; `display_name` ; `base_url` http(s) ; clé chiffrée Fernet ;
  `default_model` ; `requires_api_key`), CRUD `crud_custom_providers.py`,
  routes `routers/custom_providers.py` (`GET /providers` = catalogue natifs
  + personnalisés ; `POST/PUT/DELETE /custom-providers`, 409 si doublon).
  Migration Alembic `c3f9a8b21e47` (idempotente : `create_tables()` crée
  aussi la table au démarrage).
- **Adaptateur** : `ai_services/openai_compatible_adapter.py` (httpx, comme
  OpenRouter) — clé envoyée seulement si présente (locaux sans clé),
  parsing souple des listings (`data` ou `models`) et des contenus
  (chaîne ou parties), 1 réessai transitoire, erreurs `AIProviderError`.
  Aucun modèle codé en dur : modèle explicite > défaut du fournisseur >
  erreur claire ; l'interface sélectionne le premier modèle du listing.
- **Résolution** : `provider_resolver.resolve_provider/create_resolved_adapter`
  est le point unique (natifs : base puis .env ; personnalisés : leur
  ligne). `factory.create_adapter(..., base_url=...)` crée le générique.
- **Frontend** : `useProviders.js` charge `GET /providers` une fois pour
  tous les sélecteurs IA (fini les listes codées en dur) et expose les
  raccourcis `PROVIDER_PRESETS` (OpenAI/DeepSeek/Groq/Together/xAI en
  cloud, Ollama `127.0.0.1:11434/v1`, LM Studio, vLLM en local — un preset
  ne pré-remplit que nom/id/URL/`requires_api_key`, jamais de modèle).
  `ApiKeysManager` gère la liste (Tester = listing, Modifier, Supprimer)
  via `dialogs/CustomProviderDialog.vue` ; après ajout/modification,
  `invalidateProviders()+fetchProviders(true)` met les sélecteurs à jour
  sans rechargement.
- **Mode invité** (associé) : `POST /api/auth/guest` pose le cookie de
  session avec un jeton invité dérivé de `API_KEY` (contexte distinct),
  sans saisir la clé de l'app — pour pouvoir écrire et configurer ses
  fournisseurs dès le lancement. `CYBERPLUME_ALLOW_GUEST=false`
  (défaut `true`) le désactive (403 + bouton masqué).

Un nouveau **protocole** (ex. Anthropic natif) reste un chantier du type
§1–§6 : adaptateur dédié + branche dans `factory.py`/`provider_resolver.py`
 selon un champ `kind`, tests mockés, et preset associé.
