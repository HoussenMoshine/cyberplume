## Objectif
Refactoriser CyberPlume par phases sans réécriture, mono-utilisateur local : P1→P3 + durcissement + P4 complète (structure + migrations SDK) terminées, reste P5→P6.
## État
Fait : P1 auth clé API + cookie session sans secret frontend ; P2 préfixe /api + client HTTP unique ; P3 models/ + schemas/ + services export/analysis + lifespan + Alembic baseline + code mort purgé ; durcissement : chmod 600 (.env x2 + db), docker 127.0.0.1, cookie secure piloté par CYBERPLUME_COOKIE_SECURE (défaut false) ; P4a : ai_services/base.py (AIProviderError, GenerationRequest interne) + prompt_builder.py unique, 3 adaptateurs réécrits dessus, OpenRouter httpx async + 1 réessai 429/5xx/timeout, timeouts (AI_TIMEOUT_SECONDS 90), modèles par défaut en config, frontend defaultModel=null (1er modèle du listing), list_models() async, logs prompts → longueurs ; P4 SDK (10/12/2026, installs autorisés) : google-genai 2.33.0 (client par instance, aio generate/list, SafetySetting) + mistralai 3.11.0 (mistralai.client.Mistral, list_async) installés et adaptateurs migrés ; requirements.txt épinglé sur ces versions, ancien google-generativeai désinstallé. Vérifié en réel avec les clés DB : listings OK (Gemini 50, Mistral 51, OpenRouter 438), générations OK Gemini (défaut gemini-3.5-flash) et OpenRouter (openai/gpt-4o-mini), Mistral en 429 quota de compte sur small ET medium (modèles valides, défaut mistral-small-latest conservé) ; clé invalide → erreurs normalisées réelles (400 Google / 401 Mistral / 401 OpenRouter). Bug corrigé en P4a : CharacterContext sans backstory faisait planter toute génération avec contexte personnage. Commits b0936b4 (P1-P3) + 067431f (durcissement/P4a) + tranche SDK. Tests 55/55 verts (23 anciens + 24 prompt_builder + 8 adaptateurs mockés). En cours : rien. Cassé : rien connu.
Restant : P5 (ESLint/Prettier = npm install à autoriser, Makefile make test, CI légère) et P6 frontend (47 console.log, CharacterManager 788 l., EditorComponent 457 l.). Troncature longs chapitres (04 §8) = chantier séparé.
## Décisions
- Auth : API_KEY via x-api-key OU cookie cyberplume_session HttpOnly SameSite=Strict 30 j, jeton HMAC-SHA256 dérivé, pas de comptes ; /, /status, /api/auth/* et doc debug publiques.
- URL unique /api ; frontend sans secret (LoginView.vue, client unique frontend/src/api/client.js base /api, proxy Vite sans rewrite).
- Routeurs ≤250 lignes ; chapitres séparés de projects ; print→logging ; pas de aiosqlite/model_fields.update/on_event ; routeurs sans préfixe /api ; routes api avant app.include_router(api) en fin de main.py ; routes batch avant /{id} ; DELETE corps via client.request("DELETE",...) httpx 0.28.
- Alembic : baseline afb96878a642 + 7c1d9f2a4b10 drop scene_characters ; CYBERPLUME_DB_PATH base jetable ; prepend_sys_path=%(here)s/.. ; ne pas tester POST /api-keys-config/{provider} avec valeur bidon.
- IA : generate(GenerationRequest interne) + list_models() async partout ; AIProviderError(ValueError) avec status_code (401 clé, 429 quota, 404 modèle, 504 timeout, 422 bloqué, 502 reste) capturée en premier dans main/characters/ideas/style ; prompt « scène » canonique = ex-Gemini v4 pour les 3 providers ; Mistral garde safe_prompt (toujours présent en 3.11.0, vérifié par introspection — l'hypothèse du plan « supprimé » était fausse) ; réponses vides → AIProviderError (plus de chaînes « Erreur… ») ; défauts modèles = config env, listing /api/models/{provider} fait foi ; défauts vérifiés en réel le 10/12/2026 : gemini-3.5-flash, mistral-small-latest, openai/gpt-4o-mini (anciens défauts morts : gemini-1.5-flash-latest et gemini-2.5-flash en 404, openai/gpt-3.5-turbo retiré d'OpenRouter) ; Gemini = client google-genai par instance (HttpOptions timeout) + wait_for ; Mistral = mistralai.client.Mistral + models.list_async natif.
- Ne jamais changer CYBERPLUME_FERNET_KEY ; changer API_KEY invalide sessions pas données ; bande passante : jamais pip install / npm install sans autorisation explicite.
## Prochain pas
1. Phase 5 : Makefile (make test) sans install ; ESLint/Prettier frontend et CI légère sur autorisation (npm install = bande passante).
2. Phase 6 : nettoyer le frontend (logger, découpage composants, 47 console.log).
3. Plus tard : troncature/découpage des longs chapitres avant résumé/analyse (04 §8).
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
cd ~/cyberplume && venv/bin/python -m pytest backend/tests -q → 55 passed ; cd frontend && npm run build ; CYBERPLUME_DB_PATH=/tmp/essai.db venv/bin/alembic -c backend/alembic.ini upgrade head && check.
## Pièges
Sauvegardes : les copies /tmp/opencode/*phase3* ont été perdues au redémarrage du 10/12 (Ne jamais se fier à /tmp pour une sauvegarde durable) ; copie durable actuelle : instance/cyberplume-backup-pre-sdk.db (gitignorée) ; ~/cyberplume est symlink vers /mnt/serveur/Mes-projets-GitHub/cyberplume ; CYBERPLUME_COOKIE_SECURE=true seulement derrière HTTPS sinon login impossible en HTTP local ; ne pas recréer de modèle par défaut en dur dans les adaptateurs/frontend (config + listing uniquement) ; les IDs de modèles meurent vite (vérifier par list_models avant de changer un défaut) ; DISCIPLINE PROCESSUS (crash du 10/12 causé par une boucle infinie dans un mock de test, pas par logfire) : installs/tests longs au premier plan uniquement, toujours avec garde-fou `timeout NNN`, jamais de boucle non bornée dans les mocks.
