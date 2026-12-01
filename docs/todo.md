# À savoir et reste à faire

Ce document regroupe les points d'attention sur l'état actuel du projet et le travail qu'il reste à mener.

---

## 1. À savoir

- **La recherche renvoie des données de démonstration.** Le pipeline réel (BGE-M3, Qdrant, LLM) n'est pas branché. Tant que `DEMO_MODE` vaut `true`, toute requête renvoie le même jeu de trois cabinets d'avocats lillois, avec une synthèse préfixée « [Données de démonstration] ».
- **Le frontend est branché sur l'API.** Il a besoin de l'API lancée sur `http://localhost:8000` (proxy Vite `/api`). Un parcours complet automatisé avec Playwright (`cd app && pnpm test:e2e`) vérifie l'intégration bout en bout.
- **Le dossier `web/` existe toujours, mais plus rien dans `app/` n'en dépend.** Il contient les anciennes maquettes HTML, l'ancienne API PHP et le serveur de démonstration. Le nouveau rôle Ansible ne le copie plus ; il peut être supprimé après accord de l’équipe.
- **Les jetons de connexion sont conservés dans le `localStorage` du navigateur.** Les entreprises enregistrées en favoris le sont également côté navigateur.
- **La page de chargement affiche encore un bloc « Connexion à la base de données » fictif** (adresse et clé marquées « MODÈLE »).
- **Le déploiement Ansible utilise Podman et déploie la stack complète (`db`, `migrate`, `api`, `frontend`).** Le déploiement sur VPS reste à confirmer ; les anciennes installations PHP/MariaDB sont à arrêter manuellement après sauvegarde.
- **Contradiction dans `CLAUDE.md`.** Il annonce « Zero Data Retention — aucune donnée utilisateur conservée côté serveur », alors que l'API enregistre les conversations et les rapports.
- **L’API est vérifiée sous Python 3.13 avec `uv`**, sur SQLite et PostgreSQL.
- **Les tests API sont dans `api/tests/`** (exécutés en CI sur SQLite et PostgreSQL via `.github/workflows/ci.yaml`) et les tests E2E frontend sont dans `app/tests/` (Playwright).
- **Le schéma API est versionné avec Alembic.** La reprise des bases non versionnées est décrite dans [api/README.md](../api/README.md) ; les bases plus anciennes que le schéma initial nécessitent une reprise spécifique.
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
- [X] Supprimer `web/` après accord de l’équipe : le frontend et le nouveau déploiement n’en dépendent plus.
- [x] Brancher ou retirer les boutons décoratifs (Joindre, Filtres, Favoris, Aide, Exporter, Partager, Affiner, Trier, Vue, enregistrement d'une entreprise).
- [ ] Retirer ou rendre réel le bloc « Connexion à la base de données » de la page de chargement.
- [x] Permettre de changer son mot de passe depuis le profil (`/account/change-password` existe côté API).
- [x] Gérer les pièces jointes (`/documents/`) depuis le bouton Joindre.
- [x] Ajouter des tests automatisés du frontend (Playwright E2E dans `app/tests/e2e.spec.js`).

### API (`api/`)

- [x] Créer le premier administrateur avec la commande locale `uv run python -m database.bootstrap`, y compris avec `ACCOUNT_VALIDATION=true`.
- [x] Envoyer et stocker les fichiers via `POST /documents/upload`, puis les télécharger avec contrôle du propriétaire.
- [x] Ajouter psycopg 3 ; exécuter les tests sur PostgreSQL 16 localement et prévoir PostgreSQL 17 dans la CI.
- [x] Activer les clés étrangères SQLite et compléter les cascades des jetons et appartenances aux groupes.
- [x] Versionner le schéma avec Alembic et documenter la reprise des bases existantes.
- [x] Ajouter des tests automatisés SQLite/PostgreSQL.
- [x] Écrire la CI des tests API (SQLite et PostgreSQL).
- [x] Vérifier le lancement réel avec `uv` et Python 3.13.
- [x] Ne plus créer `doctor` et configurer les jetons avec `vauban-api` / `vauban-frontend`.

Voir [api/README.md](../api/README.md) pour les commandes, les migrations et le stockage.

### Infrastructure et documentation

- [x] Passer le déploiement Ansible sur Podman rootless (base PostgreSQL uniquement).
- [X] Écrire la CI de déploiement de l'API et du frontend.
- [ ] Vérifier le build et le démarrage complets des conteneurs, puis le déploiement sur le VPS.
- [x] Mettre à jour le README et les instructions de déploiement.
- [ ] Trancher la règle « Zero Data Retention » de `CLAUDE.md` : soit l'API cesse de conserver les conversations, soit la règle est reformulée.
- [x] Créer les commits API et déploiement sur `feat/fastapi`.
- [ ] Pousser `feat/fastapi` sur GitHub (authentification nécessaire), puis intégrer via une PR ; supprimer les branches fusionnées après accord.

### Documentation actualisée

Le README décrit les lancements local et Docker, les commandes du premier
administrateur, les tests et les liens vers la todo. Les détails de déploiement
sont dans [Deploiement.md](./Deploiement.md).

---

## 3. Déjà fait

Pour reprendre le projet, voici ce qui est terminé et où le trouver.

### API (`api/`)

- Authentification complète : inscription, connexion, jetons d'accès et de rafraîchissement, déconnexion, changement de mot de passe.
- Conversations et messages, avec réponse JSON ou flux SSE étape par étape.
- Documents (fichiers privés et métadonnées), quotas avec plan commun, validation des comptes, configuration de l'instance.
- Recherche en mode démonstration : le point de branchement du vrai pipeline est `run_pipeline` dans `api/service/ai.py`.

Référence : [Routes.md](./Routes.md) pour les routes, [DB.md](./DB.md) pour les tables.

### Frontend (`app/`)

Le frontend est branché sur l'API de bout en bout et l'ensemble des actions d'interface sont fonctionnelles :

- connexion, inscription, protection des pages et renouvellement automatique du jeton ;
- recherche avec filtres et pièces jointes (`/documents/upload`), suivie en temps réel (SSE) ;
- rapport consultable par son adresse avec export Markdown, partage du lien, affinage, tri, vue liste/grille et sauvegarde en favoris ;
- pages Historique, Favoris, Aide, Profil (quota, consommation, changement de mot de passe) et Administration ;
- nom, description et icône de l'instance lus depuis l'API ;
- améliorations d'accessibilité (`<search>`, landmarks `<nav>`, `:focus-visible`, live regions) et de finition visuelle (`unslop`).

Référence : [app/README.md](../app/README.md) pour l'organisation du code et la liste des pages. Tous les appels réseau sont dans `app/src/api.js`, les routes dans `app/src/routeur.js`.

### Vérifications faites

- API : 11 tests d’intégration réussis sous Python 3.13 (`cd api && uv run pytest -q`), incluant la désactivation de compte, la révocation des jetons, les pièces jointes, les migrations et la commande administrateur.
- Frontend : build Vite (`cd app && pnpm build`) et suite E2E Playwright (`cd app && pnpm test:e2e`) réussis de bout en bout contre l'API FastAPI.
- Non vérifié dans le navigateur : l'inscription avec `ACCOUNT_VALIDATION=true` activé sur l'API.

### Pour lancer le projet en local

1. API : dans `api/`, copier `.env.example` en `.env`, renseigner `SECRET_KEY`, puis `uv sync --locked --python 3.13`, `uv run alembic upgrade head` et `uv run fastapi dev` (port 8000).
2. Frontend : dans `app/`, `mise install`, `pnpm install`, puis `pnpm dev` (port 5173).
3. Créer un compte depuis la page d'inscription. Pour créer ou promouvoir un administrateur, utiliser la commande locale documentée dans [api/README.md](../api/README.md).
