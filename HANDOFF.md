## Objectif
Refactoriser CyberPlume par phases sans réécriture, mono-utilisateur local : P1→P3 terminées, P4→P6 restantes.
## État
Fait : audit evaluation/ ; P1 auth clé API + cookie session sans secret frontend ; P2 préfixe /api + client HTTP unique ; P3 models/ + schemas/ + services export/analysis + lifespan + Alembic baseline + code mort purgé ; tests 23/23 verts. En cours : rien. Cassé : rien connu. Restant : durcissement (chmod 600, binding 127.0.0.1, cookie secure HTTPS) puis phases 4-5-6.
## Décisions
- Auth : API_KEY via x-api-key OU cookie cyberplume_session HttpOnly SameSite=Strict 30 j, jeton HMAC-SHA256 dérivé, pas de comptes ; /, /status, /api/auth/* et doc debug publiques.
- URL unique /api ; frontend sans secret (LoginView.vue, client unique frontend/src/api/client.js base /api, proxy Vite sans rewrite).
- Routeurs ≤250 lignes ; chapitres séparés de projects ; print→logging ; pas de aiosqlite/model_fields.update/on_event ; routeurs sans préfixe /api ; routes api avant app.include_router(api) en fin de main.py ; routes batch avant /{id} ; DELETE corps via client.request("DELETE",...) httpx 0.28.
- Alembic : baseline afb96878a642 + 7c1d9f2a4b10 drop scene_characters ; CYBERPLUME_DB_PATH base jetable ; prepend_sys_path=%(here)s/.. ; ne pas tester POST /api-keys-config/{provider} avec valeur bidon.
- Ne jamais changer CYBERPLUME_FERNET_KEY ; changer API_KEY invalide sessions pas données ; bande passante : jamais pip install / npm install.
## Prochain pas
1. Durcir : chmod 600 backend/.env et instance/cyberplume.db ; binding 127.0.0.1 dans docker-compose.yml ; secure=True cookie si HTTPS.
2. Phase 4 : evaluation/06-plan-de-refactorisation.md §7 (ai/prompt_builder.py, ai/base.py, SDK, modèles codés en dur).
3. Phase 5 : ESLint/Prettier frontend, make test, CI légère.
## Fichiers
- ~/cyberplume/evaluation/06-plan-de-refactorisation.md
- ~/cyberplume/backend/main.py
- ~/cyberplume/backend/security.py
- ~/cyberplume/backend/models/__init__.py
- ~/cyberplume/backend/schemas/__init__.py
- ~/cyberplume/backend/routers/auth.py
- ~/cyberplume/backend/alembic/versions/
- ~/cyberplume/frontend/src/api/client.js
- ~/cyberplume/docker-compose.yml
## Vérif
cd ~/cyberplume && venv/bin/python -m pytest backend/tests -q → 23 passed ; cd frontend && npm run build ; CYBERPLUME_DB_PATH=/tmp/essai.db venv/bin/alembic -c backend/alembic.ini upgrade head && check.
## Pièges
Tout est NON commité ; sauvegarde base réelle /tmp/opencode/cyberplume-backup-phase3.db ; ~/cyberplume est symlink vers /mnt/serveur/Mes-projets-GitHub/cyberplume.
