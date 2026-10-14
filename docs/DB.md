# Modèle de Données et Schéma de Base de Données

Ce document décrit la base de données relationnelle de l'API (`api/`). Les tables sont déclarées avec **SQLModel** dans les fichiers `schemas.py` de chaque module et versionnées avec Alembic (`api/migrations/`).

Par défaut, la base est un fichier **SQLite** (`api/database.db`). Une autre base se configure avec la variable `DATABASE_URL` ; le `compose.yaml` à la racine fournit une instance PostgreSQL (image `pgvector`) pour cet usage, avec le pilote psycopg 3 inclus dans les dépendances.

Appliquer les migrations avec `cd api && uv run alembic upgrade head`. La procédure de reprise des bases existantes et les commandes de test sont dans [api/README.md](../api/README.md).

---

## 1. Schéma Relationnel (Diagramme Entité-Relation)

```mermaid
erDiagram
    USER ||--o{ USERGROUPLINK : "appartient à"
    GROUP ||--o{ USERGROUPLINK : "regroupe"
    USER ||--o{ REFRESHTOKEN : "détient"
    USER ||--o| QUOTA : "dispose de"
    USER ||--o{ USAGEPOINT : "consomme"
    USER ||--o{ CONVERSATION : "possède"
    USER ||--o{ DOCUMENT : "possède"
    CONVERSATION ||--o{ MESSAGE : "contient"
    MESSAGE ||--o{ MESSAGEATTACHMENT : "référence"
    DOCUMENT ||--o{ MESSAGEATTACHMENT : "est joint à"

    USER {
        uuid id PK
        string username UK
        string email UK
        string name
        string surname
        string hashed_password
        boolean disabled
        boolean validated
    }

    GROUP {
        int id PK
        string name UK
    }

    USERGROUPLINK {
        uuid user_id PK,FK
        int group_id PK,FK
    }

    REFRESHTOKEN {
        uuid id PK
        string token_hash UK
        uuid user_id FK
        datetime expires_at
        boolean revoked
        datetime created_at
    }

    QUOTAPLAN {
        int id PK
        int limit
        int reset_days
    }

    INSTANCECONFIG {
        int id PK
        string name
        string description
        string icon
    }

    QUOTA {
        uuid user_id PK,FK
        int utilisation
        date reset_date
    }

    USAGEPOINT {
        int id PK
        uuid user_id FK
        date date
        int utilisation
    }

    CONVERSATION {
        uuid id PK
        uuid user_id FK
        string name
        datetime created_at
        datetime updated_at
    }

    MESSAGE {
        uuid id PK
        uuid conversation_id FK
        string type
        text content
        datetime timestamp
        json report
    }

    DOCUMENT {
        uuid id PK
        uuid owner_id FK
        string name
        int size
        string icon
        boolean generated
        datetime created_at
    }

    MESSAGEATTACHMENT {
        uuid message_id PK,FK
        uuid document_id PK,FK
    }
```

---

## 2. Spécification détaillée des tables

Les noms de tables sont ceux générés par SQLModel (nom de la classe en minuscules). Toutes les dates et heures sont en UTC, stockées sans fuseau horaire pour rester compatibles avec SQLite.

### 2.1 Comptes — `api/account/schemas.py`

#### Table `user`

Identité et authentification d'un utilisateur.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `UUID` | `PRIMARY KEY` | Identifiant unique généré (`uuid4()`). |
| **`username`** | `VARCHAR` | `UNIQUE`, `NOT NULL`, `INDEX` | Nom d'utilisateur, sert d'identifiant de connexion (3 à 32 caractères). |
| **`email`** | `VARCHAR` | `UNIQUE`, `NOT NULL`, `INDEX` | Adresse email. |
| **`name`** | `VARCHAR` | `NOT NULL` | Prénom (1 à 100 caractères). |
| **`surname`** | `VARCHAR` | `NOT NULL` | Nom de famille (1 à 100 caractères). |
| **`hashed_password`** | `VARCHAR` | `NOT NULL` | Hash du mot de passe (argon2). |
| **`disabled`** | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | Compte désactivé par un administrateur. |
| **`validated`** | `BOOLEAN` | `NOT NULL`, `DEFAULT TRUE` | `FALSE` tant que le compte attend la validation d'un administrateur (réglage `ACCOUNT_VALIDATION`). |

#### Table `group`

Groupes servant de rôles. Deux groupes sont créés au démarrage : `user` (0) et `admin` (2). Le groupe historique `doctor` n’est conservé que s’il a encore des membres. L'appartenance au groupe `admin` donne accès aux routes d'administration.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `INTEGER` | `PRIMARY KEY` | Identifiant du groupe. |
| **`name`** | `VARCHAR` | `UNIQUE`, `NOT NULL`, `INDEX` | Nom du groupe. |

#### Table `usergrouplink`

Table de liaison plusieurs-à-plusieurs entre utilisateurs et groupes.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`user_id`** | `UUID` | `PRIMARY KEY`, `FOREIGN KEY (user.id) ON DELETE CASCADE` | Utilisateur. |
| **`group_id`** | `INTEGER` | `PRIMARY KEY`, `FOREIGN KEY (group.id) ON DELETE CASCADE` | Groupe. |

#### Table `refreshtoken`

Jetons de rafraîchissement émis à la connexion. Seul le hash du jeton est stocké.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `UUID` | `PRIMARY KEY` | Identifiant unique. |
| **`token_hash`** | `VARCHAR` | `UNIQUE`, `NOT NULL`, `INDEX` | Hash SHA-256 du jeton. |
| **`user_id`** | `UUID` | `FOREIGN KEY (user.id) ON DELETE CASCADE`, `NOT NULL` | Utilisateur détenteur. |
| **`expires_at`** | `DATETIME` | `NOT NULL` | Date d'expiration. |
| **`revoked`** | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | Jeton révoqué (déconnexion, renouvellement, changement de mot de passe). |
| **`created_at`** | `DATETIME` | `NOT NULL` | Date d'émission. |

---

### 2.2 Quotas — `api/quota/schemas.py`

#### Table `quotaplan`

Plan de quota commun à tous les utilisateurs. La table ne contient qu'une ligne (`id = 1`), créée à la première utilisation à partir des réglages `QUOTA_LIMIT` et `QUOTA_RESET_DAYS`, puis modifiable par un administrateur.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `INTEGER` | `PRIMARY KEY` | Toujours 1. |
| **`limit`** | `INTEGER` | `NOT NULL` | Nombre maximal de recherches par utilisateur sur une période. |
| **`reset_days`** | `INTEGER` | `NOT NULL` | Durée d'une période, en jours. |

#### Table `quota`

Consommation d'un utilisateur sur la période en cours. La ligne est créée à la première utilisation. Quand `reset_date` est atteinte, la consommation repart de zéro pour une nouvelle période.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`user_id`** | `UUID` | `PRIMARY KEY`, `FOREIGN KEY (user.id) ON DELETE CASCADE` | Utilisateur concerné. |
| **`utilisation`** | `INTEGER` | `NOT NULL`, `DEFAULT 0` | Recherches consommées sur la période en cours. |
| **`reset_date`** | `DATE` | `NOT NULL` | Date de remise à zéro. |

#### Table `usagepoint`

Historique journalier de consommation, pour le suivi affiché dans le profil. Il est conservé lors des remises à zéro du quota.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `INTEGER` | `PRIMARY KEY` | Clé primaire auto-incrémentée. |
| **`user_id`** | `UUID` | `FOREIGN KEY (user.id) ON DELETE CASCADE`, `INDEX` | Utilisateur consommateur. |
| **`date`** | `DATE` | `NOT NULL` | Jour du relevé. |
| **`utilisation`** | `INTEGER` | `NOT NULL`, `DEFAULT 0` | Recherches consommées ce jour-là. |

> **Contrainte d'unicité :** `UNIQUE (user_id, date)` pour n'avoir qu'un relevé par jour.

---

### 2.3 Conversations — `api/conversations/schemas.py`

#### Table `conversation`

Session de recherche d'un utilisateur.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `UUID` | `PRIMARY KEY` | Identifiant unique de la conversation. |
| **`user_id`** | `UUID` | `FOREIGN KEY (user.id) ON DELETE CASCADE`, `INDEX` | Propriétaire de la conversation. |
| **`name`** | `VARCHAR` | `NOT NULL`, défaut `'Nouvelle conversation'` | Titre. Remplacé par la première question si laissé par défaut. |
| **`created_at`** | `DATETIME` | `NOT NULL` | Date de création. |
| **`updated_at`** | `DATETIME` | `NOT NULL` | Date de la dernière activité (tri de l'historique). |

#### Table `message`

Messages d'une conversation : question de l'utilisateur ou réponse du système.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `UUID` | `PRIMARY KEY` | Identifiant unique du message. |
| **`conversation_id`** | `UUID` | `FOREIGN KEY (conversation.id) ON DELETE CASCADE`, `INDEX` | Conversation de rattachement. |
| **`type`** | `VARCHAR` | `NOT NULL` | `'sent'` (utilisateur) ou `'received'` (système). |
| **`content`** | `VARCHAR` | `NOT NULL` | Texte du message. Pour une réponse, la synthèse du rapport. |
| **`timestamp`** | `DATETIME` | `NOT NULL`, `INDEX` | Horodatage du message. |
| **`report`** | `JSON` | `NULL` | Rapport de recherche complet d'une réponse : `{"synthese": ..., "entreprises": [...]}`. |

Supprimer une conversation supprime ses messages.

#### Table `messageattachment`

Table de liaison plusieurs-à-plusieurs entre les messages et les documents joints.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`message_id`** | `UUID` | `PRIMARY KEY`, `FOREIGN KEY (message.id) ON DELETE CASCADE` | Message porteur. |
| **`document_id`** | `UUID` | `PRIMARY KEY`, `FOREIGN KEY (document.id) ON DELETE CASCADE` | Document joint. |

---

### 2.4 Documents — `api/documents/schemas.py`

#### Table `document`

Métadonnées des documents d'un utilisateur. Le contenu est stocké dans le répertoire privé `UPLOAD_DIR/<owner UUID>/<document UUID>`, et téléchargé via une route authentifiée.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `UUID` | `PRIMARY KEY` | Identifiant unique du document. |
| **`owner_id`** | `UUID` | `FOREIGN KEY (user.id) ON DELETE CASCADE`, `INDEX` | Utilisateur propriétaire. |
| **`name`** | `VARCHAR` | `NOT NULL` | Nom du fichier ou titre du document. |
| **`size`** | `INTEGER` | `NOT NULL`, `DEFAULT 0` | Taille en octets. |
| **`icon`** | `VARCHAR` | `NOT NULL`, défaut `'document'` | Nom de l'icône associée. |
| **`generated`** | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | `TRUE` si produit par le système, `FALSE` si ajouté par l'utilisateur. |
| **`created_at`** | `DATETIME` | `NOT NULL` | Date d'ajout. |

---

### 2.5 Administration — `api/admin/schemas.py`

#### Table `instanceconfig`

Configuration globale de l'instance, lisible par tous et modifiable par un administrateur. La table ne contient qu'une ligne (`id = 1`), créée à la première lecture avec les valeurs par défaut.

| Colonne | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `INTEGER` | `PRIMARY KEY` | Toujours 1. |
| **`name`** | `VARCHAR` | `NOT NULL`, défaut `'Vauban'` | Nom affiché de l'instance. |
| **`description`** | `VARCHAR` | `NOT NULL` | Texte de présentation. |
| **`icon`** | `VARCHAR` | `NOT NULL`, défaut `'/favicon.svg'` | Chemin ou URL de l'icône. |

---

## 3. Organisation du code

Chaque module de l'API regroupe ses tables et ses schémas d'échange dans un même fichier `schemas.py`, selon le même principe :

- une classe `XxxBase` porte les champs communs ;
- la classe de table (`table=True`) en hérite et ajoute les clés et les champs internes ;
- les classes `XxxPublic`, `XxxCreate` et `XxxUpdate` en héritent pour décrire ce que l'API renvoie et accepte.

Les champs communs ne sont ainsi écrits qu'une seule fois. Toute nouvelle table doit être importée dans `api/database/init_db.py` pour être détectée par Alembic lors de la génération de migrations.

## 4. Intégrité et suppressions

Chaque connexion SQLite active `PRAGMA foreign_keys=ON`. Les clés étrangères vers
les utilisateurs (y compris jetons et appartenances aux groupes), conversations,
messages et documents appliquent leurs cascades également sous PostgreSQL.
Supprimer un utilisateur supprime ses données liées ; la route de suppression
supprime aussi son répertoire de fichiers privés.
