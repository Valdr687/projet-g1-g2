# Spécification des Routes

Ce document décrit les routes de l'API FastAPI (`api/`) et les pages du frontend Vue (`app/`).

La documentation interactive de l'API, générée automatiquement, est disponible sur `http://127.0.0.1:8000/docs` quand le serveur tourne.

---

## 1. Routes de l'API (`api/`)

Accès : 🌐 public, 🔒 utilisateur connecté, 🛡️ administrateur (groupe `admin`).

Un utilisateur connecté envoie son jeton d'accès dans l'en-tête `Authorization: Bearer <access_token>`. Il ne voit que ses propres conversations, documents et quotas : toute ressource d'un autre utilisateur répond `404`.

### 1.1 Authentification et compte

| Méthode | Route | Accès | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/account/users/create` | 🌐 | Inscription (`username`, `email`, `name`, `surname`, `password`). |
| `POST` | `/account/login` | 🌐 | Connexion. Limité à 5 appels par minute. |
| `POST` | `/account/token/refresh` | 🌐 | Échange un jeton de rafraîchissement contre une nouvelle paire de jetons. Limité à 10 appels par minute. |
| `POST` | `/account/logout` | 🔒 | Révoque le jeton de rafraîchissement fourni. |
| `POST` | `/account/change-password` | 🔒 | Change son mot de passe (l'ancien est demandé). |
| `GET` | `/account/users/me` | 🔒 | Profil de l'utilisateur connecté. |
| `GET` | `/account/quota` | 🔒 | Quota de l'utilisateur connecté et historique journalier. |
| `GET` | `/config` | 🌐 | Nom, description et icône de l'instance. |

`/account/login` attend un **formulaire** (`application/x-www-form-urlencoded`) avec les champs `username` et `password`, pas du JSON. L'identifiant est le nom d'utilisateur, pas l'email. La réponse contient `access_token` (30 minutes par défaut), `refresh_token` (7 jours) et `token_type`.

**Validation des comptes.** Avec le réglage `ACCOUNT_VALIDATION=true` (désactivé par défaut), un nouveau compte est créé avec `validated: false` et `/account/login` lui répond `403` tant qu'un administrateur ne l'a pas validé.

### 1.2 Conversations et recherche

| Méthode | Route | Accès | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/conversations/` | 🔒 | Liste des conversations, la plus récemment active d'abord. |
| `POST` | `/conversations/` | 🔒 | Crée une conversation vide (`name` facultatif). |
| `GET` | `/conversations/{id}` | 🔒 | Une conversation avec tous ses messages. |
| `PATCH` | `/conversations/{id}` | 🔒 | Renomme une conversation. |
| `DELETE` | `/conversations/{id}` | 🔒 | Supprime une conversation et ses messages. |
| `POST` | `/conversations/{id}/messages` | 🔒 | Envoie un message et attend la réponse complète (JSON). |
| `POST` | `/conversations/{id}/messages/stream` | 🔒 | Envoie un message et suit la recherche étape par étape (SSE). |

Les deux routes d'envoi attendent `{"content": "...", "attachments_ids": []}`. Une conversation laissée sans nom prend le texte de sa première question.

Chaque recherche aboutie compte pour 1 dans le quota. Quand le quota est épuisé, les deux routes répondent `429` et le message n'est pas enregistré.

**Réponse JSON** (`/messages`) : `{"sent": <message envoyé>, "received": <réponse>}`. La réponse porte le rapport dans son champ `report`.

**Flux SSE** (`/messages/stream`) : la réponse est de type `text/event-stream`. Comme la route est en `POST` avec un jeton, le navigateur doit la lire avec `fetch` (l'API `EventSource` ne permet ni l'un ni l'autre). Les événements arrivent dans cet ordre :

| Événement | Données | Signification |
| :--- | :--- | :--- |
| `connexion` | `statut`, `temps` | Les sources de données sont jointes. |
| `etape` | `num` (1 à 5), `meta` | L'étape `num` du pipeline est terminée. |
| `prompt_rag` | `contenu` | Prompt envoyé au LLM (émis après l'étape 3). |
| `rapport` | `synthese`, `entreprises`, `conversation_id`, `sent_message_id`, `message_id` | Rapport final, toujours le dernier événement. |
| `erreur` | `message` | La recherche a échoué ; aucun rapport ne suivra. |

Chaque entrée de `entreprises` contient `rang`, `pertinence`, `nom`, `siren`, `siret`, `localisation`, `description` et `sources` (liste de `num`, `label`, `domaine`).

> **Mode démonstration.** Le pipeline réel (BGE-M3, Qdrant, LLM) n'est pas encore branché. Tant que `DEMO_MODE` vaut `true` (valeur par défaut), toute requête renvoie le même jeu de données de démonstration. Avec `DEMO_MODE=false`, `/messages` répond `503` et `/messages/stream` émet `erreur`. Le point de branchement est `run_pipeline` dans `api/service/ai.py`.

### 1.3 Documents

| Méthode | Route | Accès | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/documents/` | 🔒 | Liste de ses documents, le plus récent d'abord. |
| `POST` | `/documents/` | 🔒 | Enregistre les métadonnées (`name`, `size`, `icon`) au format JSON. |
| `POST` | `/documents/upload` | 🔒 | Envoie un fichier (`multipart/form-data`, champ `file`), stocke le contenu et les métadonnées. |
| `GET` | `/documents/{id}` | 🔒 | Un document. |
| `GET` | `/documents/{id}/download` | 🔒 | Télécharge son fichier. |
| `DELETE` | `/documents/{id}` | 🔒 | Supprime un document. |

Seules les métadonnées sont enregistrées : l'envoi et le stockage du fichier lui-même restent à faire.

### 1.4 Administration

| Méthode | Route | Accès | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/account/users/` | 🛡️ | Liste des utilisateurs (`offset`, `limit`). Avec `validated=false` : les comptes en attente de validation. |
| `GET` | `/account/users/{id}` | 🛡️ | Un utilisateur. |
| `PATCH` | `/account/users/{id}` | 🛡️ | Modifie un profil ou désactive un compte. |
| `POST` | `/account/users/{id}/validate` | 🛡️ | Valide un compte en attente. |
| `DELETE` | `/account/users/{id}` | 🛡️ | Supprime un utilisateur (pas son propre compte). |
| `POST` | `/account/groups/` | 🛡️ | Crée un groupe. |
| `GET` | `/account/groups/` | 🛡️ | Liste des groupes. |
| `POST` | `/account/users/{id}/groups/{group_id}` | 🛡️ | Ajoute un utilisateur à un groupe. |
| `GET` | `/account/users/{id}/quota` | 🛡️ | Quota d'un utilisateur. |
| `POST` | `/account/users/{id}/quota/reset` | 🛡️ | Remet la consommation à zéro et démarre une nouvelle période. |
| `GET` | `/admin/quotas` | 🛡️ | Plan de quota commun à tous les utilisateurs (`limit`, `reset_days`). |
| `PATCH` | `/admin/quotas` | 🛡️ | Modifie le plan de quota. |
| `PATCH` | `/admin/config` | 🛡️ | Modifie la configuration de l'instance (`name`, `description`, `icon`). |

Le plan de quota est unique : la nouvelle limite s'applique tout de suite à tous les utilisateurs, la nouvelle durée de période à partir de la prochaine remise à zéro de chacun. Ses valeurs initiales viennent des réglages `QUOTA_LIMIT` et `QUOTA_RESET_DAYS`.

Aucune route ne permet de créer le premier administrateur : il faut ajouter l'utilisateur au groupe `admin` (identifiant 2) directement en base.

---

## 2. Pages du frontend (`app/`)

Le frontend Vue utilise `vue-router` en mode *hash* (les URL sont de la forme `/#/historique`). Les routes et la protection des pages sont déclarées dans `app/src/routeur.js`.

| Route | Vue | Accès | Description |
| :--- | :--- | :--- | :--- |
| `/connexion` | `views/ConnexionView.vue` | 🌐 | Connexion. |
| `/inscription` | `views/InscriptionView.vue` | 🌐 | Création de compte. |
| `/` | `views/AccueilView.vue` | 🔒 | Accueil et saisie de la requête. |
| `/chargement` | `views/ChargementView.vue` | 🔒 | Suivi des 5 étapes de la recherche en temps réel. |
| `/rapport/:id` | `views/RapportView.vue` | 🔒 | Synthèse et fiches des entreprises de la conversation `id`. |
| `/historique` | `views/HistoriqueView.vue` | 🔒 | Historique des recherches. |
| `/profil` | `views/ProfilView.vue` | 🔒 | Profil, quota et historique de consommation. |
| `/admin` | `views/AdminView.vue` | 🛡️ | Comptes en attente, utilisateurs, plan de quota, configuration. |

Un visiteur non connecté est renvoyé vers `/connexion`, puis ramené à la page demandée une fois connecté. Un utilisateur qui n'est pas administrateur est renvoyé de `/admin` vers l'accueil.

Tous les appels à l'API passent par `app/src/api.js`, qui conserve les jetons, ajoute l'en-tête `Authorization` et renouvelle le jeton d'accès. L'état partagé entre les pages (requête, rapport, utilisateur, instance) est dans `etat.js`, la barre latérale commune dans `components/BarreLaterale.vue`.

Correspondance entre les pages et les routes de l'API :

| Page | Routes de l'API |
| :--- | :--- |
| Connexion, inscription | `/account/login`, `/account/users/create` |
| Toutes les pages | `/config`, `/account/users/me`, `/account/token/refresh` |
| Chargement | `POST /conversations/`, `POST /conversations/{id}/messages/stream` |
| Rapport | `GET /conversations/{id}` |
| Historique | `GET /conversations/`, `DELETE /conversations/{id}` |
| Profil | `/account/quota`, `/account/logout` |
| Administration | `/account/users/...`, `/admin/quotas`, `/admin/config` |
