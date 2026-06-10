# Playbooks Ansible

## Prérequis

Sur l'ordinateur qui exécute les playbooks :
  - Un environnement virtuel Python avec les [dépendances](./pyproject.toml) installées
  - `figlet` et `lolcat-c` installés, pour générer l'art ASCII utilisé dans la bannière MOTD

Sur les serveurs gérés :
  - Un compte utilisateur `ansible` avec sudo sans mot de passe (exécutez le playbook
    [`create-ansible-user`](./playbooks/create-ansible-user.yml) pour cela)

Pour développer sur votre ordinateur :
  - Un environnement virtuel Python avec les [dépendances](./pyproject.toml) installées
  - Recommandé : l'exécuteur de commandes [`just`][just-manual], pour simplifier l'exécution des commandes (voir [Utilisation](#utilisation) ci-dessous)
  - Recommandé : Visual Studio Code avec l'extension [`Ansible`][ansible-vscode-extension]

## Utilisation

Un `justfile` est fourni pour vous aider à exécuter les commandes les plus courantes. Une fois que vous avez [installé just][just-installation], vous pouvez exécuter ce qui suit :
  - `just` (sans arguments) : lister toutes les recettes/commandes disponibles
  - `just playbook-deploy-infra` : exécuter le playbook (vous pouvez ajouter n'importe quel argument et ils seront passés à la commande `ansible-playbook` sous-jacente)
  - `just lint` : exécuter [ansible-lint][ansible-lint] pour vérifier les playbooks et les rôles à la recherche d'erreurs et de mauvaises pratiques
  - `just todo` : rechercher dans tous les fichiers les commentaires `# TODO` et `# noqa` (ils désactivent les erreurs du linter)
  - `just venv` : créer un environnement virtuel local en utilisant le Python actuellement disponible (dans [`.venv`](./venv)) et installer les dépendances avec `pip`
  - ...et plus encore, voir `just` pour la liste mise à jour

## Comment créer l'inventaire

Pour configurer votre inventaire Ansible, vous pouvez utiliser le fichier d'exemple fourni :

1. Copiez `hosts.example` vers `hosts` :
   ```bash
   cp hosts.example hosts
   ```
2. Éditez `hosts` pour ajouter vos serveurs et les détails de connexion. Le fichier `ansible.cfg` est déjà configuré pour utiliser ce fichier comme inventaire par défaut.

## Liens utiles

  - [Documentation Ansible][ansible-docs]
  - [Liste de tous les modules Ansible][ansible-list-of-modules]
  - [Ansible-lint][ansible-lint]

[ansible-docs]: https://docs.ansible.com/ansible/latest/index.html
[ansible-list-of-modules]: https://docs.ansible.com/ansible/latest/collections/all_plugins.html
[ansible-cmdb]: https://github.com/fboender/ansible-cmdb
[ansible-lint]: https://ansible.readthedocs.io/projects/lint/
[ansible-vscode-extension]: https://marketplace.visualstudio.com/items?itemName=redhat.ansible
[just-installation]: https://just.systems/man/en/packages.html
[just-manual]: https://just.systems/man/en/
