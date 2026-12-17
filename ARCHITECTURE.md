# ARCHITECTURE — Todo list (MVP mono-utilisateur)

- **Statut** : Proposé, en attente d'approbation `tech_lead` (evidence `architecture_approved`)
- **Run** : `run_bootstrap_spec_4b2a6ca7`
- **Sources** : `REQUEST.md`, `docs/specs/run_bootstrap_spec_4b2a6ca7/{INTENT,SPEC,PLAN}.md`
- **Portée** : cet ADR fixe la stack, le layout du dépôt, le contrat HTTP (routes et codes), le schéma SQLite et la configuration. Les étapes suivantes (scaffolding, tests d'acceptation, slices, revue) doivent s'y conformer.

## Context

On veut une application web de todo list **mono-utilisateur, sans authentification** (Q1). Le MVP couvre un CRUD minimal : créer, lister, marquer terminée ou non terminée, supprimer (AC1 à AC4). Les tâches sont persistées côté serveur dans un **fichier SQLite local** dont le chemin est configurable par variable d'environnement (Q2, AC5).

Contraintes structurantes :

- **Zéro dépendance** : Python, bibliothèque standard uniquement (`http.server`, `sqlite3`, `json`, `unittest`). Le frontend est en HTML/JS vanilla, servi par le même processus, sans build (Q3).
- **Outillage ASAC** : `.asac/hooks/tests-green.sh` exécute `python3 -m unittest discover -s tests -p "test_*.py"` depuis la racine du dépôt. **Aucun `package.json`** ne doit être ajouté.
- **Validation du titre** (Q4) : le titre est nettoyé des espaces, doit faire de 1 à 200 caractères, les doublons sont autorisés, une erreur donne un `400` avec un message JSON.
- **Ordre** (Q5) : l'ordre de création croissant, c'est-à-dire le tri par `id`. Il est stable quand on coche ou décoche une tâche.
- Runtime de référence : **Python ≥ 3.11** (3.11.2 dans l'image d'exécution).

Hors périmètre (INTENT.md) : authentification et multi-utilisateur, base externe, dépendances tierces, partage, notifications et synchronisation.

## Stack & Layout

### Stack

| Couche | Choix | Remarque |
|---|---|---|
| Serveur HTTP | `http.server.ThreadingHTTPServer` + un `BaseHTTPRequestHandler` maison | Routage manuel par méthode et chemin |
| Persistance | `sqlite3` (fichier local) | Une connexion par requête, requêtes paramétrées uniquement |
| Sérialisation | `json` | Réponses en UTF-8, `ensure_ascii=False` |
| Frontend | `index.html` + `app.js` vanilla (`fetch`) | Pas de framework, pas de build, pas de script inline (voir CSP) |
| Tests | `unittest` | Découverts par `tests-green.sh` |

### Layout du dépôt

```
.
├── ARCHITECTURE.md          # ce document
├── REQUEST.md
├── docs/specs/<run>/        # INTENT.md, SPEC.md, PLAN.md (contrat SDD)
├── app/
│   ├── __init__.py
│   ├── __main__.py          # point d'entrée : `python3 -m app`
│   ├── config.py            # lecture des variables d'environnement
│   ├── server.py            # handler HTTP, routage, réponses JSON, make_server()
│   ├── store.py             # TaskStore : schéma + accès SQLite
│   ├── validation.py        # validation du titre et de `done`
│   └── static/
│       ├── index.html       # servi sur GET /
│       └── app.js           # servi sur GET /static/app.js
└── tests/
    ├── support.py           # helpers : lancement serveur, base temporaire, client HTTP
    └── test_*.py            # tests unittest (acceptation + unitaires)
```

Règles de layout :

- `tests/` **ne contient pas** de `__init__.py`. `discover -s tests` place `tests/` en tête de `sys.path`, donc les helpers s'importent par `import support`. `python3 -m unittest`, lancé depuis la racine, met la racine sur `sys.path`, donc `import app` fonctionne.
- Les responsabilités sont séparées : `server.py` ne contient pas de SQL, `store.py` ne connaît pas HTTP, et `validation.py` est fait de fonctions pures testables unitairement.

### Configuration (variables d'environnement)

| Variable | Défaut | Rôle |
|---|---|---|
| `TODO_DB_PATH` | `todo.db` (relatif au répertoire courant) | Chemin du fichier SQLite (AC5). Le fichier est créé s'il n'existe pas. Le répertoire parent doit exister. |
| `TODO_HOST` | `127.0.0.1` | Adresse d'écoute |
| `TODO_PORT` | `8000` | Port d'écoute TCP, entier de `0` à `65535`. `0` choisit un port éphémère (utilisé par les tests). Voir « Configurer le port du serveur ». |

Au démarrage, une fois le socket lié, le serveur écrit **sur stdout, en première ligne, puis vide le tampon (flush)** :

```
Listening on http://<host>:<port>
```

`<port>` est le port réellement lié (utile avec `TODO_PORT=0`). Le serveur s'arrête proprement sur `SIGTERM` et `SIGINT` (`KeyboardInterrupt`).

### Configurer le port du serveur

Le port se configure **uniquement par la variable d'environnement `TODO_PORT`**, lue une fois au démarrage par `app/config.py`. Il n'y a ni argument de ligne de commande ni fichier de configuration (D11). Pour changer de port, il faut redémarrer le processus.

Exemples de lancement, depuis la racine du dépôt :

```sh
# Port par défaut : http://127.0.0.1:8000
python3 -m app

# Port 8080
TODO_PORT=8080 python3 -m app

# Port 9000 avec une base dédiée
TODO_PORT=9000 TODO_DB_PATH=/tmp/todo-dev.db python3 -m app

# Port éphémère choisi par l'OS (tests) : le port réel est lu sur stdout
TODO_PORT=0 python3 -m app
# -> Listening on http://127.0.0.1:54321
```

Règles de validation de `TODO_PORT`, appliquées par `config.py` **avant** l'ouverture de la base et du socket :

| Valeur | Comportement |
|---|---|
| absente ou chaîne vide | défaut `8000` |
| entier décimal de `0` à `65535` (espaces de début et de fin tolérés) | utilisé tel quel. `0` donne un port éphémère. |
| non entière (`abc`, `80.5`, `0x50`), négative, ou supérieure à `65535` | message `invalid TODO_PORT: <valeur>` sur stderr, **code de sortie `2`**, rien sur stdout |
| port déjà occupé ou non autorisé (`OSError` au `bind`, par exemple `< 1024` sans privilèges) | message `cannot listen on <host>:<port>: <raison>` sur stderr, **code de sortie `1`**, rien sur stdout |

- `app/config.py` expose `load_config(environ: Mapping[str, str]) -> Config`, avec un `Config(host: str, port: int, db_path: str)` immuable. Cette fonction est pure : elle lève `ValueError` si une valeur est invalide, et c'est `__main__.py` qui la convertit en sortie `2`. Elle est testable unitairement sans démarrer de serveur.
- `TODO_HOST` n'est pas validé au-delà de ce que fait `bind`. Une adresse invalide donne le cas `OSError` (code `1`).
- Les tests d'acceptation utilisent **toujours** `TODO_PORT=0` et ne codent jamais un port fixe en dur. Cela évite les conflits entre tests parallèles ou avec un serveur de développement déjà lancé.
- Un test unitaire couvre `load_config` : défaut `8000`, `"8080"` → `8080`, `"0"` → `0`, puis `"abc"`, `"-1"` et `"65536"` → `ValueError`. Un test d'acceptation vérifie qu'avec `TODO_PORT=abc` le processus sort avec le code `2` et n'écrit rien sur stdout.

`app/server.py` expose aussi `make_server(host: str, port: int, db_path: str) -> ThreadingHTTPServer` pour les tests en processus.

### Modèle de données (SQLite)

```sql
CREATE TABLE IF NOT EXISTS tasks (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT    NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    done  INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
);
```

- Le schéma est créé au démarrage (`CREATE TABLE IF NOT EXISTS`). Aucun outil de migration n'est prévu pour le MVP.
- `AUTOINCREMENT` est **obligatoire** : il garantit qu'un `id` n'est jamais réutilisé, même après la suppression de la tâche la plus récente. Le tri par `id` reste ainsi égal à l'ordre de création (AC2, AC4, AC5).
- Toutes les lectures de liste utilisent `ORDER BY id ASC`.
- `done` est stocké en `0`/`1` et exposé en booléen JSON (`false`/`true`).
- Chaque requête ouvre sa propre connexion (`sqlite3.connect(db_path, timeout=5)`), valide en `commit` et ferme la connexion. Ce mode est sûr avec `ThreadingHTTPServer` et durable après redémarrage.

### Contrat HTTP

Représentation d'une tâche : `{"id": <int>, "title": <str>, "done": <bool>}`.

Format d'erreur, commun à toutes les erreurs : corps `{"error": "<message lisible>"}`, `Content-Type: application/json; charset=utf-8`. Les tests vérifient le **code HTTP** et la **présence d'une clé `error` de type chaîne non vide**, jamais le texte exact.

| Méthode | Chemin | Corps requête | Succès | Erreurs |
|---|---|---|---|---|
| `GET` | `/` | — | `200` `text/html; charset=utf-8` (`app/static/index.html`) | — |
| `GET` | `/static/app.js` | — | `200` `text/javascript; charset=utf-8` | — |
| `GET` | `/api/tasks` | — | `200`, tableau JSON de tâches trié par `id` croissant (`[]` si aucune tâche) | — |
| `POST` | `/api/tasks` | `{"title": "<str>"}` | `201`, tâche créée (`done=false`) + en-tête `Location: /api/tasks/<id>` | `400`, `413`, `415` |
| `PATCH` | `/api/tasks/<id>` | `{"done": <bool>}` | `200`, tâche mise à jour | `400`, `404`, `413`, `415` |
| `DELETE` | `/api/tasks/<id>` | — | `204`, sans corps | `404` |

Règles détaillées :

1. **Création (AC1)**. Le corps doit être du JSON UTF-8 valide et un **objet**. `title` doit être présent et de type `str` (`null`, nombre, booléen, liste ou objet donnent `400`). Le titre est nettoyé avec `str.strip()`, puis sa longueur est comptée avec `len()` (points de code Unicode). Elle doit être comprise entre 1 et 200 inclus. Exactement 200 est accepté, 201 est refusé. Les clés supplémentaires sont ignorées. Les doublons sont autorisés. C'est le titre **nettoyé** qui est stocké et renvoyé.
2. **Basculement (AC3)**. `PATCH` porte un état **explicite** `{"done": true|false}` et non un toggle. Il est idempotent et sans ambiguïté pour « cocher puis décocher ». `done` doit être présent et de type `bool` strict : `0`, `1`, `"true"` et `null` donnent `400`. Ordre des contrôles : d'abord la forme du corps (`400`, `413`, `415`), puis l'existence de la tâche (`404`). Le titre n'est pas modifiable dans le MVP. Les clés autres que `done` sont ignorées.
3. **Suppression (AC4)**. La suppression est définitive (`DELETE FROM tasks WHERE id = ?`). Les autres lignes ne sont pas touchées.
4. **Identifiants** : `<id>` doit correspondre à `^[1-9][0-9]*$`. Un id bien formé mais absent de la base, ou hors de la plage des entiers SQLite 64 bits, donne `404` avec un message JSON. Un chemin dont le segment id est mal formé (`/api/tasks/abc`, `/api/tasks/`, `/api/tasks/0`) donne aussi `404` JSON.
5. **Corps de requête** (`POST`, `PATCH`) :
   - `Content-Type` doit commencer par `application/json`, sinon `415` (voir Security). Les paramètres comme `; charset=utf-8` sont tolérés.
   - `Content-Length` est lu. S'il est absent ou vaut `0`, le corps est vide, donc du JSON invalide (`400`). Au-delà de **16 KiB**, la réponse est `413` et le corps n'est pas lu.
   - Un corps en UTF-8 invalide ou en JSON invalide donne `400`.
6. **Routes inconnues** : `404` JSON. **Méthode non supportée** sur une route connue : `405` JSON avec en-tête `Allow`.
7. Toute réponse avec corps porte un `Content-Length` exact. Une exception non prévue donne `500` avec `{"error": "internal error"}`, sans trace dans la réponse (la trace va dans les logs stderr).

### Frontend (servi sur `/`)

- Au chargement, `app.js` appelle `GET /api/tasks` et rend la liste **dans l'ordre renvoyé par l'API**. Il ne fait aucun tri côté client. Après chaque mutation, il relit la liste (ou met à jour l'élément en place), sans jamais la réordonner (AC2, AC3).
- Hooks DOM stables, utilisés par les tests qui vérifient la page servie :
  - le formulaire `form#new-task-form`, qui contient `input#new-task-title` (`name="title"`) et un bouton de soumission ;
  - la zone d'erreur `#error` (`role="alert"`), qui affiche le champ `error` de la réponse en cas de refus (AC1) et se vide après un succès ;
  - la liste `ul#task-list`, avec un `li` par tâche (`data-id="<id>"`) qui contient `input[type=checkbox].task-done`, un `span.task-title` et `button.task-delete`.
- **Aucune validation bloquante côté client**, donc ni `required` ni `maxlength` sur le champ titre. Le serveur est la seule autorité, ce qui garantit que l'erreur `400` du serveur est bien celle affichée (AC1).
- Le titre est inséré via `textContent` / `createElement`. `innerHTML` n'est **jamais** utilisé avec des données (voir Security).
- `index.html` charge `<script src="/static/app.js" defer>`. Il ne contient aucun script ni style inline.

### Stratégie de tests

- Tous les tests vivent dans `tests/test_*.py` (`unittest`). Aucun test JS, aucun `package.json`.
- **Tests d'acceptation (AC1 à AC5)** : chaque test, ou chaque `setUp`, crée un `tempfile.TemporaryDirectory()` et lance le serveur en **sous-processus** : `[sys.executable, "-m", "app"]`, `cwd` à la racine du dépôt, `env` avec `TODO_DB_PATH=<tmp>/todo.db`, `TODO_HOST=127.0.0.1` et `TODO_PORT=0`. Le port est lu sur la première ligne de stdout (`Listening on http://127.0.0.1:<port>`). Le client HTTP est `urllib.request` ou `http.client`. Le `tearDown` termine le processus (`terminate()` puis `wait()`) et nettoie le répertoire temporaire.
- **Redémarrage (AC5)** : le test crée des tâches et en coche certaines, arrête le processus, relance un nouveau processus sur le **même** `TODO_DB_PATH`, puis vérifie que la liste est identique (ids, titres, états, ordre).
- **UI** : faute de navigateur en stdlib, les tests vérifient que `GET /` renvoie `200` en `text/html` et contient les hooks DOM listés ci-dessus, et que `GET /static/app.js` renvoie `200`. Le comportement du navigateur est vérifié manuellement lors de la revue.
- Les tests unitaires (`validation.py`, `store.py`) peuvent importer `app.*` directement et utiliser `make_server()` en processus.
- Les helpers de lancement sont dans `tests/support.py`. Aucun test ne touche à `todo.db` à la racine.

## Security & Governance

### Modèle de menace (MVP)

Il n'y a ni authentification ni multi-utilisateur (Q1). L'application est prévue pour un **usage local sur un poste**. Les risques principaux sont : l'exposition réseau involontaire, l'injection SQL, le XSS via les titres, les requêtes intersites vers `localhost` (CSRF) et les corps de requête démesurés.

### Mesures

| Risque | Mesure |
|---|---|
| Exposition réseau | Écoute par défaut sur `127.0.0.1`. Exposer le serveur sur une autre interface (`TODO_HOST=0.0.0.0`) est un choix explicite de l'opérateur et **n'est pas supporté** tant que l'authentification n'existe pas. |
| Injection SQL | Requêtes **exclusivement paramétrées** (placeholders `?`). Aucune concaténation ni f-string dans du SQL. |
| XSS stocké | Rendu via `textContent` uniquement. En-tête `Content-Security-Policy: default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'` sur la page HTML, d'où l'interdiction des scripts inline. |
| Content sniffing | `X-Content-Type-Options: nosniff` sur toutes les réponses. Un `Content-Type` explicite est toujours présent. |
| CSRF vers localhost | `POST` et `PATCH` exigent `Content-Type: application/json` (sinon `415`), ce qui force un preflight CORS. `DELETE` et `PATCH` déclenchent toujours un preflight. Le serveur **n'émet aucun en-tête CORS** et ne gère pas `OPTIONS`, donc les requêtes intersites sont bloquées par le navigateur. |
| Déni de service par le corps | Corps limité à 16 KiB (`413`), titre limité à 200 caractères (validation applicative + `CHECK` SQL). |
| Traversée de chemin | Pas de service de fichiers générique. Seules `/` et `/static/app.js` sont servies, à partir d'une table de correspondance fixe vers des fichiers de `app/static/`. Aucun chemin n'est dérivé de l'URL. |
| Fuite d'information | Les erreurs `500` sont génériques. Les traces vont dans stderr. Les corps de requête ne sont pas journalisés. |
| Secrets | Le MVP n'utilise aucun secret. Le hook `no-secrets` (pre_tool) reste actif. Les fichiers `*.db` / `*.sqlite3` doivent être ajoutés au `.gitignore` au scaffolding. |

**Risques résiduels acceptés** : le DNS rebinding contre `127.0.0.1` n'est pas mitigé (il faudrait valider l'en-tête `Host`, à reconsidérer avec l'authentification). Il n'y a pas de TLS (usage local uniquement).

### Gouvernance

- **Aucune dépendance tierce** sans un nouvel ADR approuvé par le `tech_lead`. Pas de `requirements.txt` ni de `package.json`.
- Les hooks `.asac/hooks/*` et `asac.yaml` ne sont pas modifiés par les agents de développement.
- Le contrat SDD (`SPEC.md`) est gelé. Toute évolution du contrat HTTP ou du schéma passe par une mise à jour de la section Decisions de ce document, avec une nouvelle entrée numérotée, puis par une ré-approbation.
- La suite `tests-green.sh` doit rester verte à chaque étape `implementation`. La revue (`code_review`) est en lecture seule et vérifie la conformité du layout et du contrat à ce document, ainsi que l'absence de secrets.

## Decisions

- **D1 — Stack Python stdlib, frontend vanilla, même processus** (Q3). `ThreadingHTTPServer` + `sqlite3` + `unittest`, Python ≥ 3.11. *Raison* : zéro dépendance et exécution native par `tests-green.sh`. *Conséquence* : routage et parsing écrits à la main, donc gardés minimaux et couverts par les tests.
- **D2 — Layout `app/` (paquet exécutable via `python3 -m app`) et `tests/` sans `__init__.py`**, helpers dans `tests/support.py`. *Raison* : compatible avec `unittest discover -s tests` lancé depuis la racine.
- **D3 — Persistance SQLite, chemin via `TODO_DB_PATH`** (Q2, AC5). Défaut `todo.db`. Une connexion par requête. *Raison* : durable, isolable par test et sûr avec les threads.
- **D4 — `id INTEGER PRIMARY KEY AUTOINCREMENT`, liste en `ORDER BY id ASC`** (Q5). *Raison* : les ids ne sont jamais réutilisés, donc l'ordre par id reste l'ordre de création, même après des suppressions et des redémarrages.
- **D5 — API REST JSON sous `/api/tasks`** : `GET` → `200` tableau, `POST` → `201` + `Location`, `PATCH /<id>` `{"done": bool}` → `200`, `DELETE /<id>` → `204`. Les erreurs ont la forme `{"error": str}` (`400`, `404`, `405`, `413`, `415`, `500`). *Raison* : ce contrat fixe les routes et codes laissés ouverts par SPEC.md (« Flagged concerns »).
- **D6 — `PATCH` avec état explicite plutôt qu'un toggle** (AC3). *Raison* : il est idempotent et déterministe à tester, et un double clic ou un retry réseau ne peut pas inverser l'état par erreur.
- **D7 — Validation du titre** (Q4) : `str` obligatoire, `strip()`, `1 ≤ len ≤ 200` en points de code, doublons autorisés, contrainte doublée par un `CHECK` SQL. Les cas refusés en `400` sont : titre vide, titre fait uniquement d'espaces, plus de 200 caractères, clé absente, type non chaîne, corps non-objet, JSON invalide, UTF-8 invalide.
- **D8 — Le serveur est la seule autorité de validation**. Pas de `required` ni `maxlength` côté client, et l'UI affiche le message `error` du serveur (AC1).
- **D9 — Démarrage observable** : la première ligne stdout est `Listening on http://<host>:<port>`, et `TODO_PORT=0` donne un port éphémère. *Raison* : les tests d'acceptation de bout en bout en sous-processus couvrent aussi la variable d'environnement et le redémarrage (AC5).
- **D10 — Posture de sécurité locale** : écoute sur `127.0.0.1` par défaut, SQL paramétré, `textContent` et CSP stricte sans script inline, `nosniff`, `Content-Type: application/json` exigé (`415`), aucun CORS, corps limité à 16 KiB (`413`).
- **D11 — Port configuré par `TODO_PORT` uniquement** (défaut `8000`, plage `0`–`65535`, `0` = port éphémère). Une valeur invalide donne un message sur stderr et le code de sortie `2`. Un échec du `bind` donne le code `1`. Il n'y a ni option CLI ni fichier de configuration. *Raison* : une seule source de configuration, cohérente avec `TODO_DB_PATH` et `TODO_HOST`, triviale à injecter depuis les tests en sous-processus, et un échec immédiat et explicite plutôt qu'un repli silencieux sur le port par défaut.
- **D12 — Reporté** : authentification, multi-utilisateur, validation de l'en-tête `Host` (DNS rebinding), édition du titre, migrations de schéma. Chacun exigera un nouvel ADR.
