# Compose

Le rôle déploie la stack FastAPI / Vue / PostgreSQL définie par le `compose.yaml`
à la racine. Les sources `api/` et `app/` sont archivées sans les fichiers locaux
(secrets, bases, uploads, environnements virtuels et node_modules).

Répertoire par défaut : `/home/docker/vauban`. Le `.env` distant est créé une seule
fois avec des secrets aléatoires, puis conservé. Les migrations Alembic doivent
réussir avant que l’API démarre. Les fichiers envoyés sont dans un volume Docker.

Les variables disponibles sont dans `defaults/main.yml`. Voir
[docs/Deploiement.md](../../../../docs/Deploiement.md) pour les commandes, les sauvegardes
et la reprise de l’ancienne installation PHP/MariaDB.
