# Projet-g1-g2

## Contenu du projet

Ce projet réalisé dans le cadre d'un projet G1G2 de Centrale Lille contient les éléments suivants :

* `api/` : backend FastAPI (comptes, conversations, documents, quotas, recherche en mode démonstration)
* `app/` : frontend Vue.js (WIP, pas encore branché sur l'API)
* `vectorisation/` : vectorisation de données
* `ansible/` : déploiement en quelques étapes avec Ansible (WIP)
* `web/` : anciennes maquettes HTML et ancienne API PHP de démonstration

Le moteur de recherche hybride n'est pas encore branché : l'API renvoie des données de démonstration.

## Documentation

- [Guide de contribution](./CONTRIBUTING.md) : installer les outils, lancer l'API et le frontend en local
- [Routes](./docs/Routes.md) : routes de l'API et pages du frontend
- [Base de données](./docs/DB.md) : schéma des tables
- [Déploiement](./docs/Deploiement.md) : déploiement avec Ansible

## Déploiement facile avec Ansible

Pour le moment, le déploiement rapide (voir [le document de déploiement](./docs/Deploiement.md)) ne déploie que l'ancienne stack PHP avec sa base de données. Il ne déploie pas encore l'API FastAPI ni le frontend Vue.

### Prérequis

Pour déployer le serveur, vous avez besoin : 
- D'un poste client configuré avec les dépendances installées et l'inventaire créé (comme détaillé dans le [document de déploiement](./docs/Deploiement.md)).
- D'un hôte[^1] sous Linux accessible via SSH (avec une clé SSH configurée).
- D'un reverse proxy et d'un enregistrement DNS.

[^1]: Raspberry Pi, VPS, machine dédiée, etc.
