# Déploiement

## Introduction

Ce document vise à détailler le process de déploiement du service. Il détaille les prérequis et les étapes nécessaires.

## Prérequis

### Client

Pour la machine cliente, les prérequis sont les suivants :
- `just` : pour gérer et exécuter les commandes utiles (comme l'installation des dépendances).
- `figlet` et `lolcat-c` : pour générer l'art ASCII utilisé dans la bannière MOTD.
- une clé SSH (Github a un bon guide pour cela : [Creating SSH keys - GitHub Docs](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent))

<details>
<summary>Installer les dépendances</summary>

| Distro        | Command                                                                            |
|---------------|------------------------------------------------------------------------------------|
| Fedora        | `sudo dnf install just figlet lolcat-c`                                            |
| Ubuntu/Debian | `sudo apt install just figlet lolcat-c`                                            |
</details>

### Serveur

Sur les serveurs gérés :
- Un accès SSH avec une clé SSH configurée (par exemple, Proxmox permet d'ajouter une clé SSH lors de la création d'une instance).

## Utilisation

### Just

Just est un lanceur de tâches (*command runner*). Il permet d'exécuter des commandes de manière simplifiée via un [justfile](./justfile).

Un `justfile` est fourni pour vous aider à exécuter les commandes les plus courantes. Une fois que vous avez [installé just][just-installation], vous pouvez exécuter ce qui suit :
  - `just` (sans arguments) : lister toutes les recettes/commandes disponibles
  - `just playbook-deploy-infra` : exécuter le playbook (vous pouvez ajouter n'importe quel argument et ils seront passés à la commande `ansible-playbook` sous-jacente)
  - `just lint` : exécuter [ansible-lint][ansible-lint] pour vérifier les playbooks et les rôles à la recherche d'erreurs et de mauvaises pratiques
  - `just todo` : rechercher dans tous les fichiers les commentaires `# TODO` et `# noqa` (ils désactivent les erreurs du linter)
  - `just venv` : créer un environnement virtuel local en utilisant le Python actuellement disponible (dans [`.venv`](./venv)) et installer les dépendances avec `pip`

### Déploiement

#### Création de l'inventaire

Pour configurer votre inventaire Ansible, vous pouvez utiliser le fichier d'exemple fourni :

1. Copiez `hosts.example` vers `hosts` :
   ```bash
   cp hosts.example hosts
   ```
2. Éditez `hosts` pour ajouter vos serveurs et les détails de connexion. Le fichier `ansible.cfg` est déjà configuré pour utiliser ce fichier comme inventaire par défaut.

#### Installation des dépendances

```sh
just venv
```

#### Étapes de déploiement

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
   
## Liens utiles

- [Documentation Ansible][ansible-docs]
- [Liste de tous les modules Ansible][ansible-list-of-modules]
- [Ansible-lint][ansible-lint]

[ansible-docs]: https://docs.ansible.com/ansible/latest/index.html
[ansible-list-of-modules]: https://docs.ansible.com/ansible/latest/collections/all_plugins.html
[ansible-cmdb]: https://github.com/fboender/ansible-cmdb
[ansible-lint]: https://ansible.readthedocs.io/projects/lint/
[just-installation]: https://just.systems/man/en/packages.html
[just-manual]: https://just.systems/man/en/
