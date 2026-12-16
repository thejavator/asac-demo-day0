# je veux créer une application todo list

- **Source**: web
- **Key**: web
- **Author**: Dev Tech Lead (dev-tl)
- **Digest**: `sha256:4e7d51400bb738dbfd89f4ae735cf2b042d93009ebce164aae2d07dbb2f05dfa`

## Acceptance criteria
- **AC1 — Créer une tâche (Q1, Q4):** Une requête de création avec un `title` valide crée une tâche non terminée, avec un identifiant unique, et renvoie la tâche créée en JSON (`id`, `title`, `done=false`). Le titre est nettoyé des espaces de début et de fin avant stockage. Il doit contenir de 1 à 200 caractères après nettoyage. Les doublons sont autorisés. Sont refusés avec une erreur HTTP 400 et un message JSON : titre vide, titre composé uniquement d'espaces, titre de plus de 200 caractères, `title` absent, `title` non textuel, corps de requête qui n'est pas du JSON valide. Un titre de exactement 200 caractères est accepté. L'interface servie sur `/` propose un formulaire de création et affiche le message d'erreur renvoyé en cas de refus.
- **AC2 — Lister les tâches (Q1, Q5):** La lecture de la liste renvoie en JSON toutes les tâches avec `id`, `title` et `done`, par ordre de création croissant (tri par identifiant). Sans tâche, elle renvoie une liste vide avec un succès. L'interface sur `/` affiche les tâches dans le même ordre.
- **AC3 — Marquer terminée ou non terminée (Q1, Q5):** Une tâche existante peut passer à l'état terminé, puis revenir à l'état non terminé. L'état modifié est visible dans la liste. Sa position dans la liste ne change pas (ordre par identifiant). Sur un identifiant inexistant, la réponse est une erreur HTTP 404 avec un message JSON. L'interface permet de cocher et de décocher une tâche sans la réordonner.
- **AC4 — Supprimer une tâche (Q1):** La suppression d'une tâche existante la retire définitivement de la liste, sans modifier les autres tâches ni leur ordre. Sur un identifiant inexistant, la réponse est une erreur HTTP 404 avec un message JSON. L'interface permet de supprimer une tâche.
- **AC5 — Persistance (Q2, Q3):** Les tâches (titre, état, identifiant) sont stockées dans un fichier SQLite dont le chemin est configurable par variable d'environnement. Après un redémarrage du serveur sur le même fichier, les tâches créées précédemment, avec leur état, sont toujours présentes et dans le même ordre. Chaque test d'acceptation utilise une base temporaire isolée.

## Decisions (grill-me)
- **Q1 (Forme du produit et périmètre utilisateur du MVP):** Option (a) : une application web mono-utilisateur sans authentification. Le MVP couvre le CRUD minimal : créer une tâche, la lister, la marquer terminée ou non terminée, et la supprimer. L'authentification et le multi-utilisateur sont reportés à une tranche ultérieure. *(signed by Dev Admin (dev-admin))*
- **Q2 (Persistance des tâches):** (a) Persistance serveur dans un fichier SQLite local. Les données sont durables sans infrastructure externe, le chemin vers le multi-utilisateur reporté reste ouvert, et des tests d'acceptation de bout en bout sur l'API sont compatibles avec `tests-green.sh`. *(signed by Dev Admin (dev-admin))*
- **Q3 (Stack backend, frontend et tests):** (a) Python, bibliothèque standard uniquement (`http.server`, `sqlite3`, `unittest`) et un frontend HTML/JS vanilla servi par le même serveur. Zéro dépendance, aligné nativement sur la première branche de `tests-green.sh`, suffisant pour un MVP mono-utilisateur. Le chemin de la base SQLite est configurable par variable d'environnement, pour isoler les tests. *(signed by Dev Tech Lead (dev-tl))*
- **Q4 (Règles de validation du titre d'une tâche):** (a) Titre obligatoire, nettoyé des espaces, de 1 à 200 caractères, doublons autorisés, erreur 400 avec message JSON. Simple, testable, et protège la base contre des entrées vides ou démesurées sans ajouter de règle métier discutable. *(signed by Dev Tech Lead (dev-tl))*
- **Q5 (Ordre d'affichage de la liste des tâches):** (a) Ordre de création croissant (tri par identifiant). Le plus simple et le plus déterministe à tester ; l'interface ne réordonne pas les tâches quand on les coche. *(signed by Dev Tech Lead (dev-tl))*

## Flagged concerns
- None (all branches resolved).
- Note de suivi, non bloquante : les routes exactes et les codes HTTP de succès (par exemple 201 à la création) seront fixés par l'agent `architect` dans `ARCHITECTURE.md`. Les tests d'acceptation devront s'y conformer.
- Contrainte d'outillage : aucun `package.json` ne doit être ajouté. `.asac/hooks/tests-green.sh` ignorerait alors tout test JS dès qu'un `tests/test_*.py` existe.


---

# Vertical Plan: je veux créer une application todo list

0. Toutes les questions grill-me (Q1 à Q5) sont résolues et `SPEC.md` peut être gelé.

   Faire produire `ARCHITECTURE.md` par l'agent `architect`, avec les sections Context, Stack & Layout, Security & Governance et Decisions. Il fixe la stack Python stdlib (Q3), le layout `app/` et `tests/`, les routes et codes HTTP de l'API, et la variable d'environnement du chemin SQLite. Cela satisfait `.asac/hooks/adr-present.sh`.
1. Verrouiller des tests d'acceptation en échec correspondant à AC1–AC5 de `SPEC.md` (`specLevel: 3`), uniquement en `tests/test_*.py` avec `unittest` et sans `package.json`. Chaque test démarre le serveur sur un port éphémère, avec une base SQLite temporaire isolée via la variable d'environnement.
2. Slice 1 : créer et lister des tâches (AC1 avec les validations de Q4, AC2 avec l'ordre de création croissant de Q5), avec la persistance SQLite et le test de redémarrage (AC5), plus la page HTML servie sur `/`.
3. Slice 2 : basculer terminée ou non terminée (AC3), y compris l'erreur `404` sur un identifiant inexistant et l'ordre inchangé après basculement, et l'action correspondante dans l'interface.
4. Slice 3 : suppression (AC4), y compris l'erreur `404` sur un identifiant inexistant, et l'action correspondante dans l'interface.
5. Vérifier la suite complète via `.asac/hooks/tests-green.sh`, puis faire une revue readonly indépendante contre `ARCHITECTURE.md` et `SPEC.md`.
