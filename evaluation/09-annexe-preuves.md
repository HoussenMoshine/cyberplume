# 09 — Annexe : preuves d'exécution

**Objet :** consigner les commandes et sorties qui étayent les constats de l'évaluation. Utile pour reproduire, vérifier ou contester.

> Toutes les commandes ont été exécutées en **lecture seule**, sauf le build Vite (sortie dans `/tmp/opencode`) et les tests (base temporaire). Aucun fichier du dépôt n'a été modifié.

---

## 1. État Git

```text
$ git log -1 --format='%H %ad %s' --date=iso
c28e665d402204734fdbcf041f92b1c23fe07daa 2026-11-05 08:58:25 +0300 Rend les scripts de sauvegarde indépendants du chemin du dépôt

$ git status --short
(rien avant la création de evaluation/)

$ git tag
(aucun tag)
```

Remote :

```text
origin  git@github.com:HoussenMoshine/cyberplume.git (fetch)
origin  git@github.com:HoussenMoshine/cyberplume.git (push)
```

---

## 2. Versions installées

```text
$ venv/bin/python --version
Python 3.10.12

$ venv/bin/python -m pip list | grep -iE '...'
aiosqlite                0.21.0
alembic                  1.16.1
beautifulsoup4           4.13.4
chardet                  5.2.0
cryptography             44.0.2
EbookLib                 0.18
fastapi                  0.115.11
google-generativeai      0.8.4
html2text                2024.2.26
httpx                    0.28.1
mistralai                1.7.0
odfpy                    1.4.1
openai                   1.78.1
pydantic                 2.10.6
pydantic-settings        2.8.1
pypdf                    5.4.0
pytest                   8.3.5
pytest-asyncio           0.26.0
python-docx              1.1.2
python-multipart         0.0.20
spacy                    3.8.5
SQLAlchemy               2.0.39
uvicorn                  0.34.0
xhtml2pdf                0.2.17
```

Node :

```text
$ node --version
v26.13.0

$ npm --version
11.20.0
```

---

## 3. venv cassé

```text
$ head -1 venv/bin/uvicorn venv/bin/pip venv/bin/alembic
==> venv/bin/uvicorn <==
#!/mnt/serveur/serveur/cyberplume/venv/bin/python3

==> venv/bin/pip <==
#!/mnt/serveur/serveur/cyberplume/venv/bin/python3

==> venv/bin/alembic <==
#!/mnt/serveur/serveur/cyberplume/venv/bin/python3
```

```text
$ venv/bin/pip list
/bin/bash: venv/bin/pip : /mnt/serveur/serveur/cyberplume/venv/bin/python3 :
mauvais interpréteur: Aucun fichier ou dossier de ce nom
```

```text
$ grep -n "VIRTUAL_ENV=" venv/bin/activate
41:VIRTUAL_ENV="/mnt/serveur/serveur/cyberplume/venv"
```

```text
$ ls -d /mnt/serveur/serveur/cyberplume
ls: impossible d'accéder à '/mnt/serveur/serveur/cyberplume': Aucun fichier ou dossier de ce nom
```

Contournement vérifié :

```text
$ venv/bin/python -m pip --version
pip 22.0.2 from /mnt/serveur/Mes-projets-GitHub/cyberplume/venv/lib/python3.10/site-packages/pip (python 3.10)

$ venv/bin/python -m uvicorn --version
Running uvicorn 0.34.0 with CPython 3.10.12 on Linux
```

---

## 4. Import de l'application et routes

L'import a nécessité des doublures pour spaCy (modèle absent de l'environnement de test) :

```text
$ PYTHONPATH=/tmp/opencode/stubs:venv/lib/python3.10/site-packages python3 - <<'PY'
from backend.main import app
for r in app.routes:
    print(",".join(sorted(getattr(r,'methods',[]) or [])), r.path)
PY
```

Extrait de sortie :

```text
GET,HEAD               /openapi.json
GET,HEAD               /docs
POST                   /projects
GET                    /projects
GET                    /projects/{project_id}
PUT                    /projects/{project_id}
DELETE                 /projects/{project_id}
DELETE                 /projects/batch
POST                   /projects/{project_id}/chapters
GET                    /projects/{project_id}/chapters
GET                    /chapters/{chapter_id}
PUT                    /chapters/{chapter_id}
DELETE                 /chapters/{chapter_id}
DELETE                 /chapters/batch-delete
POST                   /projects/{project_id}/chapters/reorder
POST                   /chapters/{chapter_id}/generate-summary
POST                   /api/characters/
GET                    /api/characters/
GET                    /api/characters/{character_id}
PUT                    /api/characters/{character_id}
DELETE                 /api/characters/{character_id}
POST                   /api/characters/generate
GET                    /chapters/{chapter_id}/export/docx
GET                    /chapters/{chapter_id}/export/pdf
GET                    /chapters/{chapter_id}/export/txt
GET                    /chapters/{chapter_id}/export/epub
GET                    /projects/{project_id}/export/docx
GET                    /projects/{project_id}/export/pdf
GET                    /projects/{project_id}/export/txt
GET                    /projects/{project_id}/export/epub
POST                   /chapters/{chapter_id}/scenes/
GET                    /chapters/{chapter_id}/scenes/
GET                    /scenes/{scene_id}
PUT                    /scenes/{scene_id}
DELETE                 /scenes/{scene_id}
POST                   /scenes/{scene_id}/characters/{character_id}
DELETE                 /scenes/{scene_id}/characters/{character_id}
POST                   /chapters/{chapter_id}/scenes/reorder
POST                   /analyze/consistency
POST                   /chapters/{chapter_id}/analyze-content
POST                   /api/style/analyze-upload
GET                    /api-keys-config/status
POST                   /api-keys-config/{provider_name}
DELETE                 /api-keys-config/{provider_name}
POST                   /ideas/scene/generate
GET                    /
GET                    /status
GET                    /models/{provider}
POST                   /generate/text
```

---

## 5. Absence d'authentification

```text
$ PYTHONPATH=... python3 - <<'PY'
from fastapi.testclient import TestClient
from backend.main import app
c = TestClient(app)
for path in ['/status','/projects','/api/characters/','/api-keys-config/status']:
    r = c.get(path)
    print(path, '->', r.status_code)
PY
```

```text
/status -> 200
/projects -> 200
/api/characters/ -> 200
/api-keys-config/status -> 200
```

Aucun en-tête `x-api-key` n'a été fourni. Les routes répondent quand même.

---

## 6. Routes batch masquées

```text
$ python3 - <<'PY'
from fastapi.testclient import TestClient
from backend.main import app
c = TestClient(app)
for path in ['/projects/batch','/chapters/batch-delete']:
    r = c.request('DELETE', path, json={'ids': []})
    print('DELETE', path, '->', r.status_code, r.text[:160])
PY
```

```text
DELETE /projects/batch -> 422
{"detail":[{"type":"int_parsing","loc":["path","project_id"],
"msg":"Input should be a valid integer, unable to parse string as an integer",
"input":"batch"}]}

DELETE /chapters/batch-delete -> 422
{"detail":[{"type":"int_parsing","loc":["path","chapter_id"],
"msg":"Input should be a valid integer, unable to parse string as an integer",
"input":"batch-delete"}]}
```

---

## 7. Tests

```text
$ venv/bin/python -m pytest backend/tests -q
...
=========================== short test summary info ============================
ERROR backend/tests/test_chapters.py::test_create_chapter - TypeError: AsyncC...
ERROR backend/tests/test_chapters.py::test_create_chapter_for_non_existent_project
...
ERROR backend/tests/test_projects.py::test_delete_non_existent_project - Type...
12 warnings, 18 errors in 3.07s
```

Cause :

```text
TypeError: AsyncClient.__init__() got an unexpected keyword argument 'app'
```

`httpx` 0.28 a supprimé `app=` ; il faut `ASGITransport`.

---

## 8. Build frontend

```text
$ cd frontend && npx vite build --outDir /tmp/opencode/cyberplume-dist --emptyOutDir
vite v4.5.14 building for production...
DEPRECATION WARNING [legacy-js-api]: The legacy JS API is deprecated...
✓ 6591 modules transformed.
rendering chunks...
computing gzip size...
...
```

Le build **passe**. Avertissement Sass non bloquant.

---

## 9. Base de données

```text
$ python3 - <<'PY'
import sqlite3
c = sqlite3.connect('instance/cyberplume.db')
for (n,) in c.execute("select name from sqlite_master where type='table' order by name"):
    cnt = c.execute(f'select count(*) from "{n}"').fetchone()[0]
    print(n, cnt)
PY
```

```text
alembic_version 1
api_keys 3
chapters 4
characters 3
projects 2
scene_character_association 0
scene_characters 0
scenes 0
```

Deux tables d'association de scènes coexistent, toutes deux vides.

---

## 10. Incohérences frontend vérifiées par lecture

```text
$ grep -rn "config.apiUrl\|VITE_API_URL" frontend/src frontend/.env.example frontend/vite.config.js
frontend/.env.example:7:VITE_API_URL=http://127.0.0.1:8080/api
frontend/src/components/ApiKeysManager.vue:145:const apiUrl = import.meta.env.VITE_API_URL || '/api';
frontend/src/components/CharacterManager.vue:479: fetch(`${config.apiUrl}/api/characters/`, ...)
frontend/src/components/CharacterManager.vue:634: fetch(`${config.apiUrl}/api/characters/generate`, ...)
frontend/src/composables/useSceneIdeas.js:13: const VITE_API_URL = import.meta.env.VITE_API_URL || '/api';
frontend/src/composables/useSceneIdeas.js:23: `${VITE_API_URL}/ideas/scene/generate`
frontend/src/config.js:3: apiUrl: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8080',
```

Trois conventions :

- `config.js` : sans `/api` ;
- `.env.example` : avec `/api` ;
- `ApiKeysManager` : fallback `/api` puis concaténation.

```text
$ grep -n "rewrite" frontend/vite.config.js
rewrite: (path) => path.replace(/^\/api/, '')
```

```text
$ grep -rn "analyze-upload\|analyzed_style\|style_description" frontend/src backend/routers/style.py
frontend/src/composables/useAIActions.js:194: fetch(`/api/style/analyze-upload`, ...)
frontend/src/composables/useAIActions.js:210: return data.style_description;
backend/routers/style.py:...: return {"analyzed_style": analyzed_style}
```

Double incohérence : URL réécrite et clé de réponse différente.

---

## 11. Prompt de résumé

```text
$ grep -n "&lt;\|&gt;" backend/services/summary_service.py
...
&lt;instruction&gt;
...
&lt;/instruction&gt;
...
&lt;texte_a_resumer&gt;
...
```

Les balises sont échappées en HTML. Le LLM reçoit littéralement `&lt;instruction&gt;`.

---

## 12. Fichiers parasites

```text
$ ls -la sys test_temp.db setup.py
-rw-rw-r-- 1 houssen houssen    0 mai   23  2025 sys
-rw-r--r-- 1 houssen houssen 36864 mai   23  2025 test_temp.db
-rw-rw-r-- 1 houssen houssen  312 mai   23  2025 setup.py
```

```text
$ cat backend/fromage.py
(script d'essai Mistral, hors application)
```

---

## 13. Permissions

```text
$ ls -l .env backend/.env frontend/.env instance/cyberplume.db
-rw-rw-r-- .env
-rw-rw-r-- backend/.env
-rw-rw-r-- frontend/.env
-rw-rw-r-- instance/cyberplume.db
```

Lisibles par le groupe et les autres utilisateurs. À passer en `600`.

---

## 14. Ce que ces preuves ne couvrent pas

- Les appels réels aux providers IA (non exécutés).
- Le parcours complet dans un navigateur.
- La migration Vuetify/TipTap/Vite (non tentée).
- La restauration d'une sauvegarde (procédure documentée, non exécutée).

Ces points restent à valider manuellement après la phase 0.
