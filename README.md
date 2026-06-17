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

### Étapes de déploiement

Le déploiement s'effectue depuis le dossier `ansible` en utilisant les recettes `just` :

1. **Création de l'utilisateur Ansible :**
   Assurez-vous d'abord que votre fichier [hosts](./ansible/hosts) pointe vers votre serveur avec l'utilisateur `root` (`ansible_user=root`).
   Depuis le dossier `ansible`, exécutez la commande suivante :
   ```sh
   cd ansible && just playbook-create-ansible-user
   ```

2. **Configuration :**
   Éditez le fichier [hosts](./ansible/hosts) et remplacez l'utilisateur `root` par `ansible` (`ansible_user=ansible`).

3. **Déploiement final :**
   Relancez la commande pour déployer l'infrastructure :
   ```sh
   just playbook-deploy-infra
   ```

[^1]: Raspberry Pi, VPS, machine dédiée, etc.