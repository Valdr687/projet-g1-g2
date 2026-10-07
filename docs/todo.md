# À savoir et reste à faire

Ce document regroupe les points d'attention sur l'état actuel du projet et le travail qu'il reste à mener.

---

## 1. À savoir

- **La recherche renvoie des données de démonstration.** Le pipeline réel (BGE-M3, Qdrant, LLM) n'est pas branché. Tant que `DEMO_MODE` vaut `true`, toute requête renvoie le même jeu de trois cabinets d'avocats lillois, avec une synthèse préfixée « [Données de démonstration] ».
- **Le frontend n'est pas encore branché sur l'API.** Il appelle toujours `/api/recherche.php` et ne fonctionne en l'état qu'avec `node web/dev-server.js`.
- **Le dossier `web/` existe toujours.** Il contient les anciennes maquettes HTML, l'ancienne API PHP et le serveur de démonstration. Le frontend dépend encore de ce dernier.
- **Le déploiement Ansible installe encore l'ancienne stack PHP/MariaDB.** Il ne déploie ni l'API FastAPI ni le frontend Vue.
- **Contradiction dans `CLAUDE.md`.** Il annonce « Zero Data Retention — aucune donnée utilisateur conservée côté serveur », alors que l'API enregistre les conversations et les rapports.
- **L'API n'a été testée que sous Python 3.12.** Elle déclare Python 3.13 au minimum et se lance avec `uv`, mais les vérifications de bout en bout ont été faites dans un environnement 3.12 monté à la main.
- **Il n'y a pas de tests automatisés dans le dépôt.** Les vérifications de l'API ont été faites avec un script hors dépôt.
- **Il n'y a pas de migration de base.** Les tables `user` et `quota` ont changé de colonnes (`name` et `surname` remplacent `full_name`, ajout de `validated`, retrait de `quota.limit`) : un fichier `database.db` créé avant ces changements doit être supprimé pour être recréé.
- **Le jeton d'accès garde une revendication `full_name`.** Elle contient désormais le prénom et le nom réunis.
- **`app/.vscode/` n'est pas suivi par Git.**

---

## 2. Reste à faire

### Recherche

- [ ] Brancher le pipeline réel dans `run_pipeline` (`api/service/ai.py`) : analyse de la requête, pré-filtrage, recherche vectorielle, re-ranking, synthèse.
- [ ] Fusionner la branche `VectorisationCarl` (notebook de vectorisation BGE-M3 + Qdrant) et en tirer un script lançable hors Kaggle.
- [ ] Trancher la base vectorielle : le notebook utilise Qdrant, le `compose.yaml` fournit PostgreSQL avec `pgvector`.

### Frontend (`app/`)

- [ ] Ajouter des pages de connexion et d'inscription, conserver les jetons et envoyer l'en-tête `Authorization`.
- [ ] Rediriger vers la connexion quand l'utilisateur n'est pas connecté, et renouveler le jeton d'accès avec `/account/token/refresh`.
- [ ] Dans `ChargementView.vue`, créer une conversation puis lire `/conversations/{id}/messages/stream` avec `fetch` à la place d'`EventSource` (les événements et le format du rapport sont les mêmes qu'aujourd'hui).
- [ ] Alimenter `HistoriqueView.vue` avec `GET /conversations/`.
- [ ] Faire pointer le proxy de `app/vite.config.js` vers `http://localhost:8000`, ou appeler l'API directement (elle autorise déjà l'origine `http://localhost:5173`).
- [ ] Afficher le nom, la description et l'icône de l'instance à partir de `GET /config`.
- [ ] Ajouter les écrans de profil (quota, historique de consommation) et d'administration (utilisateurs, validation des comptes, plan de quota, configuration).
- [ ] Remplacer le `README.md` d'`app/`, qui est encore celui du gabarit Vite.
- [ ] Supprimer `web/` une fois le frontend branché sur l'API.

### API (`api/`)

- [ ] Prévoir la création du premier administrateur : aucune route ne le permet, il faut aujourd'hui ajouter l'utilisateur au groupe `admin` (identifiant 2) directement en base. Sans administrateur, `ACCOUNT_VALIDATION=true` bloque tous les nouveaux comptes.
- [ ] Gérer l'envoi et le stockage des fichiers : `/documents/` n'enregistre que des métadonnées.
- [ ] Ajouter le pilote PostgreSQL aux dépendances et tester l'API sur PostgreSQL.
- [ ] Activer les clés étrangères sous SQLite, ou supprimer explicitement les données d'un utilisateur à sa suppression (voir la limite connue dans [DB.md](./DB.md)).
- [ ] Mettre en place un outil de migration de base (Alembic par exemple).
- [ ] Intégrer des tests automatisés au dépôt.
- [ ] Vérifier le lancement avec `uv` et Python 3.13.
- [ ] Revoir les éléments hérités d'un autre projet : le groupe `doctor` créé au démarrage, et les valeurs `svelte-api` / `svelte-frontend` des jetons.

### Infrastructure et documentation

- [ ] Mettre à jour les playbooks Ansible pour déployer l'API FastAPI et le frontend Vue à la place de la stack PHP/MariaDB.
- [ ] Mettre à jour le `README.md` : il décrit encore le projet d'avant ces changements sur certains points (voir ci-dessous).
- [ ] Trancher la règle « Zero Data Retention » de `CLAUDE.md` : soit l'API cesse de conserver les conversations, soit la règle est reformulée.
- [ ] Pousser `main` sur GitHub (les changements récents ne sont que locaux) et supprimer les branches fusionnées.

### Points du `README.md` à reprendre

- Il ne mentionne pas `docs/todo.md`.
- Il ne dit pas que le frontend s'installe avec `pnpm` et que Node.js s'installe avec `mise` (ces informations sont dans `CONTRIBUTING.md`).
