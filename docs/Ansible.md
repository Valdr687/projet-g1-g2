# Playbooks Ansible

## Prérequis

Le guide suivant est prévu pour Linux. Il est possible d'utiliser WSL, mais cela n'est ni testé ni recommandé.

Pour la machine cliente, les prérequis sont les suivants :
- `just` : pour gérer et exécuter les commandes utiles (comme l'installation des dépendances).
- `figlet` et `lolcat-c` : pour générer l'art ASCII utilisé dans la bannière MOTD.
- une clé SSH (Github a un bon guide pour cela : [Creating SSH keys - GitHub Docs](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent))

Pour installer ces outils sous Debian/Ubuntu, vous pouvez exécuter la commande suivante :
```sh
sudo apt install just figlet lolcat-c
```

Ou sous Fedora :

```sh
sudo dnf install just figlet lolcat-c
```

Sur les serveurs gérés :
- Un accès SSH avec une clé SSH configurée (par exemple, Proxmox permet d'ajouter une clé SSH lors de la création d'une instance).

Pour développer sur votre ordinateur :
- **Recommandé :** Visual Studio Code avec l'extension [`Ansible`][ansible-vscode-extension].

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

C'est tout pour cette partie ! La suite des instructions se trouve dans le [README principal](../README.md).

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
