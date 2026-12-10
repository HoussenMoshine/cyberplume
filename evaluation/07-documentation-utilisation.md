# 07 — Documentation d'utilisation

**Objet :** documenter l'installation, la configuration, le lancement et l'usage de CyberPlume dans son état actuel, en signalant les pièges connus.

> Cette documentation décrit le projet **tel qu'il est**, pas tel qu'il devrait être. Les corrections proposées sont dans `06-plan-de-refactorisation.md`.

---

## 1. Qu'est-ce que CyberPlume ?

CyberPlume est une application **locale** d'aide à l'écriture. Elle combine :

- un **éditeur de texte riche** (TipTap) ;
- une organisation en **projets, chapitres, scènes et personnages** ;
- une **assistance IA** multi-fournisseurs (Gemini, Mistral, OpenRouter) ;
- des outils d'**analyse** (cohérence, contenu, style) ;
- des **exports** (DOCX, PDF, TXT, EPUB).

Elle fonctionne sur votre machine : les manuscrits restent dans une base SQLite locale. Seuls les appels IA sortent vers les providers configurés.

---

## 2. Prérequis

| Élément | Version conseillée | Remarque |
|---|---|---|
| Linux | Linux Mint 21.3 ou équivalent | Testé sur cette base. |
| Python | 3.10+ | Le venv actuel est en 3.10.12. Le README annonce 3.11+, mais 3.10 fonctionne. |
| Node.js | 18+ | Node 26 est installé ; Vite 4 fonctionne. |
| npm | 9+ | 11.20 est installé. |
| RAM | 2 Go minimum | spaCy et Vite sont les plus gourmands. |
| Disque | 2 Go libres | venv + node_modules + modèles. |

### Vérifier

```bash
python3 --version
node --version
npm --version
```

---

## 3. Installation

### 3.1 Récupérer le dépôt

```bash
cd /mnt/serveur/Mes-projets-GitHub
git clone git@github.com:HoussenMoshine/cyberplume.git
cd cyberplume
```

Si le dépôt est déjà présent, se placer à sa racine :

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
```

### 3.2 Créer ou réparer le venv

**Si le venv existe déjà et que le dépôt n'a pas bougé :**

```bash
source venv/bin/activate
python -m pip install -r backend/requirements.txt
```

**Si le venv a été déplacé (cas actuel) :** voir `05-lancement-et-environnement.md`. En résumé :

```bash
venv/bin/python -m pip install --force-reinstall --no-deps pip uvicorn alembic
sed -i 's#/mnt/serveur/serveur/cyberplume/venv#/mnt/serveur/Mes-projets-GitHub/cyberplume/venv#g' venv/bin/activate
```

**Si aucun venv n'existe :**

```bash
python3 -m venv venv
venv/bin/python -m pip install --upgrade pip
venv/bin/python -m pip install -r backend/requirements.txt
```

> **Bande passante :** l'installation complète télécharge 200–400 Mo, dont spaCy et ses dépendances. Le modèle français est téléchargé séparément.

### 3.3 Modèle spaCy

L'analyse de cohérence utilise spaCy. Le code tente `fr_core_news_md`, puis `fr_core_news_sm`.

```bash
venv/bin/python -m spacy download fr_core_news_sm
```

`sm` suffit et pèse ~15 Mo. `md` (~40 Mo) donne de meilleurs résultats mais n'est pas indispensable.

**Sans modèle :** l'application démarre, mais `POST /analyze/consistency` renvoie **501**. Les autres fonctions ne sont pas affectées.

### 3.4 Dépendances frontend

```bash
cd frontend
npm install
cd ..
```

> `npm install` télécharge 200–300 Mo. Ne pas supprimer `node_modules` sans raison sur une connexion limitée.

---

## 4. Configuration

### 4.1 `backend/.env`

C'est le fichier **le plus important**. Il est lu par `backend/config.py`.

```env
# Jeton attendu par l'API (obligatoire)
API_KEY=une-chaine-longue-et-aleatoire

# Mode debug
DEBUG=true

# Clé de chiffrement des clés API stockées en base (fortement recommandé)
CYBERPLUME_FERNET_KEY=une-cle-fernet-valide

# Clés de providers en fallback (optionnel si vous les saisissez dans l'interface)
GEMINI_API_KEY=...
MISTRAL_API_KEY=...
OPENROUTER_API_KEY=...

# Limite de tokens pour les idées de scènes
DEFAULT_MAX_TOKENS_SCENE_IDEAS=500
```

#### Générer une clé Fernet

```bash
venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copier le résultat dans `CYBERPLUME_FERNET_KEY`.

> **Attention :** si cette clé change, les clés API stockées en base deviennent illisibles. Sauvegardez-la.

#### Générer un `API_KEY`

```bash
openssl rand -hex 32
```

### 4.2 `frontend/.env`

```env
VITE_API_KEY=le-meme-jeton-que-API_KEY
VITE_API_URL=http://127.0.0.1:8080
```

**Pièges :**

- `VITE_API_KEY` est **injecté dans le bundle**. Ce n'est pas un secret.
- `VITE_API_URL` doit être **sans** `/api` si vous utilisez le proxy Vite, ou **avec** `/api` si vous appelez le backend en absolu. Le projet actuel est incohérent sur ce point.
- Le `.env.example` contient `http://127.0.0.1:8080/api`, ce qui provoque des doubles `/api` dans certains composants.

### 4.3 Le `.env` racine

Il existe un `.env` à la racine avec des clés de providers. **Il n'est pas lu par le backend.** Vous pouvez le supprimer ou le vider pour éviter la confusion.

### 4.4 Permissions

```bash
chmod 600 backend/.env frontend/.env .env instance/cyberplume.db
```

---

## 5. Lancement

### 5.1 Méthode manuelle (la plus fiable)

**Terminal 1 :**

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload
```

**Terminal 2 :**

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume/frontend
npm run dev
```

Ouvrir `http://localhost:5173`.

### 5.2 Méthode tmux (recommandée)

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
tmux new-session -d -s cyberplume -n backend
tmux send-keys -t cyberplume:backend \
  'venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload' C-m
tmux new-window -t cyberplume -n frontend
tmux send-keys -t cyberplume:frontend 'cd frontend && npm run dev' C-m
tmux attach -t cyberplume
```

Détacher : `Ctrl-b` puis `d`. Rejoindre : `tmux attach -t cyberplume`.

### 5.3 Script graphique

```bash
./lancement-cyberplume.sh
```

**Attention :** ce script utilise `source venv/bin/activate` puis `uvicorn`, ce qui échoue tant que le venv n'est pas réparé. Il attend aussi 20 secondes de façon arbitraire.

### 5.4 Docker

```bash
docker compose up --build
```

**Réservé à la découverte.** Les images sont lourdes, le backend tourne en `--reload`, et les ports sont exposés sur toutes les interfaces. Voir `05` pour les précautions.

---

## 6. Première utilisation

### 6.1 Vérifier le backend

```bash
curl -s http://127.0.0.1:8080/status
```

Réponse attendue :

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

### 6.2 Configurer les clés API

Deux méthodes :

1. **Interface** : onglet « Configuration » → « Clés API ». Saisir la clé, sauvegarder. Elle est chiffrée en base.
2. **Fichier** : renseigner `GEMINI_API_KEY`, `MISTRAL_API_KEY`, `OPENROUTER_API_KEY` dans `backend/.env`, puis redémarrer.

La base est **prioritaire** sur le `.env`.

### 6.3 Créer un projet

1. Bouton « Ajouter un projet ».
2. Saisir un titre et une description.
3. Le projet apparaît dans la barre latérale.
4. Ajouter un chapitre.
5. Ouvrir le chapitre dans l'éditeur.

### 6.4 Écrire et sauvegarder

- L'éditeur TipTap accepte le texte riche (gras, italique, titres, listes, liens, images).
- La sauvegarde est manuelle via le bouton dédié, ou automatique selon le flux en place.
- **Piège connu :** le changement rapide de chapitre peut provoquer une condition de course (voir `banque-memoire/plan-refonte-etat-editeur.md`). Sauvegarder avant de changer de chapitre.

### 6.5 Utiliser l'IA

1. Choisir un provider dans la barre IA.
2. Choisir un modèle (la liste est récupérée dynamiquement).
3. Sélectionner du texte, puis :
   - **Continuer** ;
   - **Reformuler** ;
   - **Raccourcir** ;
   - **Développer** ;
   - **Dialogue**.
4. Le résultat s'insère dans l'éditeur.

**Si aucun modèle n'apparaît :** la clé du provider est absente ou invalide. Vérifier `GET /models/{provider}` avec `x-api-key`.

### 6.6 Générer un résumé de chapitre

Depuis la liste des chapitres, action « Résumé ». Le résumé est stocké dans le champ `summary` du chapitre et utilisé comme contexte pour l'analyse du chapitre suivant.

### 6.7 Analyser la cohérence

Onglet d'analyse du projet → « Analyse de cohérence ». Utilise spaCy pour extraire les entités (personnes, lieux, organisations). **Nécessite un modèle spaCy installé.**

### 6.8 Analyser le style d'un document

Fonction d'upload (PDF, DOCX, ODT, TXT) pour extraire une description de style. **Piège connu :** l'appel frontend peut renvoyer 404 à cause du rewrite Vite (`/api/style` → `/style`). Voir `02`.

### 6.9 Exporter

| Format | Chapitre | Projet |
|---|---|---|
| DOCX | Oui | Oui |
| PDF | Oui | Oui |
| TXT | Oui | Oui |
| EPUB | Oui | Oui |
| ODT | **Non** | **Non** |
| Markdown | **Non** | **Non** |

Le README annonce ODT et Markdown : c'est inexact dans l'état actuel.

---

## 7. Structure des données

```text
Project
├── id, title, description
└── chapters[]
    ├── id, title, content (HTML), order, summary
    ├── pov_character_id
    └── scenes[]
        ├── id, title, content, order
        └── characters[] (many-to-many)

Character
├── id, name, description, backstory
└── scenes[]

ApiKey
├── id, provider_name
└── encrypted_api_key (Fernet)
```

Détail complet dans `08-reference-api-et-donnees.md`.

---

## 8. Sauvegarde et restauration

### 8.1 Sauvegarde manuelle

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
mkdir -p ~/sauvegardes-cyberplume
cp instance/cyberplume.db ~/sauvegardes-cyberplume/cyberplume-$(date +%F-%H%M).db
cp backend/.env ~/sauvegardes-cyberplume/backend-env-$(date +%F-%H%M)
cp frontend/.env ~/sauvegardes-cyberplume/frontend-env-$(date +%F-%H%M)
```

### 8.2 Script existant

```bash
./sauvegarde-cyberplume.sh
```

Il utilise `rsync -av --delete` vers `/mnt/serveur/serveur/cyberplume-sauvegarde`. Vérifier la destination avant de l'exécuter.

### 8.3 Restauration

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
cp ~/sauvegardes-cyberplume/cyberplume-2026-11-26-1200.db instance/cyberplume.db
cp ~/sauvegardes-cyberplume/backend-env-2026-11-26-1200 backend/.env
```

Puis redémarrer le backend.

### 8.4 Vérifier une sauvegarde sans `sqlite3`

`sqlite3` n'est pas installé sur cette machine. Utiliser Python :

```bash
python3 - <<'PY'
import sqlite3
c = sqlite3.connect('instance/cyberplume.db')
for table in ('projects', 'chapters', 'characters', 'api_keys'):
    print(table, c.execute(f'select count(*) from {table}').fetchone()[0])
PY
```

---

## 9. Dépannage

| Symptôme | Cause | Solution |
|---|---|---|
| `mauvais interpréteur` | venv déplacé | `venv/bin/python -m ...` ou patcher les shebangs. |
| `ModuleNotFoundError: backend` | mauvais répertoire | Lancer depuis la racine. |
| `Address already in use` | processus existant | `lsof -i :8080`, puis `kill`. |
| Page blanche frontend | erreur JS | Ouvrir la console du navigateur. |
| 404 sur `/api/style/...` | rewrite Vite | Retirer le rewrite ou corriger le préfixe. |
| CORS | origine `127.0.0.1` | Ajouter l'origine dans `allow_origins`. |
| Aucun modèle IA | clé absente | Configurer la clé, vérifier `/models/{provider}`. |
| `401 Invalid API Key` | jeton différent | `VITE_API_KEY` doit égaler `API_KEY`. |
| Analyse de cohérence 501 | spaCy absent | `venv/bin/python -m spacy download fr_core_news_sm`. |
| Clés API perdues | clé Fernet changée | Restaurer `CYBERPLUME_FERNET_KEY` ou ressaisir. |
| Export PDF vide | contenu HTML vide | Vérifier le chapitre. |
| Tests `AsyncClient` | httpx 0.28 | Réécrire `conftest.py`. |

---

## 10. Maintenance

### Mettre à jour les dépendances

Ne **pas** faire `pip install -U` global. Suivre `04-dependances-et-fournisseurs-ia.md`, une majeure à la fois.

### Nettoyer les fichiers temporaires

```bash
find . -name '__pycache__' -type d -prune -exec rm -rf {} +
rm -rf .pytest_cache
rm -f test_temp.db
```

### Vérifier l'espace disque

```bash
du -sh venv frontend/node_modules instance
```

### Mettre à jour la documentation

À chaque changement de route ou de variable d'environnement, mettre à jour `evaluation/08-reference-api-et-donnees.md` et le README.

---

## 11. FAQ

**Mes données partent-elles dans le cloud ?**
Les manuscrits restent dans `instance/cyberplume.db`. Seuls les textes envoyés explicitement à une action IA sortent vers le provider choisi.

**Puis-je utiliser CyberPlume hors ligne ?**
Oui pour l'édition, l'organisation et l'export. Non pour les fonctions IA.

**Puis-je changer de provider ?**
Oui, via la barre IA. Chaque provider a sa propre clé.

**Où sont stockées les clés API ?**
Chiffrées en base (Fernet), ou en clair dans `backend/.env` si vous utilisez le fallback. La base est prioritaire.

**Que se passe-t-il si je perds `CYBERPLUME_FERNET_KEY` ?**
Les clés en base deviennent illisibles. Il faut les ressaisir. Les manuscrits ne sont pas affectés.

**Puis-je utiliser plusieurs fenêtres ?**
Oui, mais une seule instance backend sur le port 8080. Le frontend peut avoir plusieurs onglets.

**Pourquoi le script de lancement ne marche pas ?**
Parce que le venv a été déplacé. Voir `05`.

**Pourquoi les tests échouent-ils ?**
Parce que `httpx` 0.28 a supprimé `AsyncClient(app=...)`. Voir `06`, phase 5.

---

## 12. Aide-mémoire des commandes

```bash
# Backend
venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload

# Frontend
cd frontend && npm run dev

# Tests
venv/bin/python -m pytest backend/tests -q

# Build
cd frontend && npm run build

# Modèle spaCy
venv/bin/python -m spacy download fr_core_news_sm

# Vérifier la base
python3 -c "import sqlite3; c=sqlite3.connect('instance/cyberplume.db'); print(c.execute('select count(*) from projects').fetchone())"

# Sauvegarde
cp instance/cyberplume.db ~/sauvegardes-cyberplume/cyberplume-$(date +%F-%H%M).db
```
