# Vertical Plan: je veux créer une application todo list

0. Toutes les questions grill-me (Q1 à Q5) sont résolues et `SPEC.md` peut être gelé.

   Faire produire `ARCHITECTURE.md` par l'agent `architect`, avec les sections Context, Stack & Layout, Security & Governance et Decisions. Il fixe la stack Python stdlib (Q3), le layout `app/` et `tests/`, les routes et codes HTTP de l'API, et la variable d'environnement du chemin SQLite. Cela satisfait `.asac/hooks/adr-present.sh`.
1. Verrouiller des tests d'acceptation en échec correspondant à AC1–AC5 de `SPEC.md` (`specLevel: 3`), uniquement en `tests/test_*.py` avec `unittest` et sans `package.json`. Chaque test démarre le serveur sur un port éphémère, avec une base SQLite temporaire isolée via la variable d'environnement.
2. Slice 1 : créer et lister des tâches (AC1 avec les validations de Q4, AC2 avec l'ordre de création croissant de Q5), avec la persistance SQLite et le test de redémarrage (AC5), plus la page HTML servie sur `/`.
3. Slice 2 : basculer terminée ou non terminée (AC3), y compris l'erreur `404` sur un identifiant inexistant et l'ordre inchangé après basculement, et l'action correspondante dans l'interface.
4. Slice 3 : suppression (AC4), y compris l'erreur `404` sur un identifiant inexistant, et l'action correspondante dans l'interface.
5. Vérifier la suite complète via `.asac/hooks/tests-green.sh`, puis faire une revue readonly indépendante contre `ARCHITECTURE.md` et `SPEC.md`.
