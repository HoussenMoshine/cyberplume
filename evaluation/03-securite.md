# 03 — Sécurité

**Objet :** évaluer les risques réels de CyberPlume dans son contexte d'usage (application locale, mono-utilisateur), puis proposer des correctifs proportionnés.

> **Principe de proportionnalité :** CyberPlume n'est pas un service bancaire. Il n'a pas besoin d'un système d'authentification complexe. Il a besoin d'**une barrière simple mais réelle** entre le monde extérieur et vos romans, vos clés API et votre base.

---

## 1. Modèle de menace

### Ce que CyberPlume protège

| Actif | Sensibilité |
|---|---|
| Manuscrits, projets, chapitres | Élevée (vie privée, propriété intellectuelle). |
| Clés API Gemini / Mistral / OpenRouter | Élevée (coût financier, abus). |
| `CYBERPLUME_FERNET_KEY` | Critique (déchiffre toutes les clés). |
| Base SQLite | Élevée. |

### Contre qui

| Menace | Réalisme |
|---|---|
| Un autre processus local (script, malware, extension navigateur) | **Élevé** |
| Un site web malveillant ouvert dans le navigateur | Moyen |
| Une autre machine du réseau local (si le backend écoute sur `0.0.0.0`) | Moyen |
| Un accès physique à la machine | Faible à moyen |
| Une attaque à distance via Internet | Faible si le port n'est pas exposé |

### Ce que CyberPlume **ne** protège pas

- Vol du disque ou de la sauvegarde : la base n'est pas chiffrée au repos.
- Accès root : un attaquant avec les droits de l'utilisateur peut lire `.env` et la base.
- Fuite par le frontend : la clé `VITE_API_KEY` est dans le bundle.

---

## 2. Constats

### S1 — Critique : aucune authentification sur la majorité des routes

**Constat vérifié :**

```text
GET /projects                  → 200 sans en-tête
GET /api/characters/           → 200 sans en-tête
GET /api-keys-config/status    → 200 sans en-tête
```

Le frontend envoie `x-api-key` partout, mais le backend ne le vérifie que dans :

```python
# backend/main.py, route /models/{provider}
if x_api_key != settings.api_key:
    raise HTTPException(status_code=401, detail="Invalid API Key")
```

Toutes les autres routes — projets, chapitres, personnages, scènes, export, analyse, résumé, idées, **et la gestion des clés API** — sont ouvertes.

**Impact :**

- lecture et modification de tous les manuscrits ;
- suppression de projets ;
- **écriture et suppression des clés API** via `POST/DELETE /api-keys-config/{provider}` ;
- déclenchement d'appels IA coûteux avec vos clés.

**Correctif recommandé :** une dépendance FastAPI unique, appliquée au niveau de l'application ou de chaque routeur.

```python
# backend/security.py (cible)
from fastapi import Header, HTTPException, status
from .config import settings

async def verify_api_key(x_api_key: str | None = Header(default=None)):
    if not settings.api_key or x_api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API invalide ou absente",
        )
```

Puis :

```python
app.include_router(projects.router, dependencies=[Depends(verify_api_key)])
```

**Exception à prévoir :** `GET /status` peut rester public (il n'expose pas de données sensibles), mais il ne doit pas révéler plus que `{"status": "ok"}`. Aujourd'hui il révèle quels providers ont une clé.

**Point d'attention :** `settings.api_key` est obligatoire (`Field(...)`). Si `backend/.env` est absent, l'application ne démarre pas. C'est un bon comportement, à conserver.

---

### S2 — Critique : la clé API est dans le bundle frontend

`frontend/src/config.js` :

```js
export const config = {
  apiKey: import.meta.env.VITE_API_KEY,
  // …
};
```

Vite **injecte toute variable `VITE_*` dans le code client**. La clé est donc lisible par quiconque ouvre le bundle, et par toute extension navigateur.

**Impact :** si le backend applique correctement l'authentification, la clé frontend devient le seul rempart… et elle est publique. Autant dire zéro.

**Correctifs possibles, par ordre de préférence :**

1. **Ne pas exposer de clé au frontend.** Le backend et le frontend tournent sur la même machine : utiliser un **cookie de session** `HttpOnly` émis après une page de connexion locale, ou un jeton stocké côté serveur et injecté par le proxy.
2. **Si l'on garde une clé partagée**, la considérer comme un simple **jeton anti-CSRF**, pas comme un secret. La vraie protection est alors le binding `127.0.0.1` + une vérification d'origine stricte.
3. **Minimum viable :** générer un jeton aléatoire au premier lancement, le stocker dans `backend/.env`, et le servir au frontend **via une route d'initialisation protégée par l'origine** — ce qui reste fragile.

**Recommandation pragmatique pour ce projet :** option 1 légère — une page de connexion locale qui pose un cookie `HttpOnly`, `SameSite=Strict`, et une dépendance `verify_session` sur les routes. Pas de comptes, pas de mots de passe complexes : un secret local unique.

---

### S3 — Élevée : CORS trop étroit et mal aligné

```python
allow_origins=["http://localhost:5173"]
```

Problèmes :

- `http://127.0.0.1:5173` est refusé, alors que Vite peut afficher cette URL.
- Si le frontend est servi depuis un autre port ou un autre hôte, tout casse.
- En Docker, l'origine reste `http://localhost:5173` côté navigateur, donc ça marche ; mais toute variation casse.

**Correctif :** autoriser explicitement les deux origines de développement :

```python
allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
```

Et **ne jamais** utiliser `allow_origins=["*"]` avec `allow_credentials=True`.

---

### S4 — Élevée : exposition réseau via Docker et `0.0.0.0`

Le script natif lance `uvicorn backend.main:app --port 8080` : uvicorn écoute par défaut sur `127.0.0.1`, ce qui est bien.

Mais :

- `backend/main.py` contient `uvicorn.run(..., host="0.0.0.0")` dans le bloc `__main__` ;
- `Dockerfile.backend` lance `--host 0.0.0.0` ;
- `docker-compose.yml` mappe `8080:8080`.

Sans authentification (S1), cela signifie que **toute machine du réseau local peut lire et modifier vos romans** si le pare-feu le permet.

**Correctif :**

- en natif, garder `127.0.0.1` ;
- en Docker, mapper `127.0.0.1:8080:8080` et `127.0.0.1:5173:5173` ;
- appliquer S1 avant toute exposition réseau.

---

### S5 — Moyenne : clé Fernet éphémère et perte de données

`backend/config.py` génère une clé Fernet si `CYBERPLUME_FERNET_KEY` est absente, l'affiche dans la console, et **ne la persiste pas**. Si l'utilisateur ne la copie pas dans `backend/.env`, le redémarrage suivant génère une nouvelle clé et **les clés API stockées deviennent indéchiffrables**.

**Impact :** perte des clés API (pas des romans), obligation de les ressaisir. C'est gênant mais réparable. En revanche, si l'utilisateur ne comprend pas le message, il peut croire à une corruption.

**Correctifs :**

- au premier lancement, **écrire automatiquement** la clé dans `backend/.env` (avec sauvegarde préalable) ;
- ou refuser de démarrer avec un message clair ;
- ajouter une commande de rotation de clé qui réchiffre les entrées existantes.

**Note :** la clé actuelle est bien présente dans `backend/.env` (longueur cohérente avec une clé Fernet). Le risque est donc latent, pas actif.

---

### S6 — Moyenne : permissions des fichiers de secrets

```text
-rw-rw-r-- backend/.env
-rw-rw-r-- .env
-rw-rw-r-- frontend/.env
-rw-rw-r-- instance/cyberplume.db
```

Les fichiers sont lisibles par le groupe et par tous les utilisateurs. Sur une machine mono-utilisateur, l'exposition est limitée, mais c'est une mauvaise habitude.

**Correctif :**

```bash
chmod 600 backend/.env .env frontend/.env instance/cyberplume.db
```

Et vérifier que les sauvegardes (`/mnt/serveur/serveur/cyberplume-sauvegarde`) ont les mêmes restrictions.

---

### S7 — Moyenne : upload sans limite de taille ni de type réel

`POST /api/style/analyze-upload` accepte un fichier, l'extrait (PDF, DOCX, ODT, TXT) puis l'envoie à un LLM. Le texte envoyé au LLM est **tronqué à 15 000 caractères** (bon point), mais le fichier est **lu intégralement en mémoire** sans limite de taille, et le type réel n'est pas vérifié (seule l'extension est utilisée).

**Impact :**

- un fichier volumineux peut saturer la mémoire ou le disque ;
- un fichier malformé peut faire échouer l'extraction (erreur 500) ;
- un PDF de plusieurs centaines de Mo peut consommer de la bande passante inutilement.

**Correctifs :**

- limiter la taille **avant** `await file.read()` (par exemple 10 Mo) ;
- vérifier la signature du fichier, pas seulement l'extension ;
- garder la troncature à 15 000 caractères, mais la rendre configurable ;
- retourner une erreur 413 claire.

---

### S8 — Faible : pas d'en-têtes de sécurité HTTP

Aucun `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options` ni `Referrer-Policy`. Pour une application locale servie par Vite, l'impact est faible, mais un CSP aiderait à limiter les injections si du HTML utilisateur est un jour rendu.

**Correctif :** ajouter un middleware léger en production, et un CSP adapté à Vite en développement.

---

### S9 — Faible : pas de protection CSRF explicite

Les routes de modification attendent du JSON, ce qui déclenche un preflight CORS et bloque la plupart des requêtes intersites « simples ». C'est une protection **accidentelle**, pas une protection conçue.

**Correctif :** si un cookie de session est introduit (S2), ajouter un jeton CSRF ou utiliser `SameSite=Strict` + vérification d'origine.

---

### S10 — Faible : injection SQL

Aucune requête SQL brute n'a été trouvée : le projet utilise l'ORM SQLAlchemy. Le risque d'injection SQL est donc **faible**. À préserver : ne pas introduire de `text(f"...")` avec des entrées utilisateur.

---

### S11 — Faible : XSS stocké

Le contenu des chapitres est du HTML TipTap. Il est réinjecté via `editor.commands.setContent(contentToLoad)`. TipTap/ProseMirror filtre les nœuds inconnus et n'exécute pas les scripts, ce qui limite le risque.

Mais :

- aucun `v-html` n'a été trouvé (bon point) ;
- aucune sanitisation explicite avant export PDF/DOCX ;
- `xhtml2pdf` peut interpréter des ressources distantes présentes dans le HTML.

**Correctif :** sanitiser le HTML à l'entrée (DOMPurify côté frontend ou `bleach` côté backend) et désactiver les ressources distantes dans l'export PDF.

---

### S12 — Faible : dépendances obsolètes

`google-generativeai` est déprécié, `xhtml2pdf` et `EbookLib` sont anciens. Une dépendance obsolète n'est pas forcément vulnérable, mais elle ne reçoit plus de correctifs.

**Correctif :** voir [`04-dependances-et-fournisseurs-ia.md`](./04-dependances-et-fournisseurs-ia.md), puis exécuter un audit (`pip-audit`, `npm audit`) **après** avoir figé les versions.

---

## 3. Matrice de risque

| ID | Risque | Probabilité | Impact | Niveau | Priorité |
|---|---|---|---|---|---|
| S1 | Routes non authentifiées | Certaine | Élevé | **Critique** | P0 |
| S2 | Clé API dans le bundle | Certaine | Élevé | **Critique** | P0 |
| S4 | Exposition `0.0.0.0` sans auth | Moyenne | Élevé | **Élevé** | P0 |
| S3 | CORS mal aligné | Certaine | Moyen | Élevé | P1 |
| S5 | Clé Fernet éphémère | Moyenne | Moyen | Moyen | P1 |
| S6 | Permissions `664` | Certaine | Faible/Moyen | Moyen | P1 |
| S7 | Upload sans limite | Moyenne | Moyen | Moyen | P2 |
| S8 | En-têtes absents | Certaine | Faible | Faible | P3 |
| S9 | CSRF non conçu | Faible | Moyen | Faible | P3 |
| S10 | Injection SQL | Très faible | Élevé | Faible | P3 |
| S11 | XSS stocké | Faible | Moyen | Faible | P2 |
| S12 | Dépendances obsolètes | Moyenne | Variable | Moyen | P2 |

---

## 4. Plan de sécurisation minimal

### Étape 1 — Fermer la porte (1/2 journée)

1. Créer `backend/security.py` avec `verify_api_key`.
2. L'appliquer à tous les routeurs sauf `/status` et `/docs` (à restreindre en production).
3. Vérifier avec `curl` que sans en-tête, tout renvoie 401.
4. Passer `docker-compose` en `127.0.0.1:8080:8080` et `127.0.0.1:5173:5173`.

### Étape 2 — Arrêter de publier le secret (1/2 journée)

1. Décider entre cookie de session et jeton anti-CSRF.
2. Si jeton : le documenter comme **non secret** et assumer que la vraie barrière est locale.
3. Si cookie : implémenter une page de connexion minimale et `SameSite=Strict`.

### Étape 3 — Durcir les fichiers (15 minutes)

```bash
chmod 600 backend/.env .env frontend/.env instance/cyberplume.db
```

### Étape 4 — Uploads et HTML (1 journée)

1. Limite de taille et de type.
2. Troncature du texte envoyé au LLM.
3. Sanitisation HTML à l'entrée ou à l'export.

### Étape 5 — Audit (1/2 journée)

```bash
venv/bin/python -m pip install pip-audit
venv/bin/python -m pip-audit
cd frontend && npm audit
```

Ne pas lancer ces commandes avant d'avoir figé les versions : sinon l'audit signalera surtout du bruit.

---

## 5. Ce qu'il ne faut **pas** faire

- **Ne pas ajouter un système de comptes multi-utilisateurs.** Le besoin n'existe pas et cela multiplierait les surfaces d'attaque.
- **Ne pas mettre HTTPS en local** sans certificat auto-signé : le navigateur affichera des avertissements et l'expérience se dégradera. Le binding `127.0.0.1` suffit.
- **Ne pas stocker la clé Fernet dans la base.** Elle doit rester dans `.env`, séparée des données qu'elle chiffre.
- **Ne pas afficher les clés API dans l'interface.** Le backend renvoie déjà `has_key_set`, pas la clé : c'est correct, à conserver.

---

## 6. Conclusion

Le risque n'est pas théorique : aujourd'hui, **un simple `curl` suffit à supprimer un projet ou à remplacer une clé API**. C'est le premier chantier, avant toute refactorisation esthétique.

La bonne nouvelle est que la correction est **petite** : une dépendance FastAPI, une décision sur le jeton frontend, deux lignes de CORS, et des permissions de fichiers. Une demi-journée bien employée suffit à changer radicalement le niveau de sécurité.
