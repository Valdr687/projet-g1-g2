# À savoir et reste à faire

Ce document regroupe les points d'attention sur l'état actuel du projet et le travail qu'il reste à mener.

---

## 1. À savoir

- **La recherche renvoie des données de démonstration.** Le pipeline réel (BGE-M3, Qdrant, LLM) n'est pas branché. Tant que `DEMO_MODE` vaut `true`, toute requête renvoie le même jeu de trois cabinets d'avocats lillois, avec une synthèse préfixée « [Données de démonstration] ».
- **Le frontend est branché sur l'API.** Il a besoin de l'API lancée sur `http://localhost:8000` (proxy Vite `/api`). Le parcours complet a été vérifié à la main dans un navigateur, sans tests automatisés.
- **Le dossier `web/` existe toujours, mais plus rien dans `app/` n'en dépend.** Il contient les anciennes maquettes HTML, l'ancienne API PHP et le serveur de démonstration. Le rôle Ansible `compose` copie encore ce dossier sur le serveur : le supprimer casse le déploiement actuel tant que les playbooks ne sont pas mis à jour.
- **Les jetons de connexion sont conservés dans le `localStorage` du navigateur.**
- **Plusieurs boutons du frontend sont encore décoratifs** : Joindre, Filtres, Favoris, Aide, Exporter, Partager, Affiner, Trier, Vue et l'enregistrement d'une entreprise.
- **La page de chargement affiche encore un bloc « Connexion à la base de données » fictif** (adresse et clé marquées « MODÈLE »).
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

- [x] Ajouter des pages de connexion et d'inscription, conserver les jetons et envoyer l'en-tête `Authorization`.
- [x] Rediriger vers la connexion quand l'utilisateur n'est pas connecté, et renouveler le jeton d'accès avec `/account/token/refresh`.
- [x] Dans `ChargementView.vue`, créer une conversation puis lire `/conversations/{id}/messages/stream` avec `fetch` à la place d'`EventSource`.
- [x] Alimenter `HistoriqueView.vue` avec `GET /conversations/`.
- [x] Faire pointer le proxy de `app/vite.config.js` vers `http://localhost:8000`.
- [x] Afficher le nom, la description et l'icône de l'instance à partir de `GET /config`.
- [x] Ajouter les écrans de profil (quota, historique de consommation) et d'administration (utilisateurs, validation des comptes, plan de quota, configuration).
- [x] Remplacer le `README.md` d'`app/`, qui était encore celui du gabarit Vite.
- [ ] Supprimer `web/` : le frontend n'en dépend plus, mais le dossier est toujours là (`git rm -r web`). À faire en même temps que la mise à jour des playbooks Ansible, qui le copient encore.
- [ ] Brancher ou retirer les boutons décoratifs (Joindre, Filtres, Favoris, Aide, Exporter, Partager, Affiner, Trier, Vue, enregistrement d'une entreprise).
- [ ] Retirer ou rendre réel le bloc « Connexion à la base de données » de la page de chargement.
- [ ] Permettre de changer son mot de passe depuis le profil (`/account/change-password` existe côté API).
- [ ] Gérer les pièces jointes (`/documents/`) depuis le bouton Joindre.
- [ ] Ajouter des tests automatisés du frontend.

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
- Il présente encore le frontend comme « pas encore branché sur l'API ».

---

## 3. Déjà fait

Pour reprendre le projet, voici ce qui est terminé et où le trouver.

### API (`api/`)

- Authentification complète : inscription, connexion, jetons d'accès et de rafraîchissement, déconnexion, changement de mot de passe.
- Conversations et messages, avec réponse JSON ou flux SSE étape par étape.
- Documents (métadonnées seulement), quotas avec plan commun, validation des comptes, configuration de l'instance.
- Recherche en mode démonstration : le point de branchement du vrai pipeline est `run_pipeline` dans `api/service/ai.py`.

Référence : [Routes.md](./Routes.md) pour les routes, [DB.md](./DB.md) pour les tables.

### Frontend (`app/`)

Toute la liste « Frontend » de la section 2 est cochée sauf la suppression de `web/`. Le frontend est branché sur l'API de bout en bout :

- connexion, inscription, protection des pages et renouvellement automatique du jeton ;
- recherche suivie en temps réel, rapport consultable par son adresse, historique réel ;
- profil avec quota et consommation, page d'administration ;
- nom, description et icône de l'instance lus depuis l'API.

Référence : [app/README.md](../app/README.md) pour l'organisation du code et la liste des pages. Tous les appels réseau sont dans `app/src/api.js`, les routes dans `app/src/routeur.js`.

### Vérifications faites

- API : script de 49 vérifications de bout en bout, lancé hors dépôt sous Python 3.12.
- Frontend : parcours complet déroulé à la main dans Chrome avec des comptes de test (inscription, connexion, recherche, rapport, historique, profil, quota épuisé, administration).
- Non vérifié dans le navigateur : l'inscription avec `ACCOUNT_VALIDATION=true` activé sur l'API.

### Pour lancer le projet en local

1. API : dans `api/`, copier `.env.example` en `.env`, renseigner `SECRET_KEY`, puis `uv sync` et `uv run fastapi dev` (port 8000).
2. Frontend : dans `app/`, `mise install`, `pnpm install`, puis `pnpm dev` (port 5173).
3. Créer un compte depuis la page d'inscription. Pour en faire un administrateur, l'ajouter au groupe `admin` (identifiant 2) dans la table `usergrouplink` de la base.
