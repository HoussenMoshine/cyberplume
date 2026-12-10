# Évaluation et refactorisation de CyberPlume

**Date de l'évaluation :** 26 novembre 2026  
**Dépôt :** `HoussenMoshine/cyberplume`  
**Branche :** `main` — dernier commit `c28e665` (5 novembre 2026)  
**Périmètre :** audit en lecture seule, aucune modification de code.

---

## Pourquoi ce dossier

Le projet n'a pas été touché pendant plus d'un an. Cette évaluation répond à quatre questions :

1. **Où en est le projet réellement ?** Ce qui démarre, ce qui casse, ce qui n'a jamais été fini.
2. **Que faut-il refactoriser, et dans quel ordre ?** Un plan par phases, avec critères d'acceptation.
3. **Que faire des fournisseurs d'IA ?** Les SDK et les identifiants de modèles ont vieilli ; il faut une stratégie de mise à jour.
4. **Comment le relancer et le documenter ?** Le lancement multi-terminaux, le venv déplacé, Docker, tmux, et une documentation complète.

---

## Verdict en une page

CyberPlume est une **application locale fonctionnelle mais fragile**. Le cœur métier (projets, chapitres, personnages, export, appels IA) existe et répond. En revanche, l'infrastructure de développement s'est dégradée : **le venv est cassé parce que le dépôt a été déplacé**, les **tests ne passent plus**, l'**authentification n'est pas appliquée** sur la majorité des routes, et les **URL d'API sont incohérentes** entre le proxy Vite, `config.js` et les composants.

Ce n'est pas un projet à réécrire. C'est un projet à **stabiliser**, puis à **structurer**. Une réécriture complète coûterait plus cher que les corrections ciblées et ferait perdre l'historique des décisions consignées dans `banque-memoire/` et `docs/`.

### Notes par domaine

| Domaine | Note | Commentaire |
|---|---:|---|
| Fonctionnalités métier | 7/10 | CRUD, export, IA, résumés, analyse : le socle est là. |
| Architecture backend | 4/10 | Modèles mélangés, préfixes incohérents, duplication des prompts. |
| Architecture frontend | 4/10 | Composables utiles, mais pas de couche API unique, URLs divergentes. |
| Sécurité | 2/10 | Pas d'auth globale, clé API dans le bundle, CORS trop étroit. |
| Tests | 1/10 | 18 erreurs sur 18 tests ; `httpx` 0.28 incompatible avec le `conftest`. |
| Reproductibilité | 2/10 | venv non relogeable, dépendances non figées, `.env` dispersés. |
| Documentation | 5/10 | Abondante mais partiellement obsolète et contradictoire. |
| Dette technique | 3/10 | Nombreux correctifs empilés, code mort, `print()` partout. |

### Les 10 actions prioritaires

1. **Réparer le venv** (ou le recréer) : ses scripts pointent vers `/mnt/serveur/serveur/cyberplume`, chemin qui n'existe plus.
2. **Sauvegarder `instance/cyberplume.db`** avant toute manipulation.
3. **Appliquer l'authentification** par dépendance FastAPI sur tous les routeurs, pas seulement `/models/{provider}`.
4. **Retirer `VITE_API_KEY` du frontend** : tout ce qui est préfixé `VITE_` finit dans le bundle public.
5. **Unifier les préfixes d'API** : soit tout sous `/api`, soit tout à la racine, mais pas les deux.
6. **Centraliser les appels HTTP frontend** dans un seul module (`apiClient.js`) avec une base URL unique.
7. **Corriger le proxy Vite** : `/api` ne doit pas être supprimé si le backend expose `/api/...`.
8. **Réparer les tests** : migrer `AsyncClient(app=app)` vers `ASGITransport`, ajouter `pytest-asyncio` en mode strict.
9. **Mettre à jour la couche IA** : passer de `google-generativeai` à `google-genai`, supprimer les modèles codés en dur, lister dynamiquement.
10. **Documenter le lancement réel** (tmux ou deux terminaux) et supprimer les instructions qui ne fonctionnent plus.

---

## Plan de lecture

| Fichier | Contenu |
|---|---|
| [`01-etat-des-lieux.md`](./01-etat-des-lieux.md) | Ce qui marche, ce qui casse, inventaire des modules, santé du dépôt. |
| [`02-architecture-et-qualite.md`](./02-architecture-et-qualite.md) | Architecture réelle, dettes, bugs avec preuves et références. |
| [`03-securite.md`](./03-securite.md) | Authentification, secrets, CORS, chiffrement, uploads. |
| [`04-dependances-et-fournisseurs-ia.md`](./04-dependances-et-fournisseurs-ia.md) | Versions, SDK obsolètes, stratégie de mise à jour des providers. |
| [`05-lancement-et-environnement.md`](./05-lancement-et-environnement.md) | venv cassé, script multi-terminaux, tmux, Docker, variables d'environnement. |
| [`06-plan-de-refactorisation.md`](./06-plan-de-refactorisation.md) | Plan par phases, priorités, efforts, critères d'acceptation. |
| [`07-documentation-utilisation.md`](./07-documentation-utilisation.md) | Installation, configuration, lancement, dépannage, sauvegarde. |
| [`08-reference-api-et-donnees.md`](./08-reference-api-et-donnees.md) | Toutes les routes, modèles de données, formats d'export. |
| [`09-annexe-preuves.md`](./09-annexe-preuves.md) | Commandes et sorties qui étayent les constats. |

---

## Méthode et limites

**Ce qui a été fait :**

- Lecture intégrale du backend (4 772 lignes Python) et d'une grande partie du frontend (6 801 lignes JS/Vue).
- Inspection du schéma SQLite réel et des données présentes.
- Import de l'application avec des doublures pour les modèles spaCy, puis **sonde HTTP** sur les routes principales avec `TestClient`.
- Exécution de la suite de tests.
- Build de production Vite.
- Lecture de l'historique Git, du README, de `docs/` et de `banque-memoire/`.

**Ce qui n'a pas été fait :**

- Aucun appel réel aux API Gemini, Mistral ou OpenRouter (coût et bande passante).
- Aucun clic exhaustif dans l'interface graphique.
- Aucune modification de fichier de code, de configuration ou de base de données.

**Conséquence :** les conclusions sur les routes et les bugs sont vérifiées par lecture et par sonde HTTP. Les conclusions sur l'expérience utilisateur finale restent à confirmer par un test manuel après stabilisation.

---

## Règle d'or avant de commencer

> **Ne rien coder avant d'avoir sauvegardé la base et réparé l'environnement.**

La base `instance/cyberplume.db` contient 2 projets, 4 chapitres, 3 personnages et 3 clés API chiffrées. Sans la clé `CYBERPLUME_FERNET_KEY` actuelle, les clés API stockées deviennent illisibles. La sauvegarde de `backend/.env` est donc aussi importante que celle de la base.
