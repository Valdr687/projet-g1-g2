# API Vauban

## Installation et lancement

Depuis `api/`, avec `uv` :

```bash
cp .env.example .env
# Renseigner SECRET_KEY dans .env
uv sync --locked --python 3.13
uv run alembic upgrade head
uv run fastapi dev main.py
```

SQLite est utilisé par défaut. Pour PostgreSQL, lancer `docker compose up -d database`
à la racine après avoir configuré le `.env` racine (voir [déploiement](../docs/Deploiement.md)),
puis définir `DATABASE_URL` selon `api/.env.example`. Le pilote psycopg 3
est inclus. Le démarrage initialise les groupes `user` (0) et `admin` (2), sans
recréer le groupe historique `doctor`.

## Premier administrateur

Même avec `ACCOUNT_VALIDATION=true`, un opérateur ayant accès au serveur peut créer
le premier administrateur sans intervenir directement en base :

```bash
uv run python -m database.bootstrap --username admin --email admin@example.org --name Alice --surname Martin
```

Le mot de passe est demandé deux fois sans être affiché ni passé dans la ligne de
commande. Un compte existant avec le même identifiant et la même adresse est
promu, validé et réactivé ; son mot de passe est remplacé. La commande peut servir
à récupérer un accès administrateur. Les inscriptions publiques ne donnent jamais
le groupe administrateur.

## Documents privés

`POST /documents/` conserve le contrat JSON existant (`name`, `size`, `icon`)
pour les métadonnées seules.

`POST /documents/upload` reçoit un fichier en `multipart/form-data`, champ `file`.
Le nom est nettoyé et la taille réelle est mesurée côté serveur. Le contenu est
conservé dans `UPLOAD_DIR/<owner UUID>/<document UUID>`, hors des fichiers publics.
`MAX_UPLOAD_BYTES` limite la taille par fichier (20 Mio par défaut, réponse 413).

`GET /documents/{id}/download` télécharge le fichier après authentification et
vérification du propriétaire. `DELETE /documents/{id}` supprime les métadonnées
et le contenu. La suppression d'un utilisateur supprime également ses fichiers.
Les anciens documents ne contenant que des métadonnées restent consultables,
mais leur téléchargement renvoie 404.

Conserver `UPLOAD_DIR` sur un volume persistant et sauvegarder ce volume avec la
base. Une interruption entre la transaction SQL et la suppression du fichier peut
laisser un fichier orphelin : les deux stockages ne partagent pas de transaction.

## Migrations

Alembic versionne le schéma. Sur une base neuve, `uv run alembic upgrade head`
crée les tables. L'API vérifie que les migrations sont appliquées au démarrage.
En production, exécuter la migration une seule fois avant de lancer les workers.

Pour une base existante **correspondant au schéma précédant ce changement**
(colonnes `user.name`, `user.surname`, `user.validated`, pas de `quota.limit`) :

1. Sauvegarder la base et arrêter l'API.
2. Exécuter `uv run alembic stamp 0001` pour enregistrer ce schéma initial.
3. Exécuter `uv run alembic upgrade head` pour appliquer les cascades manquantes.

Ne pas utiliser `stamp` sur une base plus ancienne : il ne transforme pas les
colonnes. Ces bases nécessitent une reprise des données vers le schéma initial
avant cette procédure. Le groupe `doctor` est supprimé par migration uniquement
s'il ne possède aucun membre ; les appartenances existantes sont préservées.

Pour une évolution future : modifier les modèles, puis exécuter
`uv run alembic revision --autogenerate -m "description"`, relire la migration et
la tester avec `uv run alembic upgrade head` et `uv run alembic check`.

Les jetons utilisent `JWT_ISSUER=vauban-api` et `JWT_AUDIENCE=vauban-frontend`.
Les anciens jetons d'accès `svelte-*` sont refusés ; se reconnecter ou renouveler
le jeton pour obtenir les nouvelles revendications.

## Tests

```bash
uv run pytest -q
```

Les tests SQLite utilisent une base temporaire. Pour PostgreSQL, fournir une
**base dédiée et jetable**, dont les tables seront supprimées par les tests :

```bash
TEST_DATABASE_URL=postgresql+psycopg://user:password@localhost/vauban_test uv run pytest -q
```

La CI exécute les migrations, vérifie l'absence de divergence entre modèles et
schéma puis lance les tests sur SQLite et PostgreSQL 17 avec Python 3.13.
