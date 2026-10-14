# Compose

Ce rôle déploie la base PostgreSQL du projet avec `podman-compose`, en tant qu'utilisateur
`podman`, dans `/home/podman/vauban`. Le fichier `vauban.env` est créé une seule fois avec
un mot de passe aléatoire, puis conservé.

Voir [docs/Deploiement.md](../../../docs/Deploiement.md).
