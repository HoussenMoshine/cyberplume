# 05 — Lancement et environnement

**Objet :** expliquer pourquoi le lancement actuel échoue, proposer une procédure qui marche aujourd'hui, puis un workflow durable (tmux), et clarifier Docker et les variables d'environnement.

---

## 1. Diagnostic : pourquoi le projet ne se lance plus

### Le venv a été déplacé

Le venv a été créé ici :

```text
/mnt/serveur/serveur/cyberplume/venv
```

Le dépôt vit maintenant ici :

```text
/mnt/serveur/Mes-projets-GitHub/cyberplume
```

Or un venv Python **n'est pas relogeable** par défaut. Ses scripts contiennent un shebang absolu :

```text
$ head -1 venv/bin/uvicorn
#!/mnt/serveur/serveur/cyberplume/venv/bin/python3

$ head -1 venv/bin/pip
#!/mnt/serveur/serveur/cyberplume/venv/bin/python3
```

Comme l'ancien chemin n'existe plus :

```text
$ venv/bin/pip list
mauvais interpréteur: Aucun fichier ou dossier de ce nom
```

`venv/bin/activate` contient aussi :

```text
VIRTUAL_ENV="/mnt/serveur/serveur/cyberplume/venv"
```

Donc `source venv/bin/activate` puis `uvicorn ...` échoue. C'est exactement ce que fait `lancement-cyberplume.sh`.

### Ce qui fonctionne encore

`venv/bin/python` est un symlink vers `/usr/bin/python3` (Python 3.10.12). Les paquets sont présents dans `venv/lib/python3.10/site-packages`. Donc :

```bash
venv/bin/python -m pip --version      # fonctionne
venv/bin/python -m uvicorn --version  # fonctionne
venv/bin/python -m pytest --version   # fonctionne
```

**Règle immédiate :** utiliser `venv/bin/python -m <module>` au lieu des scripts `venv/bin/<outil>`.

---

## 2. Procédure de secours (fonctionne tout de suite)

Depuis la racine du dépôt :

### Terminal 1 — backend

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload
```

Vérifier :

```bash
curl -s http://127.0.0.1:8080/status
```

Réponse attendue :

```json
{"status":"ok","version":"0.1.0","debug":true,"providers_configured":{"gemini":true,"mistral":true,"openrouter":true},"api_key_set":true}
```

### Terminal 2 — frontend

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume/frontend
npm run dev
```

Ouvrir l'URL affichée par Vite, en général `http://localhost:5173`.

### Point d'attention

Le backend doit être lancé **depuis la racine**, pas depuis `backend/`, car les imports sont du type `backend.main:app` et `from .routers import ...`.

---

## 3. Réparation durable du venv

Trois options, de la plus propre à la plus rapide.

### Option A — Recréer le venv (propre, mais coûteuse en bande passante)

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
python3 -m venv venv --clear
venv/bin/python -m pip install --upgrade pip
venv/bin/python -m pip install -r backend/requirements.txt
venv/bin/python -m spacy download fr_core_news_md
```

**Attention :** cela re-télécharge spaCy, le modèle français (~40 Mo) et toutes les dépendances (200–400 Mo). À éviter si la connexion est limitée, sauf si vous avez un cache pip ou un wheelhouse.

### Option B — Réinstaller les scripts sans toucher aux paquets (recommandée)

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
venv/bin/python -m pip install --force-reinstall --no-deps pip uvicorn alembic
```

Cela régénère `venv/bin/pip`, `venv/bin/uvicorn` et `venv/bin/alembic` avec le bon shebang. Les dépendances ne sont pas retéléchargées (`--no-deps`), et pip réutilise son cache si les wheels y sont déjà. Sinon, comptez quelques mégaoctets seulement.

Ensuite, corriger `venv/bin/activate` :

```bash
sed -i 's#/mnt/serveur/serveur/cyberplume/venv#/mnt/serveur/Mes-projets-GitHub/cyberplume/venv#g' venv/bin/activate
```

Puis vérifier :

```bash
source venv/bin/activate
which uvicorn
uvicorn --version
```

### Option C — Patcher les shebangs (hors ligne, immédiat)

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
grep -rl '/mnt/serveur/serveur/cyberplume/venv' venv/bin | while read -r f; do
  sed -i 's#/mnt/serveur/serveur/cyberplume/venv#/mnt/serveur/Mes-projets-GitHub/cyberplume/venv#g' "$f"
done
```

Cela corrige tous les scripts d'un coup, sans réseau. C'est la solution la plus économe.

**Recommandation :** option C maintenant, option B pour consolider, option A seulement si le venv est irrécupérable.

---

## 4. Le script de lancement actuel

`lancement-cyberplume.sh` :

1. prend `PROJECT_ROOT=$(pwd)` — il faut donc le lancer **depuis la racine** ;
2. ouvre un onglet backend via `gnome-terminal`, `konsole` ou `xfce4-terminal` ;
3. attend **20 secondes** (`sleep 20`) ;
4. ouvre un onglet frontend ;
5. laisse l'onglet principal libre.

### Problèmes

| Problème | Impact |
|---|---|
| `source venv/bin/activate` + `uvicorn` | **Échoue** à cause du shebang cassé. |
| `sleep 20` fixe | Trop long ou trop court selon la machine. |
| Dépend d'un terminal graphique | Ne marche pas en SSH, dans tmux, ou sur une session minimale. |
| Pas de vérification de santé | On ne sait pas si le backend a réellement démarré. |
| Pas de logs centralisés | Les erreurs défilent dans des onglets séparés. |
| Pas de nettoyage | Deux lancements = deux ports occupés. |

### Correctif minimal du script (documenté, pas appliqué)

Remplacer :

```bash
source "$PROJECT_ROOT/venv/bin/activate"
uvicorn backend.main:app --port 8080 --reload
```

par :

```bash
cd "$PROJECT_ROOT"
"$PROJECT_ROOT/venv/bin/python" -m uvicorn backend.main:app \
  --host 127.0.0.1 --port 8080 --reload
```

Et remplacer `sleep 20` par une attente active :

```bash
for i in $(seq 1 30); do
  if curl -sf http://127.0.0.1:8080/status >/dev/null; then
    echo "Backend prêt."
    break
  fi
  sleep 1
done
```

---

## 5. Workflow tmux recommandé

tmux est léger, disponible sur Linux Mint, et fonctionne sans interface graphique. C'est le meilleur compromis pour cette machine.

### Installation

```bash
sudo apt install tmux
```

### Session type

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
tmux new-session -d -s cyberplume -n backend
tmux send-keys -t cyberplume:backend \
  'venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload' C-m

tmux new-window -t cyberplume -n frontend
tmux send-keys -t cyberplume:frontend \
  'cd frontend && npm run dev' C-m

tmux new-window -t cyberplume -n shell
tmux send-keys -t cyberplume:shell 'cd /mnt/serveur/Mes-projets-GitHub/cyberplume' C-m

tmux select-window -t cyberplume:backend
tmux attach -t cyberplume
```

### Commandes utiles

| Action | Commande |
|---|---|
| Rejoindre la session | `tmux attach -t cyberplume` |
| Détacher | `Ctrl-b` puis `d` |
| Fenêtre suivante | `Ctrl-b` puis `n` |
| Lister les sessions | `tmux ls` |
| Tuer la session | `tmux kill-session -t cyberplume` |
| Voir les logs backend | `Ctrl-b` `0` |
| Voir les logs frontend | `Ctrl-b` `1` |

### Variante avec logs dans des fichiers

```bash
mkdir -p logs
tmux send-keys -t cyberplume:backend \
  'venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload 2>&1 | tee logs/backend.log' C-m
tmux send-keys -t cyberplume:frontend \
  'cd frontend && npm run dev 2>&1 | tee ../logs/frontend.log' C-m
```

### Pourquoi tmux plutôt que le script graphique

- fonctionne en SSH et sans bureau ;
- pas de délai arbitraire ;
- logs consultables ;
- redémarrage d'une seule fenêtre ;
- consommation mémoire négligeable.

---

## 6. Variables d'environnement : la carte complète

Il y a **trois** fichiers `.env`, et ils ne jouent pas le même rôle.

| Fichier | Lu par | Contenu actuel | Rôle réel |
|---|---|---|---|
| `.env` (racine) | **personne** | `API_KEY`, `DEBUG`, `MISTRAL_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY` | Trompeur : ces clés ne sont pas lues par le backend. |
| `backend/.env` | `backend/config.py` | `API_KEY`, `DEBUG`, `CYBERPLUME_FERNET_KEY` | **Source de vérité backend.** |
| `frontend/.env` | Vite | `VITE_API_KEY`, `VITE_API_URL` | Injecté dans le bundle. |

### Le piège

`backend/config.py` construit :

```python
ENV_FILE_PATH = os.path.join(CONFIG_DIR, '.env')  # backend/.env
```

Il ne lit **que** `backend/.env`. Les clés `MISTRAL_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY` présentes dans le `.env` racine sont donc **ignorées**. Si les clés fonctionnent aujourd'hui, c'est parce qu'elles sont stockées **dans la base**, chiffrées.

### Recommandation

Choisir **un seul** emplacement pour les secrets backend : `backend/.env`. Supprimer ou vider le `.env` racine pour éviter la confusion. Documenter clairement que les clés de providers peuvent vivre :

- soit dans `backend/.env` (fallback),
- soit dans la base via l'interface (prioritaire).

### Tableau des variables

| Variable | Fichier | Obligatoire | Rôle |
|---|---|---|---|
| `API_KEY` | `backend/.env` | **Oui** | Jeton attendu par `GET /models/{provider}` (et, après correction, par toutes les routes). |
| `DEBUG` | `backend/.env` | Non | Active le mode debug FastAPI. |
| `CYBERPLUME_FERNET_KEY` | `backend/.env` | **Fortement recommandé** | Chiffre les clés API en base. Sans elle, une clé éphémère est générée. |
| `GEMINI_API_KEY` | `backend/.env` | Non | Fallback si aucune clé en base. |
| `MISTRAL_API_KEY` | `backend/.env` | Non | Idem. |
| `OPENROUTER_API_KEY` | `backend/.env` | Non | Idem. |
| `DEFAULT_MAX_TOKENS_SCENE_IDEAS` | `backend/.env` | Non | Limite de tokens pour les idées de scènes. |
| `VITE_API_KEY` | `frontend/.env` | Oui | Envoyé en `x-api-key`. **Visible dans le bundle.** |
| `VITE_API_URL` | `frontend/.env` | Oui | Base URL des appels directs. Doit être **sans** `/api` si le proxy est utilisé, ou **avec** `/api` si les appels sont absolus. |
| `VITE_PROXY_API_TARGET_URL` | `frontend/.env` ou Docker | Non | Cible du proxy Vite. Défaut : `http://127.0.0.1:8080`. |

### Cohérence à rétablir

Le couple `VITE_API_URL` / proxy est la source des 404. Choisir **une** convention :

**Convention A (recommandée) — tout passe par le proxy :**

```env
# frontend/.env
VITE_API_KEY=...
# pas de VITE_API_URL, ou VITE_API_URL=/api
```

```js
// vite.config.js
proxy: {
  '/api': {
    target: 'http://127.0.0.1:8080',
    changeOrigin: true,
    // PAS de rewrite : le backend expose /api/...
  }
}
```

**Convention B — tout en absolu, pas de proxy :**

```env
VITE_API_URL=http://127.0.0.1:8080
```

```js
// vite.config.js : pas de proxy
```

Dans les deux cas, **une seule base URL** dans le code frontend.

---

## 7. Docker : utile ou pas ?

### Ce que fait la configuration actuelle

| Fichier | Rôle | Problème |
|---|---|---|
| `Dockerfile.backend` | Python 3.11-slim, installe les deps, télécharge `fr_core_news_sm`, lance uvicorn `--reload` | Image lourde, mode développement dans une image. |
| `Dockerfile.frontend-dev` | Node LTS alpine, `npm install`, `vite --host` | Mode développement. |
| `docker-compose.yml` | Monte `./backend` et `./frontend`, mappe 8080 et 5173 | Pas de production, pas de healthcheck. |

### Verdict

- **Pour découvrir le projet :** pratique, mais lourd (1–2 Go d'images, téléchargement du modèle spaCy).
- **Pour développer tous les jours sur une machine ancienne :** **non recommandé**. Le montage de `node_modules`, la virtualisation et les rebuilds consomment plus que tmux.
- **Pour distribuer :** insuffisant. Il faudrait un build frontend statique servi par le backend, ou un reverse proxy, et **retirer `--reload`**.

### Si vous tenez à Docker

1. Mapper les ports sur localhost uniquement :

```yaml
ports:
  - "127.0.0.1:8080:8080"
  - "127.0.0.1:5173:5173"
```

2. Ajouter un healthcheck backend :

```yaml
healthcheck:
  test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/status')"]
  interval: 30s
  timeout: 5s
  retries: 3
```

3. Ne pas télécharger `fr_core_news_sm` dans l'image si le modèle `md` est déjà dans le venv local ; monter le modèle ou utiliser une image pré-construite.

4. Créer un `Dockerfile.prod` séparé, sans `--reload`, avec le frontend buildé.

---

## 8. Logs

`log_config.yaml` définit :

- un formateur avec horodatage ;
- un handler console ;
- le niveau `DEBUG` pour la racine ;
- `INFO` pour uvicorn.

### Problème

Le backend utilise massivement `print()` au lieu de `logging`. Ces messages ne passent pas par `log_config.yaml` et ne sont pas horodatés.

### Recommandation

- Remplacer les `print()` par `logger.info/warning/error`.
- En production, passer la racine en `INFO` (le `DEBUG` actuel journalise les prompts, donc potentiellement le texte du roman).
- Ajouter un fichier de log rotatif si nécessaire (`logging.handlers.RotatingFileHandler`), mais pour une app locale, la console + `tee` suffit.

---

## 9. Sauvegarde et restauration

### Ce qu'il faut sauvegarder

| Élément | Pourquoi |
|---|---|
| `instance/cyberplume.db` | Tous les projets, chapitres, personnages, clés chiffrées. |
| `backend/.env` | Contient `CYBERPLUME_FERNET_KEY`, sans laquelle les clés en base sont illisibles. |
| `frontend/.env` | Contient `VITE_API_KEY`. |
| `backend/` et `frontend/src/` | Le code (déjà dans Git, mais les modifications locales comptent). |

### Script existant

`sauvegarde-cyberplume.sh` utilise `rsync -av --delete` vers `/mnt/serveur/serveur/cyberplume-sauvegarde`. Il est indépendant du chemin du dépôt depuis le commit `c28e665`. Bon point.

**Attention :** `--delete` supprime dans la destination ce qui n'existe plus dans la source. C'est voulu, mais il faut être sûr de la destination.

### Sauvegarde manuelle avant refactorisation

```bash
cd /mnt/serveur/Mes-projets-GitHub/cyberplume
mkdir -p /tmp/opencode/cyberplume-backup
cp instance/cyberplume.db /tmp/opencode/cyberplume-backup/cyberplume-$(date +%F).db
cp backend/.env /tmp/opencode/cyberplume-backup/backend-env-$(date +%F)
cp frontend/.env /tmp/opencode/cyberplume-backup/frontend-env-$(date +%F)
```

Vérifier que la copie est lisible :

```bash
sqlite3 /tmp/opencode/cyberplume-backup/cyberplume-$(date +%F).db '.tables'
```

> `sqlite3` n'est pas installé sur cette machine (commande introuvable lors de l'évaluation). Utiliser `python3` à la place :
>
> ```bash
> python3 -c "import sqlite3; c=sqlite3.connect('instance/cyberplume.db'); print(c.execute('select count(*) from projects').fetchone())"
> ```

---

## 10. Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `mauvais interpréteur` | venv déplacé | `venv/bin/python -m ...` ou patcher les shebangs. |
| `ModuleNotFoundError: backend` | lancé depuis `backend/` | Lancer depuis la racine. |
| `Address already in use` | ancien processus | `lsof -i :8080` puis `kill <pid>`. |
| Frontend 404 sur `/api/style/...` | rewrite Vite | Retirer le rewrite ou corriger le préfixe backend. |
| `CORS policy` | origine `127.0.0.1:5173` | Ajouter l'origine dans `allow_origins`. |
| `401 Invalid API Key` sur `/models` | `x-api-key` absent ou différent | Vérifier `VITE_API_KEY` = `API_KEY`. |
| `spaCy model not found` | modèle absent | `venv/bin/python -m spacy download fr_core_news_sm`. |
| `Form data requires python-multipart` | dépendance absente | `venv/bin/python -m pip install python-multipart`. |
| Clés API illisibles après redémarrage | `CYBERPLUME_FERNET_KEY` changée | Restaurer l'ancienne clé ou ressaisir les clés. |
| Tests en `TypeError: AsyncClient...` | httpx 0.28 | Réécrire `conftest.py` avec `ASGITransport`. |

---

## 11. Checklist de démarrage sain

- [ ] `venv/bin/python -m uvicorn --version` répond.
- [ ] `curl http://127.0.0.1:8080/status` répond `200`.
- [ ] `npm run dev` affiche l'URL Vite.
- [ ] L'interface charge la liste des projets.
- [ ] Un chapitre s'ouvre et se sauvegarde.
- [ ] `GET /models/gemini` répond avec `x-api-key`.
- [ ] Une génération courte fonctionne (ou renvoie une erreur claire).
- [ ] La base est sauvegardée.
- [ ] Les `.env` sont en `chmod 600`.

Quand cette checklist passe, le projet est **de nouveau vivant**. La refactorisation peut commencer.
