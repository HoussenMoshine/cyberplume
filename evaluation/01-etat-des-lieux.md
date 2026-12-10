# 01 — État des lieux

**Date :** 26 novembre 2026  
**Objet :** photographie factuelle du dépôt, sans complaisance et sans modification.

---

## 1. Identité du projet

CyberPlume est une application locale d'aide à l'écriture : un éditeur riche (TipTap), une organisation en projets / chapitres / scènes / personnages, et une assistance IA multi-fournisseurs (Gemini, Mistral, OpenRouter).

| Élément | Valeur constatée |
|---|---|
| Dépôt | `git@github.com:HoussenMoshine/cyberplume.git` |
| Branche | `main` |
| Dernier commit | `c28e665` — « Rend les scripts de sauvegarde indépendants du chemin du dépôt » — 5 nov. 2026 |
| État du dépôt | propre (aucune modification non commitée) |
| Tags | aucun |
| Backend | 4 772 lignes Python |
| Frontend | 6 801 lignes JS/Vue |
| Base | SQLite `instance/cyberplume.db` |

Le commit le plus récent ne touche que les scripts de sauvegarde. Le cœur applicatif date de juin 2025. Autrement dit : **le dépôt est vivant, l'application ne l'est plus vraiment.**

---

## 2. Pile technique réelle

### Backend

| Composant | Version constatée | Remarque |
|---|---|---|
| Python (venv) | **3.10.12** | Le README annonce 3.11+. |
| FastAPI | 0.115.11 | Correct, mais utilise `@app.on_event`, déprécié. |
| SQLAlchemy | 2.0.39 | Mode synchrone, alors que les tests utilisent `create_async_engine`. |
| Pydantic | v2 | Mélangé à SQLAlchemy dans un seul fichier. |
| SQLite | fichier local | Pas de migrations complètes : une seule révision Alembic. |
| spaCy | 3.8.5 + `fr_core_news_md` | Modèle lourd présent dans le venv. |
| SDK IA | `google-generativeai`, `mistralai==1.7.0`, `openai==1.78.1` | Le premier est déprécié. |

### Frontend

| Composant | Version déclarée | Version installée | Remarque |
|---|---|---|---|
| Vue | `^3.3.4` | 3.5.14 | OK. |
| Vuetify | **`3.3.11` (épinglé)** | 3.3.11 | Très en retard sur la branche 3.x. |
| Vite | `^4.5.0` | 4.5.14 | Ancien, mais fonctionnel. |
| TipTap | `^2.12.0` | 2.12.0 | OK. |
| Axios | `^1.8.4` | 1.9.0 | OK. |
| Node (système) | — | v26.13.0 | Très récent par rapport à Vite 4. |

Le build de production **passe** (`vite build` : 6 591 modules transformés), avec un avertissement Sass sur l'API JS héritée.

---

## 3. Ce qui fonctionne réellement

Les constats ci-dessous viennent d'une sonde HTTP sur l'application importée, sans appel IA réel.

### Routes qui répondent

| Fonction | Route | État |
|---|---|---|
| Statut applicatif | `GET /status` | 200, expose les providers configurés. |
| Liste des projets | `GET /projects` | 200, renvoie les 2 projets. |
| Personnages | `GET /api/characters/` | 200, renvoie les 3 personnages. |
| Statut des clés API | `GET /api-keys-config/status` | 200, 3 providers avec clé. |
| Modèles IA | `GET /models/{provider}` | Protégé par `x-api-key`, fonctionnel. |
| Export | `/chapters/{id}/export/{docx,pdf,txt,epub}` | Routes présentes. |
| Génération de texte | `POST /generate/text` | Route présente. |
| Idées de scènes | `POST /ideas/scene/generate` | Route présente. |

### Données présentes dans la base

| Table | Lignes |
|---|---:|
| `projects` | 2 |
| `chapters` | 4 |
| `characters` | 3 |
| `api_keys` | 3 |
| `scenes` | 0 |
| `scene_character_association` | 0 |
| `scene_characters` | 0 |

**Lecture :** les projets, chapitres et personnages sont utilisés. Les **scènes ne le sont pas**. Deux tables d'association de scènes coexistent (`scene_character_association` et `scene_characters`), trace d'un changement de modèle jamais nettoyé.

### Ce qui a été vérifié par exécution

- L'application **s'importe** quand on fournit des doublures pour spaCy (le modèle français n'est pas chargé dans l'environnement de test).
- Le build frontend **passe**.
- Les routes principales **répondent**.
- Les tests, en revanche, **échouent tous** (voir §6).

---

## 4. Ce qui est cassé ou fragile

### 4.1 Le venv est non relogeable — bloquant

Le venv a été créé dans `/mnt/serveur/serveur/cyberplume/venv`, puis le dépôt a été déplacé vers `/mnt/serveur/Mes-projets-GitHub/cyberplume`.

Conséquences vérifiées :

```text
$ venv/bin/pip list
/bin/bash: venv/bin/pip : /mnt/serveur/serveur/cyberplume/venv/bin/python3 :
mauvais interpréteur: Aucun fichier ou dossier de ce nom
```

Les shebangs de `venv/bin/pip`, `venv/bin/uvicorn` et `venv/bin/alembic` pointent tous vers l'ancien chemin. `venv/bin/activate` définit aussi `VIRTUAL_ENV` vers l'ancien chemin.

`venv/bin/python` fonctionne encore (symlink vers `/usr/bin/python3`), et les paquets sont bien présents. Mais **tout ce qui passe par un script du venv échoue**, y compris le lancement prévu par `lancement-cyberplume.sh` (`source venv/bin/activate` puis `uvicorn ...`).

C'est la première cause de « le projet ne se lance plus ».

### 4.2 Les tests sont tous en erreur

```text
18 errors in 3.07s
TypeError: AsyncClient.__init__() got an unexpected keyword argument 'app'
```

`httpx` 0.28 a supprimé le paramètre `app=` du client. Le `conftest.py` utilise encore `AsyncClient(app=app, base_url="http://test")`. Les 18 tests de projets et chapitres échouent avant même d'exécuter une assertion.

Ce n'est pas un problème de code métier : c'est un problème de harnais de test. Mais tant qu'il n'est pas réparé, **aucune non-régression n'est possible**.

### 4.3 L'authentification n'est pas appliquée

Le frontend envoie `x-api-key` sur presque toutes ses requêtes. Le backend, lui, ne vérifie cette clé que dans `GET /models/{provider}`.

Vérifié : `GET /projects`, `GET /api/characters/` et `GET /api-keys-config/status` répondent **200 sans aucun en-tête**. N'importe quel processus local peut lire, modifier ou supprimer les données, et **écrire ou supprimer des clés API**.

Détail complet dans [`03-securite.md`](./03-securite.md).

### 4.4 Les URL d'API divergent

Trois conventions coexistent :

1. **Proxy Vite** : `/api/*` est réécrit en `/*` (`rewrite: path.replace(/^\/api/, '')`).
2. **`config.js`** : `apiUrl` vaut `http://127.0.0.1:8080` par défaut, sans `/api`.
3. **`.env.example`** : `VITE_API_URL=http://127.0.0.1:8080/api`, avec `/api`.

Selon le fichier `.env` réellement chargé, une même requête peut viser :

- `http://127.0.0.1:8080/api-keys-config/status` (correct),
- `http://127.0.0.1:8080/api/api-keys-config/status` (404),
- ou passer par le proxy et devenir `/style/analyze-upload` (404, car le backend expose `/api/style/analyze-upload`).

Cas concrets :

| Appel frontend | Chemin après proxy | Route backend | Résultat |
|---|---|---|---|
| `/api/projects` | `/projects` | `/projects` | OK |
| `/api/chapters/1` | `/chapters/1` | `/chapters/1` | OK |
| `/api/style/analyze-upload` | `/style/analyze-upload` | `/api/style/analyze-upload` | **404** |
| `/api/characters/` (si relatif) | `/characters/` | `/api/characters/` | **404** |
| `${VITE_API_URL}/api-keys-config` avec `.env.example` | `/api/api-keys-config` | `/api-keys-config` | **404** |

Le personnage passe aujourd'hui par `config.apiUrl` en absolu, ce qui évite le proxy mais déclenche du CORS si l'origine n'est pas exactement `http://localhost:5173`.

### 4.5 Le README surévalue l'état du produit

Le README annonce :

- Python 3.11+ → le venv est en 3.10.12 ;
- export **ODT et Markdown** → les routes n'exposent que DOCX, PDF, TXT et EPUB ;
- « Stabilité et fiabilité accrues » → les tests ne passent pas ;
- lancement Docker recommandé → les Dockerfile sont des configurations de **développement** (`--reload`, montage du code).

Ce n'est pas grave en soi, mais un nouveau venu perdra du temps.

### 4.6 Les scènes sont un chantier inachevé

Le backend expose un CRUD de scènes et deux tables d'association. La base contient **0 scène**. Le frontend n'a pas de gestionnaire de scènes complet ; il a un onglet « idées de scènes » (`SceneIdeasManager`), qui est un générateur d'idées, pas un éditeur de scènes.

Il faut décider : **finir les scènes** ou **les retirer du modèle**. Aujourd'hui, elles alourdissent le schéma sans servir.

---

## 5. Inventaire des modules

### Backend

| Fichier / dossier | Rôle | État |
|---|---|---|
| `backend/main.py` | Entrée FastAPI, CORS, routes racines | Fonctionne, mais contient du code mort. |
| `backend/config.py` | `Settings` Pydantic | Fonctionne ; génère une clé Fernet si absente. |
| `backend/models.py` | Schémas Pydantic **et** modèles SQLAlchemy | Dette majeure. |
| `backend/database.py` | Engine SQLite, `get_db`, `create_tables` | Fonctionne, synchrone. |
| `backend/crud_api_keys.py` | Chiffrement Fernet des clés | Fonctionne. |
| `backend/routers/projects.py` | Projets + chapitres | Fonctionne. |
| `backend/routers/characters.py` | Personnages + génération | Fonctionne. |
| `backend/routers/scenes.py` | Scènes | Présent, peu utilisé. |
| `backend/routers/export.py` | DOCX/PDF/TXT/EPUB | Fonctionne. |
| `backend/routers/analysis.py` | Cohérence spaCy + analyse IA | Fonctionne avec réserves. |
| `backend/routers/style.py` | Analyse de style par upload | **Cassé côté frontend** (proxy). |
| `backend/routers/ideas.py` | Idées de scènes | Fonctionne. |
| `backend/routers/api_keys_config.py` | CRUD des clés | Fonctionne, **non protégé**. |
| `backend/services/summary_service.py` | Résumé de chapitre | Fonctionne, prompt mal échappé. |
| `backend/ai_services/*` | Adaptateurs IA + factory | Duplication forte. |
| `backend/utils/text_extractor.py` | PDF/DOCX/ODT/TXT | Fonctionne. |
| `backend/alembic/` | Migrations | Une seule révision. |
| `backend/tests/` | Tests | **Tous en erreur**. |
| `backend/fromage.py` | Script d'essai Mistral | Code mort. |
| `backend/test_models.py`, `backend/test_characters.py` | Tests hors dossier | À déplacer. |

### Frontend

| Fichier / dossier | Rôle | État |
|---|---|---|
| `frontend/src/App.vue` | Coquille, onglets | Fonctionne. |
| `frontend/src/config.js` | Configuration runtime | Incohérent avec le proxy. |
| `frontend/src/composables/useProjects.js` | CRUD projets | Fonctionne via proxy. |
| `frontend/src/composables/useChapters.js` | CRUD chapitres | Fonctionne via proxy. |
| `frontend/src/composables/useChapterContent.js` | Chargement/sauvegarde | Fonctionne, mais state global fragile. |
| `frontend/src/composables/useAIActions.js` | Actions IA | **Upload de style cassé**. |
| `frontend/src/composables/useAIModels.js` | Liste des modèles | Fonctionne. |
| `frontend/src/composables/useAnalysis.js` | Analyses | Fonctionne via proxy. |
| `frontend/src/composables/useSceneIdeas.js` | Idées de scènes | Dépend de `VITE_API_URL`. |
| `frontend/src/composables/useCustomStyle.js` | Style personnalisé | State module global. |
| `frontend/src/composables/useTypography.js` | Taille de police | Fonctionne. |
| `frontend/src/composables/useSnackbar.js` | Notifications | **State non partagé** (chaque appel crée ses refs). |
| `frontend/src/components/EditorComponent.vue` | Éditeur | 458 lignes, gros composant. |
| `frontend/src/components/ProjectManager.vue` | Navigation projets | Gros composant, nombreuses responsabilités. |
| `frontend/src/components/CharacterManager.vue` | Personnages | URLs en absolu, CORS. |
| `frontend/src/components/ApiKeysManager.vue` | Clés API | URLs dépendantes de l'env. |
| `frontend/src/components/ai-toolbar.vue` | Barre IA | Fonctionne. |

### Fichiers parasites à la racine

| Fichier | Problème |
|---|---|
| `sys` | Fichier vide de 0 octet, probablement créé par erreur. |
| `test_temp.db` | Base de test laissée à la racine. |
| `setup.py` | Incomplet (Python ≥3.10, dépendances absentes), redondant avec `requirements.txt`. |
| `.pytest_cache/` | Cache commité ? Non, mais présent et encombrant. |
| `.roo/`, `.roorules` | Traces d'un ancien outil ; à archiver ou supprimer. |

---

## 6. Santé du dépôt

### Points positifs

- Le code est **lisible** et commenté en français.
- La séparation routers / services / adaptateurs existe déjà.
- Les adaptateurs IA suivent un **patron factory** exploitable.
- Le chiffrement des clés API est une vraie bonne intention.
- La `banque-memoire/` documente les décisions et les bugs passés : c'est une mine d'or pour ne pas refaire les mêmes erreurs.
- Le build frontend passe.
- Aucun secret n'est versionné (`.env` est ignoré).

### Points négatifs

- **Reproductibilité faible** : venv cassé, dépendances non figées, pas de `lock` backend.
- **Aucun test fiable**.
- **Pas de lint ni de formatage** automatisés.
- **Pas de CI**.
- **Duplication** des prompts et des instructions de style dans les trois adaptateurs.
- **Code mort** et correctifs empilés (`print`, TODO, branches jamais atteintes).
- **Modèles et schémas mélangés** dans un fichier de 400+ lignes.
- **Documentation contradictoire** entre README, `docs/` et l'état réel.

### Note de synthèse

> Le projet vaut la peine d'être sauvé, mais il faut arrêter d'ajouter des fonctionnalités tant que l'environnement, l'authentification et les tests ne sont pas revenus au vert.

---

## 7. Ce qu'il faut décider avant de refactoriser

Trois choix structurants conditionnent tout le plan :

1. **Scènes :** les finir ou les supprimer ? Recommandation : les **geler** (garder le code, retirer l'onglet et les tables inutilisées de l'UI) jusqu'à ce que le socle soit stable.
2. **Authentification :** mono-utilisateur local ou multi-utilisateur ? Recommandation : rester **mono-utilisateur local**, avec un jeton unique et une protection réelle des routes, pas de comptes.
3. **Distribution :** lancer depuis les sources (tmux) ou empaqueter (Docker / binaire) ? Recommandation : **tmux pour le développement**, Docker seulement pour la démonstration, et envisager un binaire plus tard.

Ces décisions sont reprises dans [`06-plan-de-refactorisation.md`](./06-plan-de-refactorisation.md).
