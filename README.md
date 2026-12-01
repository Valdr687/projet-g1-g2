# Vauban AI — Projet G1/G2

Application de recherche et d’analyse d’entreprises réalisée pour le projet G1/G2 de Centrale Lille.
Le frontend Vue est connecté à l’API FastAPI. La recherche utilise encore un jeu de
**démonstration fixe** : le pipeline réel sera intégré depuis le travail de vectorisation.

## Lancer en développement

Dans un premier terminal :

```bash
cd api
uv sync --locked --python 3.13
cp .env.example .env  # Seulement si .env n’existe pas encore ; renseigner SECRET_KEY
uv run alembic upgrade head
uv run fastapi dev main.py
```

Pour une base existante non versionnée, suivre d’abord la procédure de reprise dans
[api/README.md](./api/README.md). L’API écoute sur `http://127.0.0.1:8000`, Swagger sur
`http://127.0.0.1:8000/docs`.

Dans un deuxième terminal, depuis la racine :

```bash
cd app
mise install
pnpm install --frozen-lockfile
pnpm dev
```

Ouvrir `http://localhost:5173`. Le proxy Vite appelle l’API sur le port **8000**.
Avec `ACCOUNT_VALIDATION=true`, créer le premier administrateur depuis `api/` :

```bash
uv run python -m database.bootstrap --username admin --email admin@example.org --name Alice --surname Martin
```

Le mot de passe est choisi à la saisie, deux fois, avec au moins 8 caractères.
Cette commande peut aussi promouvoir un compte existant et remplacer son mot de passe.

## Lancer toute l’application avec Docker

Docker Engine et le plugin Docker Compose v2 sont nécessaires. Depuis la racine :

```bash
cp .env.example .env  # Seulement si ce fichier n’existe pas encore
# Remplacer SECRET_KEY et POSTGRES_PASSWORD par deux valeurs différentes : openssl rand -hex 32
# Éditer .env avant la commande suivante
docker compose up -d --build --wait
```

L’application est accessible sur `http://127.0.0.1:8080`, Swagger sur
`http://127.0.0.1:8080/api/docs`. PostgreSQL démarre avant les migrations Alembic,
puis l’API et le serveur Vue/Nginx. La recherche reste en démonstration.

Créer l’administrateur dans la base Docker :

```bash
docker compose exec api python -m database.bootstrap --username admin --email admin@example.org --name Alice --surname Martin
```

Le `.env` racine configure Compose ; `api/.env` configure le lancement local avec `uv`.
Les bases de ces deux modes sont distinctes. Le passage de SQLite à PostgreSQL
ne copie pas les comptes existants.

## Vérifications

```bash
cd api
uv run pytest -q
```

La CI GitHub Actions ([.github/workflows/ci.yaml](./.github/workflows/ci.yaml)) exécute
les tests API sur SQLite et PostgreSQL, vérifie le build du frontend, et publie les images
sur GHCR à chaque release. Les commandes détaillées sont dans [api/README.md](./api/README.md).

## Organisation

- `api/` : FastAPI, SQLModel, authentification, conversations JSON/SSE, fichiers privés, quotas et Alembic.
- `app/` : interface Vue, construite avec pnpm et Node.js 24 ; Nginx en conteneur.
- `vectorisation/` : emplacement prévu pour l’intégration du travail de la branche `VectorisationCarl`.
- `ansible/` : installation de Podman (rootless), pare-feu et déploiement de la base PostgreSQL.
- `web/` : ancienne démonstration PHP, conservée en archive et exclue du nouveau déploiement.

Les comptes, conversations, rapports et documents sont conservés côté serveur.
La règle « Zero Data Retention » de `CLAUDE.md` reste à clarifier avec l’équipe.

## Documentation

- [Contribution et outils](./CONTRIBUTING.md)
- [API : administrateur, fichiers, migrations et tests](./api/README.md)
- [Routes et intégration frontend](./docs/Routes.md)
- [Schéma relationnel](./docs/DB.md)
- [Déploiement Docker et Ansible](./docs/Deploiement.md)
- [Todo et limites actuelles](./docs/todo.md)
