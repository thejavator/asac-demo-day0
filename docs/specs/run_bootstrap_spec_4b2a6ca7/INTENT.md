# Intent: je veux créer une application todo list

## Goal
Créer une application web de todo list, mono-utilisateur et sans authentification, permettant de gérer des tâches. Le MVP couvre le CRUD minimal :
- créer une tâche ;
- lister les tâches ;
- marquer une tâche terminée ou non terminée ;
- supprimer une tâche.

Les tâches sont persistées côté serveur dans un fichier SQLite local (décision Q2). Elles survivent au rechargement de la page et au redémarrage du serveur.

Stack (décision Q3) : Python, bibliothèque standard uniquement (`http.server`, `sqlite3`, `unittest`). Le frontend en HTML/JS vanilla est servi par le même processus, sans build front. Le chemin de la base SQLite est configurable par variable d'environnement.

## Non-Goals
- Changes outside the requested vertical slice.
- Authentification, comptes utilisateurs et multi-utilisateur (reportés à une tranche ultérieure, décision Q1).
- Base de données externe ou infrastructure hébergée (SQLite local uniquement, décision Q2).
- Dépendances tierces : frameworks web, ORM, outillage de build front ou `package.json` (décision Q3).
- Fonctionnalités avancées non demandées (partage, notifications, synchronisation multi-appareils) tant qu'elles ne sont pas explicitement validées.
