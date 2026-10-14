# Déploiement FastAPI / Vue

Le fichier `compose.yaml` à la racine est la source commune du lancement Docker
local et du rôle Ansible `compose`. Le rôle ne déploie plus PHP, MariaDB ni phpMyAdmin.
Le dossier `web/` reste dans le dépôt comme archive.

## Architecture

- `database` : PostgreSQL 17, avec l’image pgvector déjà utilisée par le projet.
- `migrate` : exécute `alembic upgrade head` et s’arrête ; un échec bloque l’API.
- `api` : Python 3.13 et dépendances verrouillées avec uv, utilisateur non privilégié.
- `frontend` : build Vue avec Node.js 24/pnpm, puis fichiers statiques servis par Nginx.

Nginx sert l’application et transmet `/api/` à FastAPI en retirant ce préfixe.
Uvicorn utilise `--root-path /api` pour générer les bonnes URL Swagger/OpenAPI.
Le proxy désactive la mise en tampon pour le flux SSE et conserve les routes Vue
lors du rechargement d’une page.

L’ordre PostgreSQL sain → migrations réussies → API saine → frontend utilise les
[conditions de dépendance Docker Compose](https://docs.docker.com/compose/how-tos/startup-order/).
La construction Python suit le [guide uv pour Docker](https://docs.astral.sh/uv/guides/integration/docker/).

## Configuration Docker locale

Installer Docker Engine et son plugin Compose v2. Depuis la racine :

```bash
cp .env.example .env
```

Si `.env` existe déjà, l’éditer en conservant ses secrets. Remplacer les valeurs
`SECRET_KEY` et `POSTGRES_PASSWORD` par deux secrets différents, générés par :

```bash
openssl rand -hex 32
```

Utiliser un mot de passe PostgreSQL hexadécimal, sans caractères réservés des URL,
car Compose construit `DATABASE_URL` avec cette valeur.

| Réglage racine | Usage |
| --- | --- |
| `SECRET_KEY` | Signature des JWT ; obligatoire. |
| `POSTGRES_PASSWORD` | Mot de passe PostgreSQL ; obligatoire. |
| `POSTGRES_USER`, `POSTGRES_DB` | Identifiants relationnels, défauts `vauban_user` / `vauban_db`. |
| `POSTGRES_PORT` | Port PostgreSQL lié uniquement à `127.0.0.1`, défaut 5432. |
| `APP_BIND`, `APP_PORT` | Adresse et port HTTP, défaut `127.0.0.1:8080`. |
| `ACCOUNT_VALIDATION` | Validation manuelle des inscriptions, activée par défaut. |
| `DEMO_MODE` | Démonstration activée ; le pipeline réel n’est pas intégré. |
| `MAX_UPLOAD_BYTES` | Limite API, 20 Mio par défaut. Nginx autorise 21 Mio avec les en-têtes multipart. |

Pour augmenter la taille d’envoi au-delà de 20 Mio, adapter aussi
`client_max_body_size` dans `app/nginx.conf` et reconstruire le frontend.

```bash
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps -a
```

Ouvrir `http://127.0.0.1:8080`, puis `http://127.0.0.1:8080/api/docs`.
Les routes de l’API sont exposées sous `/api` avec Docker. En développement avec
`uv`, elles restent directement sur le port 8000.

### Premier administrateur

```bash
docker compose exec api python -m database.bootstrap --username admin --email admin@example.org --name Alice --surname Martin
```

Le mot de passe est demandé deux fois, sans être affiché. Utiliser ce compte dans
Swagger pour valider les nouvelles inscriptions. Cette commande modifie la base
PostgreSQL Docker ; une commande locale `uv run ...` peut utiliser une autre base.

### Exploitation et sauvegardes

```bash
docker compose logs --tail=100 api migrate frontend
docker compose down
```

`down` arrête la stack en conservant les données. PostgreSQL utilise `./pgdata`,
les fichiers envoyés utilisent le volume nommé `uploads` (préfixé par le projet
Compose). Sauvegarder ces deux stockages et le `.env`. `down --volumes` supprimerait
le volume des fichiers envoyés.

Une base PostgreSQL déjà présente doit utiliser son mot de passe existant : changer
`POSTGRES_PASSWORD` ne change pas automatiquement le mot de passe stocké en base.
Pour une base non versionnée, suivre la reprise décrite dans [api/README.md](../api/README.md)
avant le démarrage de l’API. Les données SQLite locales ne sont pas transférées
vers PostgreSQL par Compose.

Pour une mise à jour, sauvegarder les données, arrêter les anciens workers puis
reconstruire. Les migrations s’exécutent avant les nouveaux workers :

```bash
docker compose stop frontend api
docker compose up -d --build --wait
```

## Déploiement avec Ansible

La machine de contrôle nécessite Python 3.13, uv, tar et une clé SSH. Le rôle Docker
cible actuellement **Debian amd64**. Le serveur doit être accessible avec un compte
ayant les droits d’élévation nécessaires.

Depuis la racine :

```bash
cd ansible
uv sync --locked --python 3.13
# Si hosts n’existe pas encore : cp hosts.example hosts
# Renseigner l’inventaire hosts avec le serveur et le compte SSH
```

Si nécessaire, provisionner le compte Ansible avec le playbook existant puis mettre
à jour l’inventaire :

```bash
uv run ansible-playbook playbooks/create-ansible-user.yml
```

Vérifier le playbook sans se connecter au VPS :

```bash
uv run ansible-playbook playbooks/deploy-server.yml --syntax-check
```

Pour déployer sur le serveur configuré dans l’inventaire :

```bash
uv run ansible-playbook playbooks/deploy-server.yml
```

Le rôle `compose` :

1. Prépare `/home/docker/vauban`.
2. Crée un `.env` avec secrets aléatoires lors du premier déploiement ; le conserve ensuite.
3. Archive `api/`, `app/` et `compose.yaml` sur le contrôleur, en excluant les secrets,
   environnements virtuels, dépendances locales, bases et fichiers envoyés.
4. Extrait les sources sur le serveur, construit les images puis attend leur état sain.

Les variables du rôle peuvent être renseignées dans l’inventaire ou `group_vars` :

```yaml
compose_deploy_dir: /home/docker/vauban
compose_app_bind: 127.0.0.1
compose_app_port: 8080
compose_postgres_port: 5432
compose_account_validation: true
compose_demo_mode: true
```

Les secrets facultatifs `compose_secret_key` et `compose_db_password` peuvent être
fournis via Ansible Vault avant le premier déploiement. Un `.env` existant n’est pas
écrasé. Pour une rotation, modifier les secrets et les comptes correspondants
explicitement, puis recréer les services.

Le mode `--check` vérifie les tâches compatibles ; il ne construit pas les images
et n’extrait pas les sources temporaires.

### Accès et HTTPS

Par défaut, seul `127.0.0.1:8080` du VPS expose l’application. Configurer le reverse
proxy HTTPS existant vers ce port. Pour un essai depuis un autre poste :

```bash
ssh -L 8080:127.0.0.1:8080 utilisateur@serveur
```

Ouvrir alors `http://127.0.0.1:8080` sur le poste client. Le proxy frontal doit
également autoriser les fichiers de la taille prévue et laisser passer le SSE.

Sur le serveur, depuis le répertoire déployé, créer l’administrateur avec la commande
Docker ci-dessus. Aucun administrateur ni compte local n’est automatiquement copié.

### Reprise de l’ancien déploiement

Le nouveau rôle utilise `/home/docker/vauban`, distinct de l’ancien `/home/docker`.
Il n’arrête pas les conteneurs PHP/MariaDB existants et n’importe pas leurs données.
Après sauvegarde, arrêter manuellement l’ancienne stack depuis son répertoire et
basculer le reverse proxy vers la nouvelle application une fois celle-ci vérifiée.

## Validation automatisée

`.github/workflows/api.yml` teste l’API sous SQLite et PostgreSQL.
`.github/workflows/deployment.yml` construit et démarre la stack Docker puis vérifie
le frontend, une URL de navigation Vue, `/api/config`, Swagger et le préfixe OpenAPI.
Vérifications locales effectuées : 10 tests API SQLite, compilation Vue avec Node.js 24,
validation du schéma Compose officiel, syntaxe du playbook et lint Ansible.
Docker Engine n’est pas disponible dans l’environnement de préparation : le build
et le démarrage des conteneurs restent à confirmer par cette CI ou sur une machine
équipée de Docker. La recherche réelle et le déploiement sur un VPS restent à
vérifier séparément.
