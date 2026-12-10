# 02 — Architecture et qualité du code

**Objet :** décrire l'architecture réelle (pas celle du README), inventorier les dettes et les bugs avec des preuves vérifiables.

---

## 1. Architecture réelle

### Vue d'ensemble

```text
┌─────────────────────────────────────────────────────────────┐
│ Navigateur (localhost:5173)                                 │
│                                                             │
│  Vue 3 + Vuetify 3 + TipTap 2                               │
│  ├── App.vue (onglets : Éditeur, Personnages, Idées, Config)│
│  ├── composables/ (useProjects, useChapters, useAIActions…) │
│  └── config.js (apiUrl, apiKey, provider par défaut)        │
└───────────────┬─────────────────────────────────────────────┘
                │  fetch / axios
                │  deux chemins :
                │   A. relatif /api/...  → proxy Vite → backend
                │   B. absolu http://127.0.0.1:8080/... → CORS
                ▼
┌─────────────────────────────────────────────────────────────┐
│ FastAPI (localhost:8080)                                    │
│                                                             │
│  main.py                                                    │
│  ├── /status, /models/{provider}, /generate/text            │
│  ├── routers/projects.py      → /projects, /chapters        │
│  ├── routers/characters.py    → /api/characters             │
│  ├── routers/scenes.py        → /chapters/{id}/scenes       │
│  ├── routers/export.py        → /…/export/{format}          │
│  ├── routers/analysis.py      → /analyze, /…/analyze-content│
│  ├── routers/style.py         → /api/style                  │
│  ├── routers/ideas.py         → /ideas                      │
│  └── routers/api_keys_config  → /api-keys-config            │
│                                                             │
│  services/summary_service.py                                │
│  utils/text_extractor.py                                    │
│  ai_services/factory.py → Gemini | Mistral | OpenRouter     │
└───────────────┬─────────────────────────────────────────────┘
                │ SQLAlchemy synchrone
                ▼
┌─────────────────────────────────────────────────────────────┐
│ SQLite  instance/cyberplume.db                              │
│  projects, chapters, characters, scenes, api_keys           │
└─────────────────────────────────────────────────────────────┘
```

### Le problème central : trois conventions d'URL

Le backend n'a pas de préfixe global. Chaque routeur décide :

| Routeur | Préfixe |
|---|---|
| `projects` | aucun → `/projects` |
| `characters` | `/api/characters` |
| `style` | `/api/style` |
| `ideas` | monté avec `prefix="/ideas"` dans `main.py` |
| `api_keys_config` | `/api-keys-config` |
| `scenes`, `analysis`, `export` | aucun |

En parallèle, Vite réécrit `/api/*` en `/*`. Cette combinaison produit des routes qui marchent et d'autres qui ne peuvent pas marcher. C'est la source de bug la plus coûteuse du projet, parce qu'elle est **silencieuse** : le frontend reçoit un 404 générique.

**Correctif cible :** un seul préfixe `/api` côté backend (`APIRouter(prefix="/api")` ou montage global), et **aucune réécriture** dans le proxy Vite. Une seule base URL côté frontend.

---

## 2. Dettes backend

### 2.1 `models.py` mélange trois responsabilités

Le fichier contient :

- des schémas Pydantic de requête/réponse (`ProjectCreate`, `ChapterRead`, `Suggestion`…) ;
- des modèles SQLAlchemy (`Project`, `Chapter`, `Character`, `Scene`, `ApiKey`) ;
- des schémas d'analyse et d'IA.

Conséquences :

- les imports créent des dépendances circulaires potentielles ;
- les forward references sont contournées par des **hacks** :

```python
CharacterRead.model_fields.update(SceneRead.model_fields)  # ligne ~91
SceneRead.model_fields.update(CharacterRead.model_fields)  # ligne ~127
```

Ces lignes **modifient le dictionnaire de champs Pydantic** pour simuler une résolution de référence. C'est fragile, non documenté, et contraire à l'API Pydantic v2 (`model_rebuild()` est la bonne approche).

- Le module est difficile à tester isolément.

**Cible :** `models/` (SQLAlchemy) et `schemas/` (Pydantic), avec des `model_rebuild()` explicites ou des types `from __future__ import annotations`.

### 2.2 Deux tables d'association pour les scènes

Le schéma SQLite contient à la fois :

- `scene_character_association`
- `scene_characters`

Les deux sont vides. C'est le symptôme d'un renommage de table jamais migré. Il faut **une seule** table, et une migration Alembic qui supprime l'autre.

### 2.3 Base synchrone, tests asynchrones

`database.py` crée un engine **synchrone** (`create_engine`, `sessionmaker`). `requirements.txt` inclut `aiosqlite`, et `tests/conftest.py` crée un engine **asynchrone** (`create_async_engine`). Les deux mondes cohabitent mal.

Le résultat est visible : le harnais de test est cassé, et personne ne sait plus quel mode est censé être le bon.

**Décision recommandée :** rester **synchrone** (application locale, SQLite, aucun besoin de concurrence élevée), supprimer `aiosqlite` et réécrire les tests avec `TestClient` synchrone. C'est le choix le plus simple et le plus robuste pour ce projet.

### 2.4 Duplication des prompts et des styles

`STYLE_INSTRUCTIONS` est **copié à l'identique** dans :

- `ai_services/gemini_adapter.py`
- `ai_services/mistral_adapter.py`
- `ai_services/openrouter_adapter.py`

La construction du prompt (contexte personnages, style, action) est également répétée dans chaque adaptateur. Toute correction doit être faite trois fois, et les trois versions divergent déjà.

**Cible :** un module `ai_services/prompt_builder.py` unique, et un `STYLE_INSTRUCTIONS` partagé.

### 2.5 Gestion d'erreurs hétérogène

| Adaptateur | Comportement en cas d'erreur |
|---|---|
| Gemini | Lève une exception (`GoogleAPIError`). |
| Mistral | **Retourne une chaîne d'erreur** au lieu de lever. |
| OpenRouter | Lève ou retourne selon le chemin. |

Le routeur appelant ne peut donc pas traiter les erreurs de façon uniforme : parfois il reçoit `"Erreur: ..."` comme si c'était du texte généré.

**Cible :** une exception applicative unique (`AIProviderError`) et des messages normalisés.

### 2.6 `print()` au lieu de `logging`

On trouve des `print()` dans :

- `config.py` (avertissement Fernet) ;
- `crud_api_keys.py` (erreurs de déchiffrement) ;
- `summary_service.py` (traces de génération) ;
- `fromage.py`.

Le projet configure pourtant un logging via `log_config.yaml`. Les `print()` polluent la sortie et ne sont pas horodatés.

### 2.7 Code mort et branches jamais atteintes

- `main.py` : double import des mêmes routeurs (lignes 10 et 11).
- `main.py` : `last_access` et `RATE_LIMIT` déclarés, **jamais utilisés**.
- `main.py` : `uvicorn.run("main:app", ...)` avec un chemin de module incorrect si exécuté directement.
- `summary_service.py` : branche `generate_text` jamais atteinte (aucun adaptateur n'implémente `generate_text`), et fallback `"Résumé simulé"` jamais atteint.
- `analysis.py` : branche `hasattr(ai_service, 'generate_text')` jamais vraie.
- `analysis.py` : recherche de `default_model_key` / `fallback_model_key` dans `Settings`, alors que ces champs **n'existent pas**. `getattr` renvoie donc toujours `None`.
- `openrouter_adapter.py` : TODO sur la construction du prompt.
- `backend/fromage.py` : script d'essai isolé.
- `sys` : fichier vide à la racine.

### 2.8 Configuration

`backend/config.py` :

- utilise `class Config` (style Pydantic v1) au lieu de `model_config = SettingsConfigDict(...)` ;
- lit **uniquement** `backend/.env` ;
- génère une clé Fernet **éphémère** si `CYBERPLUME_FERNET_KEY` est absente, puis affiche un message. Si l'utilisateur ne la copie pas, les clés API stockées deviennent indéchiffrables au redémarrage suivant. C'est un piège silencieux.

Le `.env` racine contient `MISTRAL_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, mais **il n'est pas lu** par `config.py` (qui pointe vers `backend/.env`). Les providers fonctionnent aujourd'hui parce que les clés sont en base, pas grâce au `.env` racine. Un nouveau venu mettra ses clés au mauvais endroit.

### 2.9 Migrations

Alembic est présent, mais :

- une seule révision ;
- le schéma est surtout créé par `Base.metadata.create_all()` au démarrage ;
- les évolutions de colonnes ne sont pas couvertes.

**Cible :** `create_all()` uniquement pour les tests ; Alembic pour le schéma réel, avec une migration de baseline.

---

## 3. Dettes frontend

### 3.1 Pas de couche API unique

Les appels sont dispersés dans :

- `composables/useProjects.js` (fetch relatif) ;
- `composables/useChapters.js` (fetch relatif) ;
- `composables/useAIActions.js` (fetch relatif) ;
- `composables/useAnalysis.js` (fetch relatif) ;
- `composables/useAIModels.js` (fetch relatif) ;
- `composables/useSceneIdeas.js` (axios + `VITE_API_URL`) ;
- `components/CharacterManager.vue` (fetch + `config.apiUrl`) ;
- `components/ApiKeysManager.vue` (axios + `VITE_API_URL`).

Chaque fichier reconstruit ses en-têtes, son URL et sa gestion d'erreur. C'est la cause directe des incohérences d'URL.

**Cible :** `src/api/client.js` exposant `get/post/put/delete/upload`, avec :

- une base URL unique ;
- l'en-tête `x-api-key` injecté automatiquement ;
- une gestion d'erreur centralisée ;
- des fonctions par domaine (`projectsApi`, `chaptersApi`, `aiApi`).

### 3.2 `useSnackbar` ne partage pas son état

```js
export function useSnackbar() {
  const showSnackbar = ref(false);
  const snackbarMessage = ref('');
  // …
}
```

Chaque appel de `useSnackbar()` crée **de nouvelles refs**. Le composant qui affiche la snackbar et celui qui la déclenche ne partagent donc pas le même état, sauf s'ils utilisent la même instance retournée. Ce n'est pas un singleton, contrairement à `useTypography` ou `useCustomStyle` qui déclarent leurs refs au niveau module.

**Cible :** déclarer les refs au niveau module, comme `useTypography`.

### 3.3 État global implicite

`useChapterContent.js` maintient le chapitre actif dans des refs de module. La `banque-memoire/plan-refonte-etat-editeur.md` documente déjà une **race condition** lors du changement de chapitre (sauvegarde de l'ancien chapitre après chargement du nouveau). Le plan « Data Airlock » existe mais n'est pas complètement appliqué.

**Cible :** un store explicite (Pinia ou un composable unique) avec une machine à états `idle → loading → ready → saving`, et annulation des requêtes obsolètes (`AbortController`).

### 3.4 Très gros composants

| Composant | Taille approximative | Problème |
|---|---|---|
| `EditorComponent.vue` | ~458 lignes | Éditeur + toolbar + dialogues + raccourcis. |
| `ProjectManager.vue` | ~470 lignes | Navigation + sélection + export + analyses + suppression. |
| `CharacterManager.vue` | ~800 lignes | CRUD + génération + modèles + upload. |
| `ai-toolbar.vue` | ~399 lignes | Sélection provider/modèle + actions + état. |

Ce ne sont pas des tailles catastrophiques, mais elles mélangent affichage, appels réseau et règles métier. Un découpage en composants de présentation + composables métier améliorerait la testabilité.

### 3.5 84 `console.log` / `console.error`

Le code contient 84 occurrences de logs console dans 12 fichiers. Utile en développement, mais :

- fuite d'informations en production ;
- bruit dans la console ;
- pas de niveaux de log.

**Cible :** un petit module `logger.js` conditionné par `import.meta.env.DEV`.

### 3.6 Pas de TypeScript, pas de lint, pas de tests frontend

Le projet est en JavaScript pur. Ce n'est pas un défaut en soi, mais l'absence de :

- ESLint,
- Prettier,
- tests de composants (Vitest),

explique une partie des incohérences. Une migration TypeScript complète serait coûteuse et n'est **pas prioritaire**. En revanche, ESLint + Prettier sont peu coûteux et très rentables.

### 3.7 Accessibilité et clés de liste

Quelques composants utilisent `v-for` sans `:key` stable, et des `div` cliquables sans rôle ARIA. À traiter après la stabilisation, pas avant.

---

## 4. Inventaire des bugs vérifiés

| # | Sévérité | Bug | Preuve | Fichier |
|---|---|---|---|---|
| B1 | **Critique** | venv non relogeable : `pip`, `uvicorn`, `alembic` échouent | shebang vers `/mnt/serveur/serveur/cyberplume` inexistant | `venv/bin/*`, `venv/bin/activate` |
| B2 | **Critique** | Aucune authentification sur la majorité des routes | `GET /projects` → 200 sans en-tête | `backend/main.py`, `backend/routers/*` |
| B3 | **Critique** | Clé API exposée dans le bundle frontend | `VITE_API_KEY` injecté par Vite | `frontend/src/config.js` |
| B4 | **Élevée** | 18 tests sur 18 en erreur | `AsyncClient(app=app)` incompatible httpx 0.28 | `backend/tests/conftest.py` |
| B5 | **Élevée** | Upload d'analyse de style : 404 via le proxy **et** clé de réponse incohérente | `/api/style` réécrit en `/style` ; le frontend lit `style_description`, le backend renvoie `analyzed_style` | `frontend/vite.config.js`, `backend/routers/style.py`, `frontend/src/composables/useAIActions.js` |
| B6 | **Élevée** | URL de clés API incohérente selon `.env` | `VITE_API_URL` avec ou sans `/api` | `frontend/.env.example`, `config.js`, `ApiKeysManager.vue` |
| B7 | **Élevée** | CORS limité à `http://localhost:5173` | `allow_origins` unique | `backend/main.py` |
| B8 | **Moyenne** | Prompt de résumé contient `&lt;instruction&gt;` | balises HTML échappées envoyées au LLM | `backend/services/summary_service.py` |
| B9 | **Moyenne** | Modèle par défaut introuvable dans `Settings` | `getattr(settings, "gemini_analysis_model_name", None)` → `None` | `backend/routers/analysis.py` |
| B10 | **Moyenne** | Mistral retourne des chaînes d'erreur | `return f"Erreur…"` au lieu de `raise` | `backend/ai_services/mistral_adapter.py` |
| B11 | **Moyenne** | Deux tables d'association de scènes | schéma SQLite | `backend/models.py` |
| B12 | **Moyenne** | `useSnackbar` ne partage pas son état | refs créées à chaque appel | `frontend/src/composables/useSnackbar.js` |
| B13 | **Faible** | Double import des routeurs | lignes 10–11 | `backend/main.py` |
| B14 | **Faible** | Rate limiting déclaré mais inactif | variables jamais lues | `backend/main.py` |
| B15 | **Faible** | `@app.on_event("startup")` déprécié | avertissement FastAPI | `backend/main.py` |
| B16 | **Faible** | README annonce ODT/Markdown | pas de routes correspondantes | `README.md`, `routers/export.py` |
| B17 | **Faible** | `console.log` en production | 84 occurrences | `frontend/src/**` |
| B18 | **Faible** | Fichiers parasites (`sys`, `fromage.py`, `test_temp.db`) | présence à la racine | racine, `backend/` |

---

## 5. Ce qui est bien conçu et à préserver

Il ne faut pas jeter le bébé avec l'eau du bain.

1. **Le patron Factory pour l'IA** est une bonne idée. Il faut le garder, et simplement déplacer la construction des prompts dans un module partagé.
2. **Le chiffrement Fernet des clés API** est la bonne approche pour un stockage local.
3. **La séparation routers / services / adaptateurs** existe déjà ; il suffit de la renforcer.
4. **Les composables Vue** sont un bon découpage ; il manque une couche API et un état partagé cohérent.
5. **La `banque-memoire/`** contient des diagnostics précieux (race condition, Data Airlock, plans). À conserver et à transformer en documentation vivante.
6. **Le script de sauvegarde** est déjà indépendant du chemin du dépôt (commit récent). Bon réflexe.

---

## 6. Cible architecturale recommandée

```text
backend/
├── main.py                 # création de l'app, montage unique sous /api
├── config.py               # Settings + SettingsConfigDict
├── database.py             # engine synchrone, get_db, session
├── models/                 # SQLAlchemy uniquement
│   ├── project.py
│   ├── chapter.py
│   ├── character.py
│   └── scene.py
├── schemas/                # Pydantic uniquement
│   ├── project.py
│   ├── chapter.py
│   ├── character.py
│   ├── scene.py
│   └── ai.py
├── routers/
│   ├── projects.py
│   ├── chapters.py
│   ├── characters.py
│   ├── scenes.py
│   ├── export.py
│   ├── analysis.py
│   ├── style.py
│   ├── ideas.py
│   └── api_keys.py
├── services/
│   ├── summary_service.py
│   ├── export_service.py
│   └── analysis_service.py
├── ai/
│   ├── base.py             # AIAdapter + AIProviderError
│   ├── factory.py
│   ├── prompt_builder.py   # prompts + STYLE_INSTRUCTIONS partagés
│   ├── gemini.py
│   ├── mistral.py
│   └── openrouter.py
├── security.py             # dépendance verify_api_key
└── tests/
    ├── conftest.py
    ├── test_projects.py
    └── …
```

```text
frontend/src/
├── api/
│   ├── client.js           # fetch/axios unique + auth + erreurs
│   ├── projects.js
│   ├── chapters.js
│   ├── characters.js
│   └── ai.js
├── composables/            # état et logique, sans URL
├── components/             # présentation
├── stores/                 # état partagé explicite
└── config.js               # uniquement des constantes runtime
```

**Principe directeur :** une seule façon de faire chaque chose. Une URL, un client HTTP, un prompt, une exception, un logger.

---

## 7. Conclusion

L'architecture actuelle n'est pas mauvaise : elle est **inachevée et incohérente**. Les briques sont là, mais chaque nouvelle fonctionnalité a ajouté une convention au lieu d'en réutiliser une. La refactorisation doit donc être **conservatrice** : consolider, unifier, supprimer le code mort, et ne pas réécrire ce qui fonctionne.

Le détail des priorités et des efforts est dans [`06-plan-de-refactorisation.md`](./06-plan-de-refactorisation.md).
