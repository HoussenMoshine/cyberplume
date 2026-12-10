# 04 — Dépendances et fournisseurs d'IA

**Objet :** inventorier les versions, identifier ce qui est obsolète, et définir une stratégie de mise à jour réaliste pour une machine ancienne et une connexion limitée.

> Les versions « dernier stable » ci-dessous ont été relevées le **26 novembre 2026** via `pip index versions` et `npm view`. Elles bougeront : la stratégie compte plus que les numéros.

---

## 1. Backend — état des versions

| Paquet | Déclaré / installé | Dernier stable (26/11/2026) | Écart | Risque |
|---|---|---|---|---|
| `fastapi` | `>=0.104` / 0.115.11 | **0.162.5** | Moyen | Dépréciations (`on_event`). |
| `uvicorn` | `>=0.24` / 0.34.0 | **0.54.0** | Moyen | Faible. |
| `pydantic` | `>=2.6` / 2.10.6 | **2.14.4** | Faible | Faible. |
| `pydantic-settings` | `>=2.0.3` / 2.8.1 | dernière 2.x | Faible | Faible. |
| `sqlalchemy` | `>=2.0.23` / 2.0.39 | **2.0.58** | Faible | Faible. |
| `alembic` | `>=1.13.1` / 1.16.1 | **1.20.1** | Moyen | Faible. |
| `mistralai` | **`==1.7.0`** | **3.9.0** | **Majeur** | **Élevé** : API changée. |
| `google-generativeai` | `>=0.3.0` / 0.8.4 | **déprécié** → `google-genai` **2.33.0** | **Majeur** | **Élevé** : SDK remplacé. |
| `openai` | **`==1.78.1`** | **3.59.0** | **Majeur** | Moyen (utilisé pour OpenRouter). |
| `spacy` | `>=3.7` / 3.8.5 | **3.8.18** | Faible | Faible. |
| `pytest` | `>=7.0` / 8.3.5 | **9.2.0** | **Majeur** | Moyen (tests à réécrire). |
| `pytest-asyncio` | `>=0.21.0` / 0.26.0 | dernière | Moyen | Configuration à revoir. |
| `httpx` | `==0.28.1` | **0.28.1** | Aucun | **Le harnais de test est incompatible.** |
| `python-docx` | `>=1.1.0` / 1.1.2 | **1.2.0** | Faible | Faible. |
| `xhtml2pdf` | `>=0.2.11` / 0.2.17 | **0.2.29** | Faible | Faible. |
| `EbookLib` | `>=0.18` / 0.18 | **0.21** | Faible | Faible. |
| `pypdf` | `>=4.0.0` / 5.4.0 | **7.1.1** | **Majeur** | Moyen (API d'extraction). |
| `beautifulsoup4` | `>=4.12.0` / 4.13.4 | **4.15.0** | Faible | Faible. |
| `aiosqlite` | `>=0.17.0` / 0.21.0 | dernière | — | Inutile si la base reste synchrone. |
| `python-multipart` | `>=0.0.7` | dernière | Faible | Requis pour l'upload. |
| `cryptography` | `>=42.0.0` | dernière | Faible | Faible. |

### Constats

1. **Aucune version n'est figée** (sauf `mistralai`, `openai`, `httpx`). `requirements.txt` utilise des `>=`, ce qui rend les installations non reproductibles.
2. **`google-generativeai` est un cul-de-sac.** Google pousse `google-genai`. Rester sur l'ancien SDK, c'est accumuler du risque.
3. **`mistralai` 1.7.0 → 3.9.0** est un saut de deux majeures. L'adaptateur utilise `safe_prompt`, paramètre qui a probablement disparu.
4. **`openai` 1.78.1 → 3.59.0** est un saut majeur. L'adaptateur OpenRouter utilise `requests`, pas le SDK OpenAI : la mise à jour n'est donc pas bloquante, mais c'est l'occasion de passer à `httpx` asynchrone.
5. **`pytest` 9** impose de revoir la configuration asyncio.
6. **`httpx` est déjà à jour**, mais le code de test utilise une API supprimée. Le problème n'est pas la version, c'est le code.

---

## 2. Frontend — état des versions

| Paquet | Déclaré / installé | Dernier stable (26/11/2026) | Écart | Risque |
|---|---|---|---|---|
| `vue` | `^3.3.4` / 3.5.14 | **3.5.46** | Faible | Faible. |
| `vuetify` | **`3.3.11` épinglé** | **4.3.4** | **Majeur** | **Élevé** : migration 3 → 4. |
| `vite` | `^4.5.0` / 4.5.14 | **8.3.8** | **Majeur** | Moyen : Node 20.19+. |
| `@vitejs/plugin-vue` | `^4.4.0` / 4.6.2 | **6.0.11** | **Majeur** | Lié à Vite. |
| `vite-plugin-vuetify` | `^1.0.0` / 1.0.2 | **2.1.3** | **Majeur** | Lié à Vuetify 4. |
| `@tiptap/*` | `^2.12.0` / 2.12.0 | **3.35.0** | **Majeur** | Moyen : API d'extensions. |
| `axios` | `^1.8.4` / 1.9.0 | **1.21.1** | Faible | Faible. |
| `sass` | `^1.87.0` / 1.89.0 | **1.108.2** | Faible | Avertissement API legacy. |
| `vuedraggable` | `^4.1.0` | 4.x | Faible | Faible. |

### Constats

1. **Vuetify est épinglé à 3.3.11**, alors que la branche 4 est sortie. C'est probablement volontaire : une migration Vuetify est visuelle et touche tous les composants. À planifier **séparément**, pas au milieu d'une refactorisation backend.
2. **Vite 4 → 8** est un saut important. Node 26 est installé, donc c'est possible, mais les plugins doivent suivre.
3. **TipTap 2 → 3** change la façon de déclarer certaines extensions. L'éditeur est le cœur du produit : migration à tester manuellement.
4. **Le build actuel passe** avec Vite 4 et Vuetify 3.3.11. C'est un acquis à ne pas casser.

---

## 3. Stratégie de mise à jour : deux pistes

Il ne faut **pas** tout mettre à jour en même temps. Une mise à jour globale sur un projet sans tests est une loterie.

### Piste A — Consolidation sans risque majeur (à faire d'abord)

Objectif : rendre l'installation reproductible et corriger les incompatibilités bloquantes, **sans changer de majeure**.

1. **Figer les versions** dans `requirements.txt` avec `==` (ou un `requirements.lock` généré par `pip freeze`).
2. Mettre à jour **dans la même majeure** :
   - `sqlalchemy` 2.0.58,
   - `pydantic` 2.14.x,
   - `fastapi` 0.162.x (vérifier `on_event` → `lifespan`),
   - `uvicorn` 0.54.x,
   - `alembic` 1.20.x,
   - `spacy` 3.8.18,
   - `python-docx` 1.2.0,
   - `xhtml2pdf` 0.2.29,
   - `EbookLib` 0.21,
   - `beautifulsoup4` 4.15.x.
3. **Réparer les tests avant** de toucher aux majeures (voir piste B).
4. Créer un `constraints.txt` pour éviter les dérives.

**Gain :** installation reproductible, correctifs de sécurité, aucune surprise visuelle.

### Piste B — Migrations majeures (ensuite, une par une)

Ordre recommandé, du moins risqué au plus risqué :

| Étape | Migration | Effort | Prérequis |
|---|---|---|---|
| B1 | `pypdf` 5.4 → 7 | 1 h | Tester l'extraction PDF. |
| B2 | `pytest` 8.3.5 → 9 + `pytest-asyncio` | 1/2 j | Réécrire `conftest.py`. |
| B3 | `openai` 1 → 3 (ou suppression au profit de `httpx`) | 1/2 j | Tester OpenRouter. |
| B4 | `mistralai` 1.7 → 3.9 | 1 j | Tester `safe_prompt`, `complete_async`, `models.list`. |
| B5 | `google-generativeai` → `google-genai` 2.33 | 1 j | Tester génération, listing, safety settings. |
| B6 | Vite 4 → 8 + `plugin-vue` 6 | 1 j | Build + dev server. |
| B7 | TipTap 2 → 3 | 1–2 j | Éditeur, extensions, bulles, placeholders. |
| B8 | Vuetify 3.3 → 4.3 | 3–5 j | **Toute l'interface**. À faire seul, avec captures avant/après. |

**Règle :** une étape = une branche = un commit = un test manuel documenté. Si ça casse, on revient en arrière sans mélanger les causes.

---

## 4. Migration Gemini : de `google-generativeai` à `google-genai`

### Pourquoi

`google-generativeai` est l'ancien SDK. Le nouveau est `google-genai` (version 2.33.0 au 26/11/2026). Rester sur l'ancien, c'est :

- ne plus recevoir de correctifs ;
- ne pas avoir accès aux nouveaux modèles ;
- risquer une rupture d'API sans préavis.

### Différences principales

| Ancien (`google-generativeai`) | Nouveau (`google-genai`) |
|---|---|
| `genai.configure(api_key=...)` | `client = genai.Client(api_key=...)` |
| `genai.GenerativeModel(...)` | `client.models.generate_content(model=..., contents=...)` |
| `genai.list_models()` | `client.models.list()` |
| `generate_content_async` | `client.aio.models.generate_content` |
| `GenerationConfig`, `HarmCategory` | types équivalents dans `google.genai.types` |

### Ce qu'il faut changer dans l'adaptateur

1. Remplacer l'import et l'initialisation.
2. Passer le client en attribut de l'adaptateur, pas en configuration globale (`genai.configure` est un état global, ce qui est fragile si plusieurs clés coexistent).
3. Remplacer `list_models` par le listing du client.
4. Vérifier les noms de modèles : **ne plus coder `gemini-1.5-flash-latest`**. Ce modèle n'est plus la référence. Utiliser le listing dynamique et un défaut configurable.
5. Adapter les safety settings : les noms et seuils peuvent différer.

### Recommandation sur les modèles

Le code ne doit pas dépendre d'un identifiant précis. La bonne architecture est :

```text
1. Lire la liste des modèles via l'API du provider.
2. Filtrer ceux qui savent générer du texte.
3. Choisir :
   a. le modèle demandé par l'utilisateur, s'il est dans la liste ;
   b. sinon, un modèle par défaut défini dans la configuration ;
   c. sinon, le premier modèle texte disponible.
4. Si l'appel échoue avec « model not found », rafraîchir la liste et réessayer une fois.
```

C'est déjà à moitié fait : `GET /models/{provider}` existe. Il faut que le frontend et les valeurs par défaut s'appuient dessus, au lieu de coder `gemini-1.5-flash-latest`, `mistral-medium`, `gpt-3.5-turbo` ou `claude-3-opus-20240229`.

---

## 5. Migration Mistral

### Points de rupture probables entre 1.7 et 3.9

| Élément | Ancien | À vérifier |
|---|---|---|
| Import | `from mistralai import Mistral` | Toujours valide. |
| Chat | `client.chat.complete_async(...)` | Vérifier la signature. |
| Modèles | `client.models.list()` | Vérifier la structure de réponse. |
| `safe_prompt` | Passé dans `api_params` | **Probablement supprimé ou renommé.** |
| `max_tokens` | Accepté | Vérifier. |

### Recommandation

- Retirer `safe_prompt` et le remplacer par la configuration de sécurité officielle du SDK, ou par une consigne de prompt.
- Centraliser la construction des messages dans `prompt_builder.py`.
- **Lever une exception** en cas d'erreur, au lieu de retourner une chaîne `"Erreur…"`.

---

## 6. OpenRouter

### Constat

L'adaptateur utilise `requests` (synchrone) à l'intérieur d'une méthode `async`. Cela **bloque la boucle d'événements** pendant l'appel réseau. Sur une application locale mono-utilisateur, l'impact est tolérable, mais c'est une mauvaise pratique et cela empire avec des générations longues.

### Deux options

**Option 1 — minimale :** remplacer `requests` par `httpx.AsyncClient`.

```python
async with httpx.AsyncClient(timeout=60) as client:
    response = await client.post(url, headers=headers, json=data)
```

**Option 2 — plus propre :** utiliser le SDK `openai` avec `base_url="https://openrouter.ai/api/v1"`. OpenRouter est compatible OpenAI. Cela donne :

- client asynchrone,
- gestion des retries,
- typage des réponses,
- moins de code maison.

**Recommandation :** option 2, à condition de tester. Sinon, option 1 immédiatement.

### Autres corrections

- `HTTP-Referer` pointe vers `https://github.com/HoussenLandolsi/cyberplume`. Le dépôt réel est `HoussenMoshine/cyberplume`. Corriger.
- Le modèle par défaut `openai/gpt-3.5-turbo` est obsolète. Ne pas le coder en dur : utiliser le listing.
- Ajouter un **timeout** explicite. Sans timeout, une requête bloquée peut figer l'interface.
- Ajouter une gestion des **429** (rate limit) avec un message clair.

---

## 7. Architecture cible de la couche IA

```text
ai/
├── base.py              # AIAdapter, AIProviderError, GenerationOptions
├── factory.py           # create_adapter(provider, api_key, model)
├── prompt_builder.py    # STYLE_INSTRUCTIONS + build_prompt(action, ...)
├── registry.py          # modèles par défaut, capacités, validation
├── gemini.py            # google-genai
├── mistral.py           # mistralai 3.x
└── openrouter.py        # openai SDK ou httpx
```

### Contrat commun

```python
class AIProviderError(Exception):
    def __init__(self, provider: str, message: str, retryable: bool = False):
        ...

class AIAdapter(ABC):
    async def generate(self, request: GenerationRequest) -> str: ...
    async def list_models(self) -> list[ModelInfo]: ...
```

`GenerationRequest` contient : `prompt`, `action`, `style`, `custom_style`, `character_context`, `max_tokens`, `temperature`, `model`.

**Avantages :**

- un seul endroit pour les prompts ;
- un seul endroit pour les erreurs ;
- un seul endroit pour les timeouts ;
- les adaptateurs deviennent testables avec des mocks.

---

## 8. Robustesse des appels IA

À ajouter dans la couche cible :

| Mécanisme | Pourquoi |
|---|---|
| **Timeout** (30–90 s selon le modèle) | Éviter une interface figée. |
| **Retry** avec backoff sur 429 / 5xx | Les providers ont des limites. |
| **Validation du modèle** | Éviter « model not found ». |
| **Troncature du prompt** | Les manuscrits longs dépassent la fenêtre de contexte. |
| **Comptage approximatif des tokens** | Prévenir l'utilisateur avant un appel coûteux. |
| **Messages d'erreur normalisés** | « Clé invalide », « quota dépassé », « modèle indisponible ». |
| **Logs sans contenu sensible** | Ne pas journaliser le texte du roman en production. |

### Troncature : point critique pour un roman

Aujourd'hui, `analysis.py` envoie **tout le chapitre** au LLM, et `summary_service.py` aussi. Un chapitre de 15 000 mots dépasse la fenêtre de nombreux modèles. Il faut :

1. découper en sections ;
2. résumer section par section ;
3. agréger.

C'est un chantier fonctionnel, pas seulement technique. À planifier après la stabilisation.

---

## 9. Bande passante et machine ancienne

Contraintes : Linux Mint 21.3, machine ancienne, connexion limitée à Madagascar.

### Ce qui coûte de la bande passante

| Action | Poids approximatif | Recommandation |
|---|---|---|
| `pip install` complet | 200–400 Mo (spaCy, modèles, PDF) | Faire une fois, garder un wheelhouse local. |
| `fr_core_news_md` | ~40 Mo | Déjà installé ; ne pas le réinstaller. |
| `fr_core_news_sm` | ~15 Mo | Suffisant pour l'analyse basique. |
| `npm install` | 200–300 Mo | Déjà installé ; ne pas supprimer `node_modules` sans raison. |
| Docker (images Python + Node) | 1–2 Go | **Éviter** pour le développement quotidien. |
| Appels LLM | Variable | Utiliser des modèles légers par défaut. |

### Recommandations

1. **Conserver le venv actuel** après réparation, plutôt que d'en recréer un : cela évite de re-télécharger spaCy et le modèle français.
2. Si une recréation est nécessaire, utiliser un **wheelhouse** ou `pip download` sur une connexion meilleure, puis installer hors ligne.
3. **Ne pas passer à Docker** pour le développement quotidien : le montage de `node_modules` et les images alourdissent tout.
4. Pour les tests IA, utiliser un **mock** ou un petit modèle, pas un appel réel à chaque fois.
5. Activer `pip --no-cache-dir` seulement si l'espace disque est critique ; sinon le cache accélère les réinstallations.

---

## 10. Plan de mise à jour recommandé

### Semaine 1 — Reproductibilité

- [ ] Figer les versions backend.
- [ ] Réparer le venv (voir `05`).
- [ ] Réparer les tests (voir `06`).
- [ ] Documenter les versions réellement installées.

### Semaine 2 — Gemini et Mistral

- [ ] Migrer Gemini vers `google-genai`.
- [ ] Migrer Mistral vers 3.9.
- [ ] Tester chaque provider avec un prompt court.
- [ ] Vérifier le listing des modèles.

### Semaine 3 — OpenRouter et robustesse

- [ ] Passer OpenRouter en asynchrone.
- [ ] Ajouter timeouts, retries, erreurs normalisées.
- [ ] Supprimer les modèles codés en dur.
- [ ] Tester les cas d'erreur (clé invalide, quota, modèle absent).

### Semaine 4+ — Frontend (optionnel, plus tard)

- [ ] Vite 8.
- [ ] TipTap 3.
- [ ] Vuetify 4 (chantier séparé, avec maquettes).

---

## 11. Conclusion

Le point le plus urgent n'est pas « mettre à jour pour mettre à jour ». C'est :

1. **figer** ce qui fonctionne ;
2. **migrer Gemini**, parce que le SDK est officiellement remplacé ;
3. **migrer Mistral**, parce que l'adaptateur utilise un paramètre probablement disparu ;
4. **rendre OpenRouter asynchrone**, parce que le blocage de boucle est un défaut structurel ;
5. **supprimer les identifiants de modèles codés en dur**, parce qu'ils seront périmés dans six mois.

Le reste (Vuetify 4, TipTap 3, Vite 8) peut attendre. Ce sont des migrations visuelles ou d'outillage, pas des bloqueurs fonctionnels.
