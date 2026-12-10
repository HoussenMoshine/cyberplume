# 08 — Référence API et données

**Objet :** documenter toutes les routes, les schémas et le schéma physique de la base, dans l'état actuel du code.

> **Avertissement :** l'authentification n'est appliquée que sur **deux** routes (`/models/{provider}` et `/generate/text`). Les autres sont ouvertes. Voir `03-securite.md`. Ce document décrit le comportement réel, pas le comportement cible.

---

## 1. Conventions

| Élément | Valeur |
|---|---|
| Base URL (dev) | `http://127.0.0.1:8080` |
| Base URL (frontend via proxy) | `/api` (réécrit par Vite) |
| Format | JSON, sauf upload et exports |
| En-tête d'auth | `x-api-key: <API_KEY>` |
| Documentation interactive | `GET /docs` (Swagger), `GET /redoc` |
| Version | `0.1.0` |

### Authentification réelle

| Route | Vérifie `x-api-key` ? |
|---|---|
| `GET /models/{provider}` | **Oui** |
| `POST /generate/text` | **Oui** |
| Toutes les autres | **Non** |

### Codes d'erreur utilisés

| Code | Signification |
|---|---|
| `200` | Succès. |
| `201` | Création. |
| `204` | Suppression réussie, sans corps. |
| `400` | Requête invalide, provider non supporté. |
| `401` | Clé API invalide (routes protégées). |
| `404` | Ressource introuvable, clé provider absente. |
| `422` | Validation Pydantic échouée. |
| `500` | Erreur interne. |
| `501` | Analyse NLP indisponible (spaCy absent). |
| `503` | Service IA indisponible. |

---

## 2. Tableau complet des routes

### Méta

| Méthode | Chemin | Auth | Description |
|---|---|---|---|
| `GET` | `/` | Non | Message de bienvenue. |
| `GET` | `/status` | Non | Statut, version, providers configurés. |
| `GET` | `/docs` | Non | Swagger UI. |
| `GET` | `/openapi.json` | Non | Schéma OpenAPI. |

### Projets

| Méthode | Chemin | Auth | Description |
|---|---|---|---|
| `POST` | `/projects` | Non | Créer un projet. |
| `GET` | `/projects` | Non | Lister les projets. |
| `GET` | `/projects/{project_id}` | Non | Lire un projet. |
| `PUT` | `/projects/{project_id}` | Non | Modifier un projet. |
| `DELETE` | `/projects/{project_id}` | Non | Supprimer un projet. |
| `DELETE` | `/projects/batch` | Non | Supprimer plusieurs projets. |

### Chapitres

| Méthode | Chemin | Auth | Description |
|---|---|---|---|
| `POST` | `/projects/{project_id}/chapters` | Non | Créer un chapitre. |
| `GET` | `/projects/{project_id}/chapters` | Non | Lister les chapitres d'un projet. |
| `GET` | `/chapters/{chapter_id}` | Non | Lire un chapitre. |
| `PUT` | `/chapters/{chapter_id}` | Non | Modifier un chapitre. |
| `DELETE` | `/chapters/{chapter_id}` | Non | Supprimer un chapitre. |
| `DELETE` | `/chapters/batch-delete` | Non | Supprimer plusieurs chapitres. |
| `POST` | `/projects/{project_id}/chapters/reorder` | Non | Réordonner les chapitres. |
| `POST` | `/chapters/{chapter_id}/generate-summary` | Non | Générer et stocker un résumé. |

### Personnages

| Méthode | Chemin | Auth | Description |
|---|---|---|---|
| `POST` | `/api/characters/` | Non | Créer un personnage. |
| `GET` | `/api/characters/` | Non | Lister les personnages. |
| `GET` | `/api/characters/{character_id}` | Non | Lire un personnage. |
| `PUT` | `/api/characters/{character_id}` | Non | Modifier un personnage. |
| `DELETE` | `/api/characters/{character_id}` | Non | Supprimer un personnage. |
| `POST` | `/api/characters/generate` | Non | Générer un personnage via IA. |

### Scènes

| Méthode | Chemin | Auth | Description |
|---|---|---|---|
| `POST` | `/chapters/{chapter_id}/scenes/` | Non | Créer une scène. |
| `GET` | `/chapters/{chapter_id}/scenes/` | Non | Lister les scènes d'un chapitre. |
| `GET` | `/scenes/{scene_id}` | Non | Lire une scène. |
| `PUT` | `/scenes/{scene_id}` | Non | Modifier une scène. |
| `DELETE` | `/scenes/{scene_id}` | Non | Supprimer une scène. |
| `POST` | `/scenes/{scene_id}/characters/{character_id}` | Non | Lier un personnage. |
| `DELETE` | `/scenes/{scene_id}/characters/{character_id}` | Non | Délier un personnage. |
| `POST` | `/chapters/{chapter_id}/scenes/reorder` | Non | Réordonner les scènes. |

### Export

| Méthode | Chemin | Auth | Format |
|---|---|---|---|
| `GET` | `/chapters/{chapter_id}/export/docx` | Non | DOCX |
| `GET` | `/chapters/{chapter_id}/export/pdf` | Non | PDF |
| `GET` | `/chapters/{chapter_id}/export/txt` | Non | TXT |
| `GET` | `/chapters/{chapter_id}/export/epub` | Non | EPUB |
| `GET` | `/projects/{project_id}/export/docx` | Non | DOCX |
| `GET` | `/projects/{project_id}/export/pdf` | Non | PDF |
| `GET` | `/projects/{project_id}/export/txt` | Non | TXT |
| `GET` | `/projects/{project_id}/export/epub` | Non | EPUB |

### Analyse

| Méthode | Chemin | Auth | Description |
|---|---|---|---|
| `POST` | `/analyze/consistency` | Non | Analyse spaCy d'un projet. |
| `POST` | `/chapters/{chapter_id}/analyze-content` | Non | Analyse IA d'un chapitre. |
| `POST` | `/api/style/analyze-upload` | Non | Analyse de style par upload. |

### Idées

| Méthode | Chemin | Auth | Description |
|---|---|---|---|
| `POST` | `/ideas/scene/generate` | Non | Générer des idées de scènes. |

### Clés API

| Méthode | Chemin | Auth | Description |
|---|---|---|---|
| `GET` | `/api-keys-config/status` | Non | Statut des clés (sans les valeurs). |
| `POST` | `/api-keys-config/{provider_name}` | Non | Créer ou mettre à jour une clé. |
| `DELETE` | `/api-keys-config/{provider_name}` | Non | Supprimer une clé. |

### IA

| Méthode | Chemin | Auth | Description |
|---|---|---|---|
| `GET` | `/models/{provider}` | **Oui** | Lister les modèles disponibles. |
| `POST` | `/generate/text` | **Oui** | Générer du texte. |

---

## 3. Détail des routes

### 3.1 `GET /status`

**Réponse 200 :**

```json
{
  "status": "ok",
  "version": "0.1.0",
  "debug": true,
  "providers_configured": {
    "gemini": true,
    "mistral": true,
    "openrouter": true
  },
  "api_key_set": true
}
```

`providers_configured` vient de la base (`api_keys`), pas du `.env`.

---

### 3.2 Projets

#### `POST /projects`

**Corps :**

```json
{
  "title": "Mon roman",
  "description": "Un roman d'aventure"
}
```

**Réponse 201 :**

```json
{
  "id": 1,
  "title": "Mon roman",
  "description": "Un roman d'aventure",
  "chapters": []
}
```

#### `GET /projects`

**Paramètres :** `skip` (défaut 0), `limit` (défaut 100).

**Réponse 200 :** liste de `ProjectRead`, avec les chapitres triés par `order`.

#### `GET /projects/{project_id}`

**Réponse 200 :** un `ProjectRead`. **404** si absent.

#### `PUT /projects/{project_id}`

**Corps :** `{ "title": "...", "description": "..." }` (champs optionnels).

**Réponse 200 :** le projet mis à jour.

#### `DELETE /projects/{project_id}`

**Réponse 204.** Supprime aussi les chapitres (cascade).

#### `DELETE /projects/batch`

**Corps :**

```json
{ "ids": [1, 2] }
```

**Réponse 204.**

> **Bug connu :** cette route est déclarée **après** `DELETE /projects/{project_id}`. FastAPI tente de convertir `"batch"` en entier et renvoie **422** au lieu d'exécuter la suppression groupée. Vérifié :

```text
DELETE /projects/batch -> 422
{"detail":[{"type":"int_parsing","loc":["path","project_id"],...}]}
```

**Correctif :** déclarer `/projects/batch` **avant** `/projects/{project_id}`.

---

### 3.3 Chapitres

#### `POST /projects/{project_id}/chapters`

**Corps :**

```json
{
  "title": "Chapitre 1",
  "content": "<p>Texte…</p>",
  "pov_character_id": null,
  "order": 1,
  "summary": null
}
```

**Réponse 201 :** `ChapterRead`.

#### `GET /projects/{project_id}/chapters`

**Réponse 200 :** liste de `ChapterReadBasic` (sans `content`, avec `summary` et `scenes`).

#### `GET /chapters/{chapter_id}`

**Réponse 200 :** `ChapterRead` complet (avec `content` et `scenes`). **404** si absent.

#### `PUT /chapters/{chapter_id}`

**Corps :** champs optionnels `title`, `content`, `pov_character_id`, `order`, `summary`.

**Réponse 200 :** `ChapterRead`.

#### `DELETE /chapters/{chapter_id}`

**Réponse 204.**

#### `DELETE /chapters/batch-delete`

**Corps :** `{ "ids": [1, 2] }`.

**Réponse 204.**

> **Même bug d'ordre** que `/projects/batch` : `"batch-delete"` est interprété comme un `chapter_id`, d'où un **422**. Vérifié.

#### `POST /projects/{project_id}/chapters/reorder`

**Corps :**

```json
{ "ordered_ids": [3, 1, 2] }
```

**Réponse 204.**

#### `POST /chapters/{chapter_id}/generate-summary`

**Corps :**

```json
{
  "provider": "gemini",
  "model": "gemini-2.5-flash"
}
```

**Réponse 200 :** `ChapterRead` avec le champ `summary` rempli.

**Comportement :** récupère la clé (base puis `.env`), crée l'adaptateur, envoie le texte du chapitre, stocke le résumé.

> **Bug connu :** le prompt contient des balises HTML échappées (`&lt;instruction&gt;`) au lieu de `<instruction>`. Les modèles le comprennent généralement, mais c'est sale. Voir `02`.

---

### 3.4 Personnages

#### `POST /api/characters/`

**Corps :**

```json
{
  "name": "Alice",
  "description": "Une héroïne brave",
  "backstory": "A perdu ses parents"
}
```

**Réponse 201 :** `CharacterRead`.

#### `GET /api/characters/`

**Paramètres :** `skip`, `limit`.

**Réponse 200 :** liste de `CharacterRead`, chaque personnage incluant ses scènes.

#### `GET /api/characters/{character_id}`

**Réponse 200 :** `CharacterRead`. **404** si absent.

#### `PUT /api/characters/{character_id}`

**Corps :** champs optionnels `name`, `description`, `backstory`.

**Réponse 200 :** `CharacterRead`.

#### `DELETE /api/characters/{character_id}`

**Réponse 204.**

#### `POST /api/characters/generate`

**Corps :**

```json
{
  "provider": "mistral",
  "model": "mistral-small-latest",
  "style": "creatif",
  "prompt_details": "Une pirate au grand cœur",
  "ethnicity": "malgache",
  "gender": "femme",
  "approx_age": "30",
  "nationality": "malgache",
  "job": "capitaine",
  "clothing": "veste de cuir"
}
```

**Réponse 200 :**

```json
{
  "name": "…",
  "description": "…",
  "backstory": "…",
  "raw_response": "…"
}
```

---

### 3.5 Scènes

#### `POST /chapters/{chapter_id}/scenes/`

**Corps :**

```json
{
  "title": "La tempête",
  "content": "<p>…</p>",
  "order": 1
}
```

**Réponse 201 :** `SceneRead`.

#### `GET /chapters/{chapter_id}/scenes/`

**Réponse 200 :** liste de `SceneRead`.

#### `GET /scenes/{scene_id}`

**Réponse 200 :** `SceneRead`.

#### `PUT /scenes/{scene_id}`

**Corps :** `title`, `content`, `order` (optionnels).

**Réponse 200 :** `SceneRead`.

#### `DELETE /scenes/{scene_id}`

**Réponse 204.**

#### `POST /scenes/{scene_id}/characters/{character_id}`

**Réponse 200 :** `SceneRead` avec le personnage lié.

#### `DELETE /scenes/{scene_id}/characters/{character_id}`

**Réponse 200 :** `SceneRead` sans le personnage.

#### `POST /chapters/{chapter_id}/scenes/reorder`

**Corps :** `{ "ordered_ids": [...] }`.

**Réponse 204.**

> **État réel :** aucune scène en base, pas d'interface complète. Ces routes sont fonctionnelles mais peu utilisées.

---

### 3.6 Export

Toutes les routes renvoient un fichier avec `Content-Disposition: attachment`.

| Route | Media type | Nom de fichier |
|---|---|---|
| `…/export/docx` | `application/vnd.openxmlformats-officedocument.wordprocessingml.document` | `<titre>_docx.docx` |
| `…/export/pdf` | `application/pdf` | `<titre>_pdf.pdf` |
| `…/export/txt` | `text/plain; charset=utf-8` | `<titre>_txt.txt` |
| `…/export/epub` | `application/epub+zip` | `<titre>_epub.epub` |

Le nom est nettoyé par `create_safe_filename` : seuls les caractères alphanumériques, `_` et `-` sont conservés, longueur limitée à 100.

**Non disponible :** ODT, Markdown, malgré ce qu'annonce le README.

---

### 3.7 Analyse

#### `POST /analyze/consistency`

**Corps :**

```json
{ "project_id": 1 }
```

**Réponse 200 :**

```json
{
  "project_id": 1,
  "total_chapters": 4,
  "total_words": 12000,
  "entities": [
    { "text": "alice", "label": "PER", "count": 42 }
  ],
  "warnings": []
}
```

**501** si spaCy n'est pas disponible.

#### `POST /chapters/{chapter_id}/analyze-content`

**Corps :**

```json
{
  "provider": "gemini",
  "model": "gemini-2.5-flash"
}
```

**Réponse 200 :**

```json
{
  "chapter_id": 1,
  "stats": { "word_count": 1500 },
  "suggestions": [
    {
      "original_text": "Il sont aller",
      "suggested_text": "Ils sont allés",
      "start_index": 10,
      "end_index": 24,
      "comment": null
    }
  ],
  "raw_response": null
}
```

> **Incohérence de schéma :** le prompt demande `explanation` et `suggestion_type`, mais le modèle `Suggestion` attend `comment`. Les champs `explanation` et `suggestion_type` sont donc ignorés, et `comment` reste `null`. Le frontend ne peut pas afficher l'explication.

> **Bug connu :** la recherche du modèle par défaut utilise des champs `Settings` inexistants (`gemini_analysis_model_name`, etc.), donc `model_name_to_use` reste `None` et l'adaptateur utilise son défaut. Ce n'est pas bloquant, mais c'est du code mort.

#### `POST /api/style/analyze-upload`

**Type :** `multipart/form-data`, champ `file`.

**Formats acceptés :** PDF, DOCX, ODT, TXT (selon l'extension).

**Réponse 200 :**

```json
{ "analyzed_style": "…" }
```

> **Bug connu n°1 :** côté frontend, l'appel `/api/style/analyze-upload` passe par le proxy Vite qui supprime `/api`, devenant `/style/analyze-upload`, alors que le backend expose `/api/style/analyze-upload` → **404**.

> **Bug connu n°2 :** le frontend lit `data.style_description` (`useAIActions.js`), alors que le backend renvoie `analyzed_style`. Même si l'URL était corrigée, la description serait `undefined`.

---

### 3.8 Idées de scènes

#### `POST /ideas/scene/generate`

**Corps :**

```json
{
  "ai_provider": "gemini",
  "model": "gemini-2.5-flash",
  "genre": "fantasy",
  "main_theme": "la quête de soi",
  "key_elements": ["forêt", "prophétie"],
  "writing_style": "poetique",
  "tone": "sombre",
  "number_of_ideas": 3,
  "story_context": "…",
  "temperature": 0.7
}
```

**Réponse 200 :**

```json
{ "ideas": ["…", "…", "…"] }
```

**Contraintes :** `number_of_ideas` entre 1 et 10 ; `temperature` entre 0 et 1.

---

### 3.9 Clés API

#### `GET /api-keys-config/status`

**Réponse 200 :**

```json
[
  { "id": 1, "provider_name": "gemini", "has_key_set": true },
  { "id": 4, "provider_name": "mistral", "has_key_set": true },
  { "id": 3, "provider_name": "openrouter", "has_key_set": true }
]
```

Ne renvoie **jamais** la clé.

#### `POST /api-keys-config/{provider_name}`

**Providers :** `gemini`, `mistral`, `openrouter`.

**Corps :**

```json
{ "api_key": "sk-..." }
```

**Réponse 200 :** `ApiKeyRead` avec `has_key_set: true`.

La clé est chiffrée avec Fernet avant stockage.

#### `DELETE /api-keys-config/{provider_name}`

**Réponse 204.** **404** si aucune clé.

---

### 3.10 Modèles IA

#### `GET /models/{provider}`

**En-tête obligatoire :** `x-api-key`.

**Providers :** `gemini`, `mistral`, `openrouter`.

**Réponse 200 :**

```json
{
  "provider": "gemini",
  "status": "active",
  "key_source": "database",
  "models": [
    {
      "id": "models/gemini-2.5-flash",
      "name": "Gemini 2.5 Flash",
      "description": "…",
      "version": "…"
    }
  ]
}
```

**401** si la clé est absente ou invalide. **400** si le provider n'est pas supporté. **404** si aucune clé provider n'est configurée.

> Les identifiants de modèles varient selon le provider et le temps. Ne pas les coder en dur côté frontend.

---

### 3.11 Génération de texte

#### `POST /generate/text`

**En-tête obligatoire :** `x-api-key`.

**Corps :**

```json
{
  "provider": "gemini",
  "model": "gemini-2.5-flash",
  "style": "creatif",
  "prompt": "Le vent se leva…",
  "action": "continuer",
  "current_text": "…",
  "custom_style_description": null,
  "character_context": [
    { "name": "Alice", "description": "…" }
  ],
  "scene_goal": null,
  "characters": null,
  "key_elements": null,
  "plot_context": null,
  "previous_summary": null
}
```

**Actions reconnues :**

| Action | Effet |
|---|---|
| `continuer` | Écrire la suite directe. |
| `reformuler` | Reformuler le texte. |
| `raccourcir` | Raccourcir. |
| `développer` | Développer. |
| `generer_dialogue` | Écrire un dialogue. |
| `generer_personnage` | Utiliser le prompt fourni tel quel. |
| `generer_scene` | Écrire une ébauche de scène. |
| `generer_idees_scene` | Utiliser le prompt fourni tel quel. |
| autre / absent | Suggestion créative par défaut. |

**Réponse 200 :**

```json
{
  "generated_text": "…",
  "raw_response": null
}
```

**Erreurs :** 401 (clé), 400 (provider), 404 (clé provider absente), 500 (erreur IA).

---

## 4. Schémas Pydantic

### Projet / chapitre

```text
ProjectCreate        { title: str, description?: str }
ProjectUpdate        { title?: str, description?: str }
ProjectRead          { id, title, description?, chapters: ChapterReadBasic[] }

ChapterBase          { title: str, content?: str, pov_character_id?: int,
                       order?: int, summary?: str }
ChapterCreate        { ...ChapterBase, project_id: int }
ChapterCreateNoProjectId { ...ChapterBase }
ChapterUpdate        { title?, content?, pov_character_id?, order?, summary? }
ChapterReadBasic     { id, title, project_id, order, summary?, scenes: SceneRead[] }
ChapterRead          { id, title, content?, project_id, pov_character_id?,
                       order, summary?, scenes: SceneRead[] }
```

### Personnage / scène

```text
CharacterBase        { name: str, description?: str, backstory?: str }
CharacterCreate      { ...CharacterBase }
CharacterUpdate      { name?, description?, backstory? }
CharacterRead        { id, name, description?, backstory?, scenes: SceneRead[] }

SceneBase            { title: str, content?: str, order?: int }
SceneCreate          { ...SceneBase }
SceneUpdate          { title?, content?, order? }
SceneRead            { id, title, content?, order?, chapter_id,
                       characters: CharacterRead[] }
```

### IA

```text
CharacterGenerateRequest {
  provider: str, model?: str, style?: str, prompt_details?: str,
  ethnicity?: str, gender?: str, approx_age?: str, nationality?: str,
  job?: str, clothing?: str
}
CharacterGenerateResponse { name, description?, backstory?, raw_response }

SceneIdeaRequest {
  ai_provider: str, model?: str, genre: str, main_theme: str,
  key_elements: str[] = [], writing_style?: str, tone?: str,
  number_of_ideas: 1..10 = 3, story_context?: str,
  temperature: 0..1 = 0.7
}
SceneIdeaResponse { ideas: str[] }

GenerationRequest {
  provider: str, model?: str, style?: str, prompt: str, action: str,
  current_text?: str, custom_style_description?: str,
  character_context?: CharacterContext[], scene_goal?: str,
  characters?: str[], key_elements?: str, plot_context?: str,
  previous_summary?: str
}
GenerationResponse { generated_text: str, raw_response?: str }
CharacterContext { name: str, description?: str }
```

### Analyse

```text
EntityInfo { text: str, label: str, count: int }
ConsistencyAnalysisResponse { project_id, total_chapters, total_words,
                              entities: EntityInfo[], warnings: str[] }

Suggestion { original_text: str, suggested_text: str,
             start_index: int, end_index: int, comment?: str }
ChapterAnalysisStats { word_count: int }
ChapterAnalysisResponse { chapter_id, stats, suggestions: Suggestion[],
                          raw_response?: str }
```

> **Incohérence :** le prompt d'analyse demande `explanation` et `suggestion_type`, absents du schéma `Suggestion`. Voir §3.7.

### Clés API

```text
ApiKeyBase   { provider_name: str }
ApiKeyCreate { ...ApiKeyBase, api_key: str }
ApiKeyUpdate { api_key: str }
ApiKeyRead   { id, provider_name, has_key_set: bool }
```

### Divers

```text
DeleteBatchSchema { ids: int[] }
ReorderItemsSchema { ordered_ids: int[] }
SummaryGenerateRequest { provider: str, model?: str }
```

---

## 5. Schéma physique de la base

Fichier : `instance/cyberplume.db` (SQLite).

### `projects`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | INTEGER | PK |
| `title` | VARCHAR(100) | NOT NULL |
| `description` | TEXT | NULL |

### `chapters`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | INTEGER | PK |
| `title` | VARCHAR(100) | NOT NULL |
| `content` | TEXT | NULL |
| `project_id` | INTEGER | FK → `projects.id` |
| `pov_character_id` | INTEGER | FK → `characters.id` |
| `order` | INTEGER | NOT NULL, défaut 0 |
| `summary` | TEXT | NULL |

### `characters`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | INTEGER | PK |
| `name` | VARCHAR(100) | NOT NULL |
| `description` | TEXT | NULL |
| `backstory` | TEXT | NULL |

> Le champ `project_id` est commenté dans le modèle : les personnages ne sont **pas** rattachés à un projet.

### `scenes`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | INTEGER | PK |
| `title` | VARCHAR(100) | NOT NULL |
| `content` | TEXT | NULL |
| `order` | INTEGER | défaut 0 |
| `chapter_id` | INTEGER | FK → `chapters.id` |

### `scene_character_association`

| Colonne | Type | Contraintes |
|---|---|---|
| `scene_id` | INTEGER | PK, FK → `scenes.id` |
| `character_id` | INTEGER | PK, FK → `characters.id` |

### `scene_characters` (table héritée)

Même structure, **non utilisée par le modèle SQLAlchemy**. Vestige d'un renommage. À supprimer après migration.

### `api_keys`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | INTEGER | PK |
| `provider_name` | VARCHAR(50) | NOT NULL |
| `encrypted_api_key` | VARCHAR(512) | NULL |

### `alembic_version`

| Colonne | Type |
|---|---|
| `version_num` | VARCHAR(32) PK |

### Données constatées (26/11/2026)

| Table | Lignes |
|---|---:|
| `projects` | 2 |
| `chapters` | 4 |
| `characters` | 3 |
| `api_keys` | 3 |
| `scenes` | 0 |
| `scene_character_association` | 0 |
| `scene_characters` | 0 |

---

## 6. Relations

```text
Project 1 ──── N Chapter
Chapter 1 ──── N Scene
Character N ── N Scene   (scene_character_association)
Chapter N ──── 1 Character (pov_character, optionnel)
ApiKey   1 ──── 1 provider (gemini | mistral | openrouter)
```

---

## 7. Formats d'export

| Format | Bibliothèque | Remarque |
|---|---|---|
| DOCX | `python-docx` | Conversion HTML → paragraphes. |
| PDF | `xhtml2pdf` | Conversion HTML → PDF. |
| TXT | `html2text` | HTML → texte brut. |
| EPUB | `EbookLib` | Chapitres concaténés. |

**Non implémentés :** ODT, Markdown.

---

## 8. Contrat des providers IA

| Provider | SDK actuel | SDK cible | Modèle par défaut actuel |
|---|---|---|---|
| Gemini | `google-generativeai` 0.8.4 | `google-genai` 2.33 | `gemini-1.5-flash-latest` |
| Mistral | `mistralai` 1.7.0 | `mistralai` 3.9 | `mistral-medium` (config) / `mistral-small-latest` (adaptateur) |
| OpenRouter | `requests` | `httpx` ou `openai` 3.x | `openai/gpt-3.5-turbo` |

### Récupération des clés

Ordre appliqué :

1. base de données (`api_keys`, déchiffrée avec Fernet) ;
2. fallback `backend/.env` (`GEMINI_API_KEY`, etc.).

Si aucune clé : **404** avec un message explicite.

### Construction des prompts

Chaque adaptateur :

1. injecte le contexte personnages si l'action est pertinente ;
2. adapte le prompt selon l'action ;
3. ajoute l'instruction de style (standard ou personnalisé) ;
4. appelle le provider.

Cette logique est **dupliquée** dans les trois adaptateurs. Voir `02` et `04`.

---

## 9. Notes sur les incohérences d'URL

Le backend expose trois familles de préfixes :

- `/projects`, `/chapters`, `/scenes`, `/analyze`, `/export`, `/generate` ;
- `/api/characters`, `/api/style` ;
- `/ideas`, `/api-keys-config`.

Le proxy Vite réécrit `/api` → `''`. Donc :

| Appel frontend | Chemin backend | Résultat |
|---|---|---|
| `/api/projects` | `/projects` | OK |
| `/api/chapters/1` | `/chapters/1` | OK |
| `/api/analyze/consistency` | `/analyze/consistency` | OK |
| `/api/generate/text` | `/generate/text` | OK |
| `/api/style/analyze-upload` | `/style/analyze-upload` | **404** |
| `/api/characters/` | `/characters/` | **404** |

**Cible :** tout sous `/api`, sans rewrite. Voir `06`, phase 2.

---

## 10. Résumé des bugs API

| Route | Bug | Impact |
|---|---|---|
| `DELETE /projects/batch` | Route masquée par `/{project_id}` | 422, suppression groupée impossible. |
| `DELETE /chapters/batch-delete` | Idem | 422. |
| `POST /api/style/analyze-upload` | Proxy retire `/api` | 404 côté frontend. |
| `POST /api/style/analyze-upload` | Le frontend lit `style_description`, le backend renvoie `analyzed_style` | Description `undefined`. |
| `POST /chapters/{id}/analyze-content` | `Suggestion.comment` au lieu de `explanation` | Explication perdue. |
| `POST /chapters/{id}/analyze-content` | Champs `Settings` inexistants | Modèle par défaut ignoré. |
| `POST /chapters/{id}/generate-summary` | Balises HTML échappées | Prompt dégradé. |
| Toutes sauf deux | Pas d'authentification | Faille critique. |
| `/models/{provider}` | Modèles codés en dur côté frontend | Modèles périmés. |

---

## 11. Ce qu'il faudra mettre à jour après refactorisation

- [ ] Toutes les routes sous `/api`.
- [ ] Authentification globale.
- [ ] Correction de l'ordre des routes batch.
- [ ] Schéma `Suggestion` aligné sur le prompt (`explanation`, `type`).
- [ ] Suppression de la table `scene_characters`.
- [ ] Modèles par défaut lus depuis le listing.
- [ ] Documentation OpenAPI enrichie d'exemples.
- [ ] Ce fichier mis à jour avec les nouvelles routes.
