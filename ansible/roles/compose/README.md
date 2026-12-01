# Compose

Ce rôle déploie la stack Vauban (PostgreSQL, migrations, API, frontend) avec
`podman-compose`, en tant qu'utilisateur `podman`, dans `/home/podman/vauban`.
Les images de l'API et du frontend sont celles publiées sur ghcr.io par la CI à
chaque release GitHub ; `VAUBAN_VERSION` dans `vauban.env` fixe une version
(défaut : `latest`). Le frontend écoute sur le port 3000, ouvert au seul reverse proxy.

Comme Watchtower, le timer systemd utilisateur `vauban-update.timer` lance
`vauban-update.sh` toutes les 15 minutes : il télécharge les images et recrée les
services dont le conteneur tourne encore sur une ancienne image (les migrations
sont rejouées avant l'API). Journal : `journalctl --user -u vauban-update`.

Le fichier `vauban.env` est créé une seule fois avec un mot de passe de base et un
`SECRET_KEY` aléatoires, puis conservé.

Voir [docs/Deploiement.md](../../../docs/Deploiement.md).
