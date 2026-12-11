# CyberPlume - Votre Assistant d'Écriture Intelligent

![CyberPlume Logo](./docs/assets/logo.svg)

CyberPlume est une application d'aide à l'écriture **locale et mono-utilisateur** : un éditeur de texte riche (TipTap) pour écrire projets et chapitres, assisté par des modèles d'IA configurables (génération, idées de scènes, personnages, résumé, analyse de style). Tout tourne sur votre machine (`127.0.0.1`) : base SQLite locale, vos textes et vos clés API restent chez vous.

## Table des Matières

- [Fonctionnalités Clés](#fonctionnalités-clés)
- [Prérequis](#prérequis)
- [Installation manuelle (recommandée)](#installation-manuelle-recommandée)
- [Premier démarrage](#premier-démarrage)
- [Lancement au quotidien](#lancement-au-quotidien)
- [Docker (alternative)](#docker-alternative)
- [Sécurité](#sécurité)
- [Dépannage](#dépannage)
- [Développement](#développement)
- [Structure du projet](#structure-du-projet)
- [Soutenir CyberPlume](#soutenir-cyberplume)

## Fonctionnalités Clés

* **Éditeur de texte riche** (TipTap/Vuetify) : projets, chapitres, sauvegarde automatique et manuelle (`Ctrl+S`), thèmes clair/sombre.
* **Assistance IA contextuelle** : *Continuer*, *Dialogue*, *Reformuler*, *Raccourcir*, *Développer* (générations bornées en longueur, annulables), **idées de scènes complètes** (1 à 3 scènes rédigées, avec bouton d'arrêt), génération de fiches personnages.
* **Gestion de projet** : projets → chapitres → scènes, fiches personnages liées aux projets.
* **Fournisseurs IA flexibles** :
  * natifs : Google Gemini, Mistral AI, OpenRouter (SDK officiels `google-genai` / `mistralai`, OpenRouter en HTTP compatible) ;
  * **personnalisés sans code** : tout service exposant une API compatible OpenAI (`/v1/chat/completions`) — raccourcis intégrés pour OpenAI, DeepSeek, Groq, Together, xAI, Ollama/LM Studio/vLLM en local — à ajouter dans l'onglet **Configuration**, avec bouton *Tester* (listing des modèles en un clic). Voir [`docs/ajout-fournisseur-ia.md`](docs/ajout-fournisseur-ia.md) pour ajouter un fournisseur *natif* (avec code).
* **Clés API saisissables dans l'interface** (onglet Configuration), stockées chiffrées dans la base locale, ou pré-remplies via `backend/.env`.
* **Analyse et synthèse** : résumé de chapitre en un clic, analyse de style, analyse de contenu (NLP spaCy, optionnel).
* **Exports** chapitre ou projet entier : DOCX, PDF, TXT, EPUB, ODT, Markdown.

## Prérequis

* **Git**
* **Python 3.11** recommandé (3.10+ fonctionne) — la CI utilise 3.11.
* **Node.js 20 LTS** et npm.
* Outils usuels : `curl`, `openssl` (génération de clés), `tmux` (optionnel, pour `./lancer.sh --tmux`).

> ⚠️ Première installation uniquement : `pip install`, `npm install` et le téléchargement optionnel du modèle spaCy français représentent plusieurs dizaines à centaines de Mo selon votre connexion.

## Installation manuelle (recommandée)

À la racine du dépôt cloné — **toutes les commandes ci-dessous se lancent depuis ce dossier**, sauf mention contraire. En particulier l'environnement virtuel Python se crée **à la racine** (`./venv`) : c'est ce qu'attendent `lancer.sh` et le `Makefile`.

```bash
git clone https://github.com/HoussenMoshine/cyberplume.git
# Alternative SSH (contributeurs) : git clone git@github.com:HoussenMoshine/cyberplume.git
cd cyberplume
```

### 1. Backend (FastAPI)

```bash
python3 -m venv venv
source venv/bin/activate            # Linux/macOS — Windows : venv\Scripts\activate
pip install -r backend/requirements.txt

cp backend/.env.example backend/.env
```

Éditez ensuite `backend/.env` :

| Variable | Valeur |
|---|---|
| `API_KEY` | **Requise.** Votre mot de passe d'accès à l'application : `openssl rand -hex 32` |
| `CYBERPLUME_FERNET_KEY` | **Fortement recommandée** (voir Sécurité) : `venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `GEMINI_API_KEY`, `MISTRAL_API_KEY`, `OPENROUTER_API_KEY` | Optionnel : pré-remplissage des fournisseurs natifs. Vous pouvez les laisser vides et les saisir plus tard dans l'onglet Configuration de l'app. |

```bash
chmod 600 backend/.env              # elle contient vos secrets
```

La base SQLite `instance/cyberplume.db` est créée **automatiquement au premier démarrage** — rien d'autre à faire pour une installation neuve. (Alembic ne sert que pour migrer une base *existante* : `venv/bin/alembic -c backend/alembic.ini upgrade head`.)

Optionnel, uniquement pour l'analyse NLP (spaCy) :

```bash
venv/bin/python -m spacy download fr_core_news_sm   # quelques dizaines de Mo
```

Sans ce modèle, l'application fonctionne normalement ; seule l'analyse de contenu NLP est indisponible.

### 2. Frontend (Vue 3 / Vite)

```bash
cp frontend/.env.example frontend/.env   # VITE_API_URL=/api : le proxy Vite relaie /api vers le backend, aucun secret côté frontend
cd frontend && npm install && cd ..
```

## Premier démarrage

```bash
./lancer.sh
```

Le script vérifie l'environnement (venv, `node_modules`, `backend/.env`, ports libres), démarre le backend sur `127.0.0.1:8080`, attend sa réponse réelle (`GET /status`), puis lance le frontend. Ouvrez ensuite <http://127.0.0.1:5173/> :

1. **Connexion** : saisissez la `API_KEY` de votre `backend/.env` — **ou** cliquez *« Continuer en invité »* pour un usage local sans clé (voir Sécurité : l'invité a un accès complet, réservé au poste local).
2. **Onglet Configuration** : ajoutez vos clés de fournisseurs natifs, ou *Ajouter un fournisseur* pour un service personnalisé (raccourci → clé → **Tester**). Sans aucun fournisseur configuré, l'édition fonctionne mais les boutons IA répondent une erreur explicite.
3. Créez un projet et un chapitre, puis utilisez la barre d'outils IA dans l'éditeur (fournisseur/modèle sélectionnables, modèle par défaut = premier modèle du fournisseur).

## Lancement au quotidien

Après l'installation (§1-2, une seule fois) :

```bash
./lancer.sh            # backend + frontend dans le même terminal (Ctrl-C arrête tout)
./lancer.sh --tmux     # session tmux « cyberplume » (détachable : Ctrl-b puis d)
./lancer.sh --stop     # arrête ce qui a été lancé
# Équivalents Makefile : make demarrer / make demarrer-tmux / make arreter
```

Ports surchargeables : `CYBERPLUME_BACKEND_PORT` (8080), `CYBERPLUME_FRONTEND_PORT` (5173). Backend journalisé dans `logs/backend.log`.

**Lancement manuel (développement, 2 terminaux depuis la racine)** :

```bash
venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8080   # terminal 1 (ajouter --reload pour le hot-reload)
npm --prefix frontend run dev                                    # terminal 2
```

## Docker (alternative)

Pour Windows/macOS (Docker Desktop) ou si vous ne voulez pas installer Python/Node localement. **Ce n'est pas le chemin testé par la CI** : la voie manuelle ci-dessus (via `./lancer.sh`) est la référence.

```bash
cp backend/.env.example backend/.env    # renseigner API_KEY (+ CYBERPLUME_FERNET_KEY) — requis par docker-compose
cp frontend/.env.example frontend/.env  # requis aussi par docker-compose
docker compose up -d --build
```

- Application : <http://127.0.0.1:5173/> ; backend lié à `127.0.0.1:8080` uniquement.
- Le premier build télécharge images + modèle spaCy `fr_core_news_sm` (consommation de données importante).
- Il n'y a **pas** de `.env` à la racine pour Docker : le compose lit `backend/.env` et `frontend/.env`.
- Logs : `docker compose logs backend` · Arrêt : `docker compose down`.

## Sécurité

CyberPlume est pensé pour un **usage local mono-utilisateur** (`127.0.0.1` uniquement, dans `lancer.sh` comme dans docker-compose) :

- **Authentification** : la `API_KEY` de `backend/.env` est échangée contre un cookie de session `HttpOnly` (`SameSite=Strict`, 30 jours) ; aucun secret n'est présent dans le bundle frontend. Changer la `API_KEY` invalide les sessions en cours, pas les données.
- **Mode invité** (`CYBERPLUME_ALLOW_GUEST`, défaut `true`) : accès complet sans la clé, acceptable *uniquement* sur votre machine locale. **Si l'application est exposée au-delà de `127.0.0.1`, mettez `CYBERPLUME_ALLOW_GUEST=false`, sinon n'importe qui pourrait lire vos textes et configurer vos fournisseurs.**
- `CYBERPLUME_COOKIE_SECURE=true` uniquement derrière HTTPS (sinon, la connexion est impossible en HTTP local).
- **Clé Fernet** (`CYBERPLUME_FERNET_KEY`) : elle chiffre les clés de fournisseurs stockées en base. Générez-la une fois, conservez-la, **ne la changez jamais** au risque de rendre les clés enregistrées illisibles. Sans elle, une clé temporaire est générée à chaque démarrage (avertissement dans les logs) et perdue au redémarrage suivant.
- **Jamais dans Git** : `.env` (racine, `backend/`, `frontend/`), la base `instance/*.db` et les logs sont ignorés par `.gitignore` — vérifiez avec `git status` avant tout commit. `chmod 600` sur `backend/.env` et les fichiers de `instance/` est recommandé.
- Si une clé API (fournisseur ou autre) se retrouve dans un dépôt, un commit ou un partage : **révoquez-la/régénérez-la immédiatement chez le fournisseur** — supprimer le fichier après coup ne suffit pas, l'historique Git conserve l'ancienne valeur.
- La base `instance/cyberplume.db` contient vos textes **et** vos clés chiffrées : sauvegardez-la comme un fichier sensible.

## Dépannage

| Symptôme | Piste |
|---|---|
| `lancer.sh` : « environnement virtuel introuvable » | Le venv doit être à la racine : `python3 -m venv venv` puis `pip install -r backend/requirements.txt` (voir §1) |
| `lancer.sh` : « `backend/.env` absent » / backend qui ne démarre pas | `cp backend/.env.example backend/.env` et renseignez `API_KEY` (le backend refuse de démarrer sans) ; détails dans `logs/backend.log` |
| Port 8080 ou 5173 déjà utilisé | `./lancer.sh --stop`, ou autre instance en cours ; ou `CYBERPLUME_BACKEND_PORT=` / `CYBERPLUME_FRONTEND_PORT=` |
| Connexion refusée (`API_KEY` incorrecte) | La clé est celle de `backend/.env` du backend **réellement lancé** (racine du projet) ; pensez au mode invité en local |
| Bouton « Continuer en invité » absent | `CYBERPLUME_ALLOW_GUEST=false` dans `backend/.env` |
| Avertissement « clé Fernet temporaire » au démarrage | Définissez `CYBERPLUME_FERNET_KEY` **avant** de saisir des clés dans l'interface, sinon elles seront perdues au redémarrage |
| IA en erreur 401/404/502 | Onglet Configuration → *Tester* le fournisseur ; vérifiez la clé et que le modèle existe dans le listing du fournisseur ; pour un fournisseur local (Ollama…), le serveur doit tourner sur cette machine |
| Analyse NLP indisponible | Modèle spaCy absent : `venv/bin/python -m spacy download fr_core_news_sm` (optionnel) |
| Page blanche / erreurs API | Backend joignable ? `curl http://127.0.0.1:8080/status` ; le proxy Vite cible `127.0.0.1:8080` (`VITE_PROXY_API_TARGET_URL` uniquement pour Docker) |
| Docker : `env_file ... not found` | Créez `backend/.env` **et** `frontend/.env` depuis les `.env.example` avant `docker compose up` |

## Développement

```bash
make test    # pytest backend/tests (hors-ligne : aucun appel réel aux fournisseurs)
make lint    # ESLint frontend (0 erreur attendu ; warnings = code mort préexistant)
make build   # build production frontend
make help    # toutes les cibles
```

La CI (`.github/workflows/ci.yml`, à chaque push/pull-request) exécute tests backend (Python 3.11, `API_KEY` de test factice) + lint/build frontend (Node 20). Pour ajouter un fournisseur IA natif, suivez [`docs/ajout-fournisseur-ia.md`](docs/ajout-fournisseur-ia.md) (adaptateur + `prompt_builder` unique + erreurs normalisées + tests mockés) ; un fournisseur compatible OpenAI n'exige **aucun code** (onglet Configuration).

## Structure du projet

```
cyberplume/
├── backend/                 # API FastAPI (Python)
│   ├── ai_services/         # adaptateurs fournisseurs (Gemini, Mistral, OpenRouter, générique OpenAI-compatible) + prompt_builder
│   ├── alembic/             # migrations de la base existante
│   ├── models/ schemas/     # SQLAlchemy / Pydantic
│   ├── routers/ services/   # routes API / logique métier (exports, résumé, analyse)
│   ├── tests/               # pytest (hors-ligne, providers mockés)
│   ├── config.py            # settings (backend/.env)
│   ├── security.py          # auth clé API / cookie de session / mode invité
│   ├── provider_resolver.py # résolution unique des fournisseurs (natifs + personnalisés)
│   └── main.py              # point d'entrée — create_all au démarrage, DB auto-créée
├── frontend/                # Vue 3 + Vuetify 3 + TipTap
│   └── src/
│       ├── api/             # client HTTP unique (/api, cookie de session)
│       ├── components/      # éditeur, projets, personnages, dialogues IA, Configuration
│       ├── composables/     # useProviders (catalogue fournisseurs), useTiptapEditor, etc.
│       └── plugins/         # Vuetify (thèmes clair/sombre)
├── instance/                # cyberplume.db (créée au 1er lancement, jamais versionnée)
├── docs/                    # guide contributeur (ajout de fournisseur IA), logo
├── lancer.sh                # lancement local en une commande (+ --tmux / --stop)
├── Makefile                 # demarrer / test / lint / build…
├── docker-compose.yml       # alternative Docker (dev)
└── README.md
```

## Soutenir CyberPlume

Si vous appréciez CyberPlume ou que vous me suivez sur ma chaîne Youtube dédiée à l'IA et que vous souhaitez me soutenir, vous pouvez le faire via Patreon. Votre soutien est grandement apprécié !

[![Soutenir sur Patreon](https://img.shields.io/badge/Patreon-F96854?style=for-the-badge&logo=patreon&logoColor=white)](https://www.patreon.com/houssenmoshine)

Licence Apache-2.0 (voir [`LICENSE`](LICENSE)).
