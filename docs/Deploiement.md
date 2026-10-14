# Déploiement FastAPI / Vue

Le fichier `compose.yaml` à la racine sert au lancement local de toute l'application.
Sur le VPS, le rôle Ansible `compose` ne déploie que la base PostgreSQL, avec Podman
rootless ; l'API et le frontend seront déployés par une future CI. Le rôle ne déploie
plus PHP, MariaDB ni phpMyAdmin. Le dossier `web/` reste dans le dépôt comme archive.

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

La machine de contrôle nécessite Python 3.13, uv et une clé SSH. Le serveur doit être
une **VM Debian** (Podman rootless a besoin du *lingering* systemd, indisponible dans un
conteneur LXC) accessible avec un compte ayant les droits d'élévation nécessaires.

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

Le playbook applique les rôles suivants :

1. `common` : outils de base et bannière MOTD.
2. `podman` : installe Podman et podman-compose, crée l'utilisateur système `podman`
   (rootless, *lingering* activé), configure la rotation des logs et une purge
   quotidienne des images de plus de 7 jours.
3. `firewall` : règles iptables (politique `DROP` en entrée, SSH autorisé uniquement
   depuis `10.0.0.0/8`). **Adapter la règle `600-ssh` avant de déployer sur un serveur
   joignable depuis une autre adresse**, sinon l'accès SSH est perdu.
4. `compose` : prépare `/home/podman/vauban`, copie `compose.yml` (PostgreSQL 18),
   crée `vauban.env` avec un mot de passe aléatoire lors du premier déploiement
   (conservé ensuite), puis lance `podman-compose up -d` en tant qu'utilisateur `podman`.

Les données PostgreSQL sont dans `/home/podman/vauban/db`. Sauvegarder ce dossier et
`vauban.env`. Le port PostgreSQL n'est pas publié sur l'hôte.

### Reprise de l’ancien déploiement

Le rôle n'arrête pas les conteneurs Docker PHP/MariaDB existants et n'importe pas
leurs données. Après sauvegarde, arrêter manuellement l'ancienne stack depuis
`/home/docker`.

## Validation automatisée

`.github/workflows/api.yml` teste l’API sous SQLite et PostgreSQL.
`.github/workflows/deployment.yml` construit et démarre la stack locale puis vérifie
le frontend, une URL de navigation Vue, `/api/config`, Swagger et le préfixe OpenAPI.
Ce workflow sera remplacé par la future CI de déploiement.
Vérifications locales effectuées : 10 tests API SQLite, compilation Vue avec Node.js 24,
validation du schéma Compose officiel, syntaxe du playbook et lint Ansible.
Docker Engine n’est pas disponible dans l’environnement de préparation : le build
et le démarrage des conteneurs restent à confirmer par cette CI ou sur une machine
équipée de Docker. La recherche réelle et le déploiement sur un VPS restent à
vérifier séparément.
