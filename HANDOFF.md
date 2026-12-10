## Objectif
Refactoriser CyberPlume par phases sans réécriture, mono-utilisateur local : P1→P3 + durcissement + P4 structure terminées, reste migrations SDK puis P5→P6.
## État
Fait : P1 auth clé API + cookie session sans secret frontend ; P2 préfixe /api + client HTTP unique ; P3 models/ + schemas/ + services export/analysis + lifespan + Alembic baseline + code mort purgé ; durcissement : chmod 600 (.env x2 + db), docker 127.0.0.1, cookie secure piloté par CYBERPLUME_COOKIE_SECURE (défaut false) ; P4a hors-ligne : ai_services/base.py (AIProviderError, GenerationRequest interne) + prompt_builder.py unique, 3 adaptateurs réécrits dessus, OpenRouter httpx async + 1 réessai 429/5xx/timeout, timeouts (AI_TIMEOUT_SECONDS 90 : Mistral timeout_ms, Gemini wait_for, httpx), modèles par défaut en config (DEFAULT_GEMINI_MODEL etc.), frontend defaultModel=null (1er modèle du listing), list_models() async, logs prompts → longueurs. Bug corrigé au passage : CharacterContext sans backstory faisait planter toute génération avec contexte personnage. Commits b0936b4 (P1-P3) + tranche durcissement/P4a. Tests 47/47 verts (23 anciens + 24 nouveaux test_prompt_builder). En cours : rien. Cassé : rien connu.
Restant : migrations SDK (google-genai, mistralai 3.9 — install à autoriser explicitement, bande passante) puis P5 (ESLint/Prettier, make test, CI légère — ESLint = npm install aussi) et P6 frontend (47 console.log, CharacterManager 788 l., EditorComponent 457 l.).
## Décisions
- Auth : API_KEY via x-api-key OU cookie cyberplume_session HttpOnly SameSite=Strict 30 j, jeton HMAC-SHA256 dérivé, pas de comptes ; /, /status, /api/auth/* et doc debug publiques.
- URL unique /api ; frontend sans secret (LoginView.vue, client unique frontend/src/api/client.js base /api, proxy Vite sans rewrite).
- Routeurs ≤250 lignes ; chapitres séparés de projects ; print→logging ; pas de aiosqlite/model_fields.update/on_event ; routeurs sans préfixe /api ; routes api avant app.include_router(api) en fin de main.py ; routes batch avant /{id} ; DELETE corps via client.request("DELETE",...) httpx 0.28.
- Alembic : baseline afb96878a642 + 7c1d9f2a4b10 drop scene_characters ; CYBERPLUME_DB_PATH base jetable ; prepend_sys_path=%(here)s/.. ; ne pas tester POST /api-keys-config/{provider} avec valeur bidon.
- IA : generate(GenerationRequest interne) + list_models() async partout ; AIProviderError(ValueError) avec status_code (401 clé, 429 quota, 404 modèle, 504 timeout, 422 bloqué, 502 reste) capturée en premier dans main/characters/ideas/style ; prompt « scène » canonique = ex-Gemini v4 pour les 3 providers ; Mistral garde safe_prompt (valide en 1.7.0 vérifié, à retirer en migration 3.9) ; réponses vides → AIProviderError (plus de chaînes « Erreur… ») ; défauts modèles = config env, listing /api/models/{provider} fait foi.
- Ne jamais changer CYBERPLUME_FERNET_KEY ; changer API_KEY invalide sessions pas données ; bande passante : jamais pip install / npm install sans autorisation explicite.
## Prochain pas
1. Sur autorisation : pip install google-genai + mistralai 3.9, migrer les 2 adaptateurs (Gemini : client par instance, types google.genai ; Mistral : retirer safe_prompt), tester chaque provider avec un prompt court.
2. Phase 5 : ESLint/Prettier frontend, Makefile (make test), CI légère.
3. Phase 6 : nettoyer le frontend (logger, découpage composants, 47 console.log).
## Fichiers
- ~/cyberplume/evaluation/06-plan-de-refactorisation.md (§7 = phase 4)
- ~/cyberplume/backend/main.py
- ~/cyberplume/backend/security.py
- ~/cyberplume/backend/models/__init__.py
- ~/cyberplume/backend/schemas/__init__.py
- ~/cyberplume/backend/routers/auth.py
- ~/cyberplume/backend/ai_services/ (base.py, prompt_builder.py, factory.py, *_adapter.py)
- ~/cyberplume/backend/alembic/versions/
- ~/cyberplume/frontend/src/api/client.js
- ~/cyberplume/docker-compose.yml
## Vérif
cd ~/cyberplume && venv/bin/python -m pytest backend/tests -q → 47 passed ; cd frontend && npm run build ; CYBERPLUME_DB_PATH=/tmp/essai.db venv/bin/alembic -c backend/alembic.ini upgrade head && check.
## Pièges
Sauvegarde base + .env pré-phase4 : /tmp/opencode/cyberplume-backup-phase3.db et cyberplume-env-backup-phase3.env (vérifier qu'elles existent encore, /tmp peut être purgé) ; ~/cyberplume est symlink vers /mnt/serveur/Mes-projets-GitHub/cyberplume ; CYBERPLUME_COOKIE_SECURE=true seulement derrière HTTPS sinon login impossible en HTTP local ; ne pas recréer de modèle par défaut en dur dans les adaptateurs/frontend (config + listing uniquement).
