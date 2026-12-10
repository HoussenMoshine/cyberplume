# 06 — Plan de refactorisation

**Objet :** transformer l'évaluation en feuille de route exécutable, avec des priorités, des efforts et des critères d'acceptation.

> **Principe directeur :** stabiliser avant de structurer, structurer avant d'optimiser, optimiser avant d'ajouter des fonctionnalités.

---

## 1. Les trois décisions préalables

Avant la première ligne de code, trancher ces trois points. Ils conditionnent plusieurs phases.

### Décision 1 — Les scènes

| Option | Coût | Conséquence |
|---|---|---|
| **Geler** (recommandé) | Faible | On garde le code, on retire l'onglet et les tables inutilisées de l'UI. On décide plus tard. |
| Finir | Élevé | CRUD complet, UI, tests, migration. Nouveau chantier fonctionnel. |
| Supprimer | Moyen | Nettoyage du modèle, migration, suppression des routes. |

**Recommandation :** geler. Le produit vit sans les scènes ; les idées de scènes suffisent pour l'instant.

### Décision 2 — L'authentification

| Option | Coût | Conséquence |
|---|---|---|
| **Jeton local + cookie HttpOnly** (recommandé) | Moyen | Simple, réel, pas de comptes. |
| Jeton partagé en en-tête | Faible | Facile, mais la clé reste dans le bundle. |
| Comptes multi-utilisateurs | Élevé | Inutile pour ce produit. |

**Recommandation :** jeton local + cookie `HttpOnly`, `SameSite=Strict`, avec une page de connexion minimale. À défaut, jeton partagé **assumé comme non secret**, avec binding `127.0.0.1`.

### Décision 3 — La distribution

| Option | Coût | Conséquence |
|---|---|---|
| **Sources + tmux** (recommandé pour le développement) | Faible | Rapide, léger, adapté à la machine. |
| Docker | Moyen | Lourd, mais reproductible. |
| Binaire / desktop | Élevé | Chantier séparé (PyInstaller, Tauri…). |

**Recommandation :** sources + tmux pour travailler ; Docker seulement pour une démonstration ; binaire plus tard, si le produit se stabilise.

---

## 2. Vue d'ensemble des phases

| Phase | Objectif | Effort | Risque | Bloquant ? |
|---|---|---:|---|---|
| **P0 — Stabiliser** | Le projet démarre et la base est sauvegardée | 0,5–1 j | Faible | **Oui** |
| **P1 — Sécuriser** | Authentification, CORS, secrets | 1–1,5 j | Faible | **Oui** |
| **P2 — Unifier l'API** | Un préfixe, un client HTTP | 2–3 j | Moyen | **Oui** |
| **P3 — Restructurer le backend** | Modèles, schémas, services | 3–4 j | Moyen | Non |
| **P4 — Moderniser l'IA** | SDK, prompts, erreurs, timeouts | 3–4 j | Moyen | Non |
| **P5 — Tester** | Tests, lint, CI | 2–3 j | Faible | Non |
| **P6 — Nettoyer le frontend** | Composants, état, logs | 3–4 j | Moyen | Non |
| **P7 — Majeures frontend** | Vite 8, TipTap 3, Vuetify 4 | 5–10 j | **Élevé** | Non |

**Total raisonnable :** 15–22 jours de travail effectif pour P0–P6. En solo, à temps partiel, compter 4 à 6 semaines.

**Règle :** ne pas commencer P3 avant P1 et P2. Sinon on déplace des meubles dans une maison sans serrure.

---

## 3. Phase 0 — Stabiliser (0,5–1 jour)

### Objectif

Le projet démarre, la base est sauvegardée, et l'on sait revenir en arrière.

### Tâches

1. **Sauvegarder** :
   - `instance/cyberplume.db` ;
   - `backend/.env` ;
   - `frontend/.env`.
2. **Créer une branche** `refactor/stabilisation`.
3. **Réparer le venv** (voir `05`, option C puis B).
4. **Vérifier** que `venv/bin/python -m uvicorn --version` répond.
5. **Lancer** backend et frontend avec la procédure de secours.
6. **Smoke test** :
   - `/status` → 200 ;
   - liste des projets → 2 projets ;
   - ouverture d'un chapitre ;
   - sauvegarde d'un chapitre ;
   - `GET /models/gemini` avec `x-api-key`.
7. **Documenter** la procédure qui marche dans `evaluation/05` (déjà fait) et, plus tard, dans le README.

### Critères d'acceptation

- [ ] Le backend démarre sans erreur.
- [ ] Le frontend se charge.
- [ ] Les données existantes sont visibles.
- [ ] Une sauvegarde de chapitre fonctionne.
- [ ] Un retour arrière est possible (copie de la base + branche Git).

### Piège à éviter

Ne pas lancer `npm install` ou `pip install` massif « pour voir ». Cela consomme de la bande passante et peut casser un environnement qui fonctionne encore partiellement.

---

## 4. Phase 1 — Sécuriser (1–1,5 jour)

### Objectif

Fermer l'accès non authentifié et arrêter d'exposer la clé dans le bundle.

### Tâches

1. Créer `backend/security.py` avec `verify_api_key`.
2. Appliquer la dépendance à **tous** les routeurs, sauf :
   - `GET /status` (version minimale, sans détail des providers) ;
   - `/docs` et `/openapi.json` en développement seulement.
3. Vérifier au `curl` :
   - sans en-tête → 401 ;
   - avec le bon en-tête → 200.
4. Corriger CORS :
   - `http://localhost:5173` ;
   - `http://127.0.0.1:5173`.
5. Décider du sort de `VITE_API_KEY` :
   - option recommandée : cookie `HttpOnly` + page de connexion ;
   - option minimale : assumer que la clé est publique et s'appuyer sur le binding local.
6. `chmod 600` sur les `.env` et la base.
7. Docker : mapper `127.0.0.1:8080:8080` et `127.0.0.1:5173:5173`.
8. Remplacer `allow_origins=["*"]` (s'il apparaît un jour) par une liste explicite.

### Critères d'acceptation

- [ ] `curl http://127.0.0.1:8080/projects` → **401**.
- [ ] `curl -H "x-api-key: $API_KEY" .../projects` → **200**.
- [ ] `POST /api-keys-config/gemini` sans en-tête → **401**.
- [ ] Le frontend fonctionne toujours.
- [ ] Aucun secret lisible par le groupe (`ls -l` → `-rw-------`).

### Effort

- Backend : 2–3 h.
- Cookie/session : 3–4 h (si choisi).
- Tests manuels : 1 h.

---

## 5. Phase 2 — Unifier l'API (2–3 jours)

### Objectif

Une seule convention d'URL, un seul client HTTP côté frontend. C'est la phase qui supprime le plus de bugs visibles.

### Tâches backend

1. Choisir le préfixe **`/api`** pour toutes les routes métier.
2. **Approche la moins invasive :** créer un routeur parent et y monter les routeurs existants, sans réécrire leurs chemins internes.

```python
# backend/main.py
from fastapi import APIRouter

api = APIRouter(prefix="/api")
api.include_router(projects.router)
api.include_router(characters.router)
api.include_router(scenes.router)
api.include_router(export.router)
api.include_router(analysis.router)
api.include_router(style.router)
api.include_router(ideas.router, prefix="/ideas")
api.include_router(api_keys_config.router)

app.include_router(api)
```

3. Retirer les préfixes `/api` déjà présents dans `characters.py` et `style.py` pour éviter les doublons (`/api/api/characters`).
4. Retirer le `prefix="/ideas"` passé dans `main.py` si le routeur parent le fournit déjà, ou l'ajuster.
5. Mettre à jour `main.py` et supprimer le double import des routeurs.
6. Mettre à jour la documentation OpenAPI.

> **Attention :** si un routeur déclare déjà `prefix="/api/characters"`, le monter sous un parent `/api` produira `/api/api/characters`. Il faut choisir **un seul** niveau de préfixe.

### Tâches frontend

1. Créer `src/api/client.js` :

```js
const BASE_URL = import.meta.env.VITE_API_URL || '/api';

async function request(path, options = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${response.status} ${detail}`);
  }
  return response.status === 204 ? null : response.json();
}

export const api = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: 'POST', body: JSON.stringify(body) }),
  put: (path, body) => request(path, { method: 'PUT', body: JSON.stringify(body) }),
  delete: (path) => request(path, { method: 'DELETE' }),
};
```

2. Créer des modules par domaine (`projects.js`, `chapters.js`, `characters.js`, `ai.js`).
3. Remplacer **tous** les `fetch` et `axios` dispersés.
4. Supprimer `config.apiUrl` ou le réduire à une constante unique.
5. Retirer le `rewrite` du proxy Vite, ou l'aligner sur la convention choisie.

### Critères d'acceptation

- [ ] Aucune occurrence de `fetch(` ou `axios.` en dehors de `src/api/`.
- [ ] Aucune URL en dur `127.0.0.1:8080` dans les composants.
- [ ] L'analyse de style par upload fonctionne.
- [ ] La gestion des personnages fonctionne.
- [ ] Les clés API se chargent et se sauvegardent.
- [ ] Aucun 404 dans la console réseau lors d'un parcours complet.

### Effort

- Backend : 0,5–1 j.
- Frontend : 1–2 j.
- Tests manuels : 0,5 j.

---

## 6. Phase 3 — Restructurer le backend (3–4 jours)

### Objectif

Séparer les responsabilités et supprimer les contournements fragiles.

### Tâches

1. **Découper `models.py`** :
   - `models/` pour SQLAlchemy ;
   - `schemas/` pour Pydantic.
2. **Supprimer les hacks** :

```python
CharacterRead.model_fields.update(SceneRead.model_fields)
SceneRead.model_fields.update(CharacterRead.model_fields)
```

Remplacer par des `model_rebuild()` explicites ou des annotations différées.

3. **Unifier les tables de scènes** : une seule table d'association.
4. **Décider du mode DB** : rester synchrone, supprimer `aiosqlite`, réécrire les tests en conséquence.
5. **Extraire les services** :
   - `summary_service` existe ;
   - créer `export_service` et `analysis_service` pour alléger les routeurs.
6. **Remplacer les `print()`** par `logging`.
7. **Supprimer le code mort** :
   - `fromage.py` ;
   - le fichier `sys` ;
   - les branches `generate_text` jamais atteintes ;
   - les variables de rate limiting inutilisées.
8. **Migrer `@app.on_event("startup")`** vers `lifespan`.
9. **Alembic** : créer une migration de baseline, puis des migrations pour les changements.

### Critères d'acceptation

- [x] `models.py` ne contient plus de schémas Pydantic.
- [x] Plus aucun `model_fields.update`.
- [x] Une seule table d'association de scènes.
- [x] Les routeurs font ≤ 250 lignes chacun.
- [x] `grep -r "print(" backend` ne renvoie plus rien (hors scripts).
- [x] `alembic upgrade head` fonctionne sur une base vide.

### Effort

- Découpage modèles/schémas : 1 j.
- Services : 1 j.
- Nettoyage : 0,5 j.
- Alembic : 1 j.
- Tests : 0,5 j.

---

## 7. Phase 4 — Moderniser l'IA (3–4 jours)

### Objectif

Passer aux SDK actuels, unifier les prompts, rendre les appels robustes.

### Tâches

1. **Créer `ai/prompt_builder.py`** :
   - `STYLE_INSTRUCTIONS` unique ;
   - `build_prompt(action, prompt, style, custom_style, character_context)`.
2. **Créer `ai/base.py`** :
   - `AIProviderError` ;
   - `GenerationRequest` ;
   - `ModelInfo`.
3. **Migrer Gemini** vers `google-genai` (voir `04`).
4. **Migrer Mistral** vers 3.9 :
   - retirer `safe_prompt` ;
   - vérifier `complete_async` ;
   - lever des exceptions.
5. **Migrer OpenRouter** vers `httpx.AsyncClient` ou le SDK `openai` avec `base_url`.
6. **Supprimer les modèles codés en dur** :
   - `gemini-1.5-flash-latest` ;
   - `mistral-medium` ;
   - `openai/gpt-3.5-turbo` ;
   - `anthropic/claude-3-opus-20240229`.
7. **Ajouter** :
   - timeout ;
   - retry sur 429/5xx ;
   - validation du modèle ;
   - messages d'erreur normalisés.
8. **Troncature** des prompts longs (ou découpage en sections).

### Critères d'acceptation

- [ ] Les trois providers génèrent du texte avec un prompt court. *(vérifié en réel le 10/12/2026 pour Gemini et OpenRouter ; Mistral bloqué par un 429 quota de compte sur small ET medium — modèles valides au listing)*
- [x] Une clé invalide renvoie une erreur 401/502 claire, pas une chaîne `"Erreur…"`. *(vérifié en réel : 400 Google, 401 Mistral, 401 OpenRouter)*
- [x] Un modèle inexistant renvoie une erreur explicite. *(vérifié en réel : 404 sur les anciens défauts retirés — `gemini-1.5-flash-latest`, `gemini-2.5-flash`, `openai/gpt-3.5-turbo`)*
- [x] Aucun modèle n'est codé en dur dans les adaptateurs. *(défauts dans `backend/config.py`, surchargeables par env)*
- [x] Le listing `/models/{provider}` alimente les valeurs par défaut du frontend. *(`defaultModel: null` → premier modèle du listing)*
- [x] Un appel ne bloque pas la boucle d'événements (OpenRouter async). *(`httpx.AsyncClient` ; Gemini/Mistral `list_models` en `asyncio.to_thread`)*

> **Phase 4a (hors-ligne, sans téléchargement) — faite :** `ai_services/prompt_builder.py` unique (tâche 1), `ai_services/base.py` avec `AIProviderError` + `GenerationRequest` interne (tâche 2), OpenRouter en `httpx` async avec un réessai (tâche 5, option 1 du §6 de `04`), modèles en dur supprimés adaptateurs **et** frontend (tâche 6), timeouts + erreurs normalisées + logs sans contenu des prompts (tâche 7, retry limité à OpenRouter). Prompt « scène » canonique = ancienne version Gemini pour les trois providers. Bug corrigé au passage : `CharacterContext` sans champ `backstory` faisait planter toute génération avec contexte personnage. **Tâches 3 et 4 faites le 10/12/2026** (installs autorisés) : `google-genai` 2.33.0 (client par instance, `aio.models.*`, `types.SafetySetting`, `errors.APIError`) et `mistralai` 3.11.0 (`mistralai.client.Mistral`, `models.list_async` natif) ; `safe_prompt` **conservé** car toujours présent dans `complete_async` en 3.11 (l'hypothèse « supprimé » du plan était fausse) ; anciens SDK désinstallés du venv. Défauts vérifiés en réel via les listings + générations : `gemini-3.5-flash`, `mistral-small-latest` (429 quota compte, modèle valide), `openai/gpt-4o-mini`. La troncature des longs chapitres (tâche 8) reste le chantier séparé décrit en `04` §8.

### Effort

- Prompt builder : 0,5 j.
- Gemini : 1 j.
- Mistral : 1 j.
- OpenRouter : 0,5 j.
- Robustesse : 0,5 j.
- Tests : 0,5 j.

---

## 8. Phase 5 — Tester (2–3 jours)

### Objectif

Retrouver une non-régression fiable.

### Tâches

1. **Réparer `conftest.py`** :

```python
from httpx import ASGITransport, AsyncClient

@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
```

2. **Choisir le mode** : si la base reste synchrone, utiliser `TestClient` et supprimer l'asynchrone.
3. **Configurer `pytest-asyncio`** en mode strict.
4. **Ajouter des tests** :
   - projets : create/list/get/update/delete ;
   - chapitres : CRUD + reorder + summary (mock IA) ;
   - personnages : CRUD ;
   - auth : 401 sans clé, 200 avec ;
   - export : au moins TXT ;
   - IA : mock des adaptateurs, pas d'appel réel.
5. **Ajouter ESLint + Prettier** côté frontend.
6. **Ajouter un `Makefile` ou un `justfile`** :
   - `make backend` ;
   - `make frontend` ;
   - `make test` ;
   - `make lint`.
7. **CI légère** (GitHub Actions) : lint + tests backend + build frontend. Attention à la bande passante : cache des dépendances.

### Critères d'acceptation

- [x] `venv/bin/python -m pytest` → **0 erreur, 0 échec**. *(55 tests, 10/12/2026)*
- [x] Les tests n'appellent aucun service externe.
- [x] `npm run lint` passe. *(ESLint 10 flat, 0 erreur / 18 warnings sur code mort préexistant)*
- [x] `npm run build` passe.
- [ ] La CI est verte sur une PR de test. *(workflow `.github/workflows/ci.yml` créé le 10/12/2026, non encore exécuté : aucun push depuis)*

> **Phase 5 — faite le 10/12/2026** (ESLint ~10–15 Mo téléchargés, au premier plan) : `frontend/eslint.config.js` (flat/essential, `no-console` en warning hors `warn`/`error`), script `lint`, `Makefile` (`make test/lint/build/backend/frontend`), CI backend pytest + frontend lint/build avec cache. Le harnais pytest-asyncio n'a pas été reconfiguré (warning `asyncio_default_fixture_loop_scope` sans effet).

### Effort

- Réparation du harnais : 0,5 j.
- Tests métier : 1 j.
- Lint/CI : 1 j.

---

## 9. Phase 6 — Nettoyer le frontend (3–4 jours)

### Objectif

Réduire la dette sans changer l'apparence.

### Tâches

1. **Corriger `useSnackbar`** : refs au niveau module.
2. **Extraire un logger** conditionnel :

```js
const isDev = import.meta.env.DEV;
export const logger = {
  log: (...args) => isDev && console.log(...args),
  error: (...args) => console.error(...args),
};
```

3. **Découper les gros composants** :
   - `EditorComponent` → `EditorToolbar`, `EditorStatus`, `EditorContent` ;
   - `ProjectManager` → `ProjectList`, `ChapterList`, `ProjectActions` ;
   - `CharacterManager` → `CharacterList`, `CharacterForm`, `CharacterGenerator`.
4. **Stabiliser l'état du chapitre actif** :
   - machine à états `idle/loading/ready/saving` ;
   - `AbortController` pour annuler les requêtes obsolètes.
5. **Ajouter des `:key` stables** dans les `v-for`.
6. **Remplacer les `alert()`** éventuels par la snackbar.

### Critères d'acceptation

- [x] Plus de `console.log` non conditionné. *(`utils/logger.js` : debug en dev uniquement)*
- [ ] Aucun composant > 350 lignes. *(CharacterManager 789→138, dialogues extraits ; restent EditorComponent 366 et ProjectManager 422, déjà orchestrateurs déléguant à des enfants/composables — extraction de leur état en composable = suite possible)*
- [ ] Le changement de chapitre ne perd plus de contenu (test manuel répété 10 fois). *(non vérifié en navigateur dans cette tranche ; `AbortController` déjà présent dans `useAIActions`)*
- [x] La snackbar s'affiche depuis n'importe quel composable. *(refs au niveau module dans `useSnackbar`, un seul `<VSnackbar>` monté par `App.vue` ; doublons locaux supprimés dans ProjectManager/CharacterManager/EditorComponent/ai-toolbar)*

> **Phase 6 — tranche principale faite le 10/12/2026 :** logger conditionnel (47 `console.log` remplacés), snackbar partagée unique, `:key` stable pour les suggestions (`start_index`-`end_index` ; les autres listes avaient déjà des clés) ; découpages verbatim vérifiés par build+lint : `CharacterManager` → `dialogs/GenerateCharacterDialog.vue` (+ `composables/useCharacterGeneration.js`), `CharacterFormDialog.vue`, `DeleteCharacterDialog.vue` ; `EditorComponent` → `EditorHeaderBar.vue`, `EditorToolbar.vue`, `EditorBubbleMenu.vue`. Aucun `alert()` n'existait. Reste le test manuel navigateur.

### Effort

- Snackbar/logger : 0,5 j.
- Découpage : 1,5 j.
- État éditeur : 1 j.
- Tests manuels : 0,5 j.

---

## 10. Phase 7 — Majeures frontend (5–10 jours, optionnel)

À ne faire qu'après P0–P6, et **une migration à la fois**.

| Migration | Effort | Test de sortie |
|---|---|---|
| Vite 8 + plugin-vue 6 | 1 j | `npm run build`, `npm run dev`. |
| TipTap 3 | 1–2 j | Éditeur, extensions, bulles, placeholder, compteur. |
| Vuetify 4 | 3–5 j | Toutes les pages, thème, composants. |

**Conseil :** faire des captures d'écran avant/après pour chaque page. Une migration Vuetify sans référence visuelle est un cauchemar.

---

## 11. Backlog priorisé

### P0 — À faire avant tout

| # | Tâche | Phase |
|---|---|---|
| 1 | Sauvegarder base + `.env` | P0 |
| 2 | Réparer le venv | P0 |
| 3 | Vérifier le démarrage | P0 |
| 4 | Appliquer l'authentification | P1 |
| 5 | Corriger CORS | P1 |
| 6 | Décider du sort de `VITE_API_KEY` | P1 |

### P1 — Fondations

| # | Tâche | Phase |
|---|---|---|
| 7 | Unifier les préfixes `/api` | P2 |
| 8 | Créer `api/client.js` | P2 |
| 9 | Supprimer les URL en dur | P2 |
| 10 | Réparer les tests | P5 |
| 11 | Figer les versions | P4/P5 |
| 12 | Migrer Gemini | P4 |

### P2 — Structure

| # | Tâche | Phase |
|---|---|---|
| 13 | Séparer modèles/schémas | P3 |
| 14 | Supprimer les hacks Pydantic | P3 |
| 15 | Unifier les tables de scènes | P3 |
| 16 | Migrer Mistral | P4 |
| 17 | OpenRouter async | P4 |
| 18 | Prompt builder unique | P4 |
| 19 | Logger + snackbar | P6 |

### P3 — Confort et qualité

| # | Tâche | Phase |
|---|---|---|
| 20 | Découper les gros composants | P6 |
| 21 | Machine à états éditeur | P6 |
| 22 | ESLint + Prettier | P5 |
| 23 | CI | P5 |
| 24 | Nettoyage fichiers parasites | P3 |
| 25 | Documentation à jour | continu |

### P4 — Plus tard

| # | Tâche | Phase |
|---|---|---|
| 26 | Vite 8 | P7 |
| 27 | TipTap 3 | P7 |
| 28 | Vuetify 4 | P7 |
| 29 | Empaquetage desktop | hors scope |
| 30 | Scènes complètes | hors scope |

---

## 12. Definition of Done

Une phase est terminée quand :

1. Le code fonctionne manuellement.
2. Les tests existants passent.
3. Aucun nouveau `console.log` ou `print()` non justifié.
4. La documentation est mise à jour.
5. Le commit est isolé et décrit clairement.
6. Un retour arrière est possible (tag ou branche).
7. La consommation de bande passante a été raisonnable.

---

## 13. Risques et parades

| Risque | Probabilité | Impact | Parade |
|---|---|---|---|
| Casser la base pendant une migration | Moyenne | **Élevé** | Sauvegarde + copie avant chaque `alembic upgrade`. |
| Migration Vuetify trop longue | Élevée | Moyen | La repousser en P7, faire des captures. |
| Rupture SDK IA | Moyenne | Moyen | Tester chaque provider isolément, garder un mock. |
| Perte de la clé Fernet | Faible | **Élevé** | Sauvegarder `backend/.env`, ne jamais la régénérer sans migration. |
| Bande passante saturée | Moyenne | Moyen | Pas de réinstallation globale, utiliser le cache, éviter Docker. |
| Refactorisation infinie | Moyenne | Élevé | Limiter P0–P2 à deux semaines, livrer, puis continuer. |
| Régression silencieuse | Élevée sans tests | Élevé | Réparer les tests **avant** P3. |

---

## 14. Ce qu'il ne faut **pas** faire

1. **Ne pas réécrire l'application.** Le socle fonctionne ; une réécriture ferait perdre l'historique et les décisions documentées.
2. **Ne pas migrer vers TypeScript maintenant.** C'est un chantier de plusieurs semaines, sans bénéfice immédiat sur les bugs d'URL.
3. **Ne pas passer à une base PostgreSQL.** SQLite suffit pour un usage local mono-utilisateur.
4. **Ne pas ajouter de microservices.** Un backend FastAPI et un frontend Vue suffisent.
5. **Ne pas mettre à jour toutes les dépendances d'un coup.** Une majeure à la fois.
6. **Ne pas ajouter de fonctionnalités (scènes, agents, etc.) avant P0–P2.** Sinon on ajoute de la dette sur de la dette.
7. **Ne pas supprimer `banque-memoire/`.** C'est la mémoire du projet.

---

## 15. Calendrier réaliste (solo, temps partiel)

| Semaine | Objectif |
|---|---|
| 1 | P0 + P1 : le projet démarre et est protégé. |
| 2 | P2 : URLs unifiées, client HTTP unique. |
| 3 | P5 (tests) en parallèle de P3 (modèles). |
| 4 | P3 : services, nettoyage, Alembic. |
| 5 | P4 : Gemini, Mistral, OpenRouter. |
| 6 | P6 : frontend, état, composants. |
| 7+ | P7 si le courage et la bande passante le permettent. |

**Jalon majeur :** fin de la semaine 2, le projet doit être **démontrable sans bug bloquant**. C'est le point de non-retour : si ce jalon est atteint, le reste est de l'amélioration continue.

---

## 16. Indicateurs de succès

| Indicateur | Avant | Après P0–P6 |
|---|---|---|
| Tests backend | 0/18 | ≥ 15 tests verts |
| Routes authentifiées | 1 | 100 % (hors `/status`) |
| Conventions d'URL | 3 | 1 |
| Clients HTTP frontend | 8+ | 1 |
| Modèles IA codés en dur | 4 | 0 |
| `print()` backend | ~10 | 0 |
| `console.log` frontend | 84 | 0 (hors logger conditionnel) |
| Temps de démarrage | manuel, fragile | tmux, reproductible |
| Documentation | partielle/obsolète | à jour |

---

## 17. Conclusion

La refactorisation n'est pas un grand soir. C'est une séquence de petites victoires :

1. **Le projet démarre** (P0).
2. **Le projet est protégé** (P1).
3. **Le projet parle une seule langue** (P2).
4. **Le projet est structuré** (P3).
5. **Le projet est à jour côté IA** (P4).
6. **Le projet est testé** (P5).
7. **Le projet est confortable** (P6).

Les phases 0 à 2 représentent **moins d'une semaine** et éliminent l'essentiel des bugs bloquants. C'est par là qu'il faut commencer.
