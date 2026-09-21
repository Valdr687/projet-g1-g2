# Projet-g1-g2

## Contenu du projet

Ce projet réalisé dans le cadre d'un projet G1G2 de Centrale Lille contient les éléments suivants :

* Vectorisation de données
* Moteur de recherche hybride (WIP)
* Frontend (WIP)
* Déploiement en quelques étapes avec Ansible (WIP)


## Déploiement facile avec Ansible

Pour le moment, le déploiement rapide (voir [le document Ansible](./docs/ansible.md)) ne déploie que le frontend avec sa base de données et son contrôleur PHP associé.

### Prérequis

Pour déployer le serveur, vous avez besoin : 
- D'un poste client configuré avec les dépendances installées et l'inventaire créé (comme détaillé dans le [README Ansible](./docs/ansible.md)).
- D'un hôte[^1] sous Linux accessible via SSH (avec une clé SSH configurée).
- D'un reverse proxy et d'un enregistrement DNS.

[^1]: Raspberry Pi, VPS, machine dédiée, etc.