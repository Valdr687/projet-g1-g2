# Modèle de Données et Schéma de Base de Données

Ce document décrit la structure de la base de données relationnelle **PostgreSQL** (avec l'extension **`pgvector`**) déduite des schémas Pydantic du projet ([`api/account/schemas.py`](file:///home/thomas/Documents/Code/projet-g1-g2/api/account/schemas.py), [`api/conversations/schemas.py`](file:///home/thomas/Documents/Code/projet-g1-g2/api/conversations/schemas.py), [`api/documents/schemas.py`](file:///home/thomas/Documents/Code/projet-g1-g2/api/documents/schemas.py)).

---

## 1. Schéma Relationnel (Diagramme Entité-Relation)

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : "possède"
    USERS ||--o{ DOCUMENTS : "possède (owner)"
    USERS ||--o{ USAGE_HISTORY : "consomme"
    CONVERSATIONS ||--o{ MESSAGES : "contient"
    MESSAGES ||--o{ MESSAGE_ATTACHMENTS : "référence"
    DOCUMENTS ||--o{ MESSAGE_ATTACHMENTS : "est joint à"

    USERS {
        uuid id PK
        string email UK
        string hashed_password
        string name
        string surname
        string role
        int quota_limit
        int quota_utilisation
        date quota_reset_date
        datetime created_at
    }

    USAGE_HISTORY {
        int id PK
        uuid user_id FK
        date date
        int utilisation
    }

    CONVERSATIONS {
        uuid id PK
        uuid user_id FK
        string name
        datetime created_at
        datetime updated_at
    }

    MESSAGES {
        uuid id PK
        uuid conversation_id FK
        string type
        text content
        datetime timestamp
    }

    DOCUMENTS {
        uuid id PK
        uuid owner FK
        string name
        bigint size
        string icon
        boolean generated
        datetime created_at
    }

    MESSAGE_ATTACHMENTS {
        uuid message_id PK,FK
        uuid document_id PK,FK
    }
```

---

## 2. Spécification détaillée des tables

### 2.1 Table `users`
*Correspondance schéma : [`UserProfile`](file:///home/thomas/Documents/Code/projet-g1-g2/api/account/schemas.py#L28), [`Quota`](file:///home/thomas/Documents/Code/projet-g1-g2/api/account/schemas.py#L14), [`UserLoginRequest`](file:///home/thomas/Documents/Code/projet-g1-g2/api/account/schemas.py#L38), [`UserRegisterRequest`](file:///home/thomas/Documents/Code/projet-g1-g2/api/account/schemas.py#L44)*

Stocke les informations d'authentification, d'identité, les rôles et les compteurs de quotas.

| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `UUID` | `PRIMARY KEY` | Identifiant unique généré (`uuid4()`). |
| **`email`** | `VARCHAR(255)` | `UNIQUE`, `NOT NULL`, `INDEX` | Adresse email de connexion. |
| **`hashed_password`** | `VARCHAR(255)` | `NOT NULL` | Hash sécurisé du mot de passe (bcrypt / argon2). |
| **`name`** | `VARCHAR(100)` | `NOT NULL` | Prénom de l'utilisateur. |
| **`surname`** | `VARCHAR(100)` | `NOT NULL` | Nom de famille de l'utilisateur. |
| **`role`** | `VARCHAR(50)` | `NOT NULL`, `DEFAULT 'user'` | Rôle de l'utilisateur (`user`, `admin`). |
| **`quota_limit`** | `INTEGER` | `NOT NULL`, `DEFAULT 100` | Limite maximale de requêtes/tokens sur la période. |
| **`quota_utilisation`** | `INTEGER` | `NOT NULL`, `DEFAULT 0` | Consommation actuelle sur la période en cours. |
| **`quota_reset_date`** | `DATE` | `NOT NULL` | Date de réinitialisation périodique du quota. |
| **`created_at`** | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT now()` | Date et heure d'inscription. |

---

### 2.2 Table `usage_history`
*Correspondance schéma : [`UsagePoint`](file:///home/thomas/Documents/Code/projet-g1-g2/api/account/schemas.py#L8)*

Historique journalier de consommation par utilisateur pour le suivi et les graphiques de consommation du profil.

| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `SERIAL` (ou `BIGSERIAL`) | `PRIMARY KEY` | Clé primaire auto-incrémentée. |
| **`user_id`** | `UUID` | `FOREIGN KEY (users.id) ON DELETE CASCADE`, `INDEX` | Référence vers l'utilisateur consommateur. |
| **`date`** | `DATE` | `NOT NULL` | Date du relevé journalier. |
| **`utilisation`** | `INTEGER` | `NOT NULL`, `DEFAULT 0` | Nombre d'unités consommées sur cette journée. |

> **Contrainte d'unicité :** `UNIQUE (user_id, date)` pour éviter les doublons par jour.

---

### 2.3 Table `conversations`
*Correspondance schéma : [`Conversation`](file:///home/thomas/Documents/Code/projet-g1-g2/api/conversations/schemas.py#L23)*

Représente une session de chat / recherche interactive initiée par un utilisateur.

| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `UUID` | `PRIMARY KEY` | Identifiant unique de la conversation. |
| **`user_id`** | `UUID` | `FOREIGN KEY (users.id) ON DELETE CASCADE`, `INDEX` | Propriétaire de la conversation. |
| **`name`** | `VARCHAR(255)` | `NOT NULL`, `DEFAULT 'Nouvelle conversation'` | Titre descriptif de la session de chat. |
| **`created_at`** | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT now()` | Date de création de la session. |
| **`updated_at`** | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT now()` | Date de la dernière activité (pour tri chronologique). |

---

### 2.4 Table `messages`
*Correspondance schéma : [`Message`](file:///home/thomas/Documents/Code/projet-g1-g2/api/conversations/schemas.py#L15), [`TypeMessage`](file:///home/thomas/Documents/Code/projet-g1-g2/api/conversations/schemas.py#L10)*

Messages individuels échangés dans le cadre d'une conversation (envoyés par l'utilisateur ou générés par le bot/système).

| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `UUID` | `PRIMARY KEY` | Identifiant unique du message. |
| **`conversation_id`**| `UUID` | `FOREIGN KEY (conversations.id) ON DELETE CASCADE`, `INDEX` | Conversation à laquelle le message est rattaché. |
| **`type`** | `VARCHAR(20)` | `NOT NULL` | Rôle de l'émetteur : `'sent'` (utilisateur) ou `'received'` (assistant). |
| **`content`** | `TEXT` | `NOT NULL` | Contenu textuel du message. |
| **`timestamp`** | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT now()`, `INDEX` | Horodatage exact d'émission/réception. |

---

### 2.5 Table `documents`
*Correspondance schéma : [`File`](file:///home/thomas/Documents/Code/projet-g1-g2/api/documents/schemas.py#L6)*

Fichiers indexés, données extraites ou documents générés par l'application (rapports d'entreprises, bilans, exports CSV).

| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`id`** | `UUID` | `PRIMARY KEY` | Identifiant unique du document. |
| **`owner`** | `UUID` | `FOREIGN KEY (users.id) ON DELETE SET NULL`, `INDEX` | Utilisateur propriétaire du document. |
| **`name`** | `VARCHAR(255)` | `NOT NULL` | Nom du fichier ou titre du document. |
| **`size`** | `BIGINT` | `NOT NULL`, `DEFAULT 0` | Taille du fichier en octets (*bytes*). |
| **`icon`** | `VARCHAR(100)` | `NOT NULL`, `DEFAULT 'document'` | Nom de l'icône associée ou type MIME. |
| **`generated`** | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | `TRUE` si généré automatiquement par le système, `FALSE` si uploadé. |
| **`created_at`** | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT now()` | Date d'ajout / de génération. |

---

### 2.6 Table d'association `message_attachments`
*Correspondance schéma : [`Message.attachments: list[File]`](file:///home/thomas/Documents/Code/projet-g1-g2/api/conversations/schemas.py#L20)*

Table de liaison plusieurs-à-plusieurs (*Many-to-Many*) entre les messages et les documents joints.

| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| **`message_id`** | `UUID` | `PRIMARY KEY`, `FOREIGN KEY (messages.id) ON DELETE CASCADE` | Référence au message porteur. |
| **`document_id`** | `UUID` | `PRIMARY KEY`, `FOREIGN KEY (documents.id) ON DELETE CASCADE` | Référence au document joint. |

---

## 3. Implémentation SQLModel par Héritage (Zéro Duplication / DRY)

Pour éviter de redéfinir les champs déjà déclarés dans vos schémas Pydantic, les tables de base de données dans [`api/services/db.py`](file:///home/thomas/Documents/Code/projet-g1-g2/api/services/db.py) **héritent directement** des classes de base des schémas.

Les champs communs (`name`, `content`, `type`, `email`, `size`, `icon`...) ne sont écrits qu'**une seule fois**. La table SQLModel n'ajoute que les contraintes de base de données (clés primaires, clés étrangères et relations).

```python
from datetime import date, datetime, timezone
from typing import Optional
from uuid import UUID, uuid4
from sqlmodel import Field, Relationship, SQLModel, create_engine

# Importation directe des schémas Pydantic pour hériter sans duplication
from account.schemas import UsagePoint, UserBase
from conversations.schemas import ConversationBase, MessageBase
from documents.schemas import FileBase


# 1. Table de liaison Plusieurs-à-Plusieurs Message <-> Document
class MessageAttachment(SQLModel, table=True):
    __tablename__ = "message_attachments"

    message_id: UUID = Field(
        foreign_key="messages.id", primary_key=True, ondelete="CASCADE"
    )
    document_id: UUID = Field(
        foreign_key="documents.id", primary_key=True, ondelete="CASCADE"
    )


# 2. Table Users : hérite automatiquement de UserBase (name, surname, email, role)
class UserRecord(UserBase, SQLModel, table=True):
    __tablename__ = "users"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    quota_limit: int = Field(default=100)
    quota_utilisation: int = Field(default=0)
    quota_reset_date: Optional[date] = Field(default=None)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # Relations ORM
    conversations: list["ConversationRecord"] = Relationship(
        back_populates="user"
    )
    documents: list["FileRecord"] = Relationship(back_populates="owner_user")
    usage_history: list["UsageHistoryRecord"] = Relationship(
        back_populates="user"
    )


# 3. Table Usage History : hérite de UsagePoint (date, utilisation)
class UsageHistoryRecord(UsagePoint, SQLModel, table=True):
    __tablename__ = "usage_history"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: UUID = Field(
        foreign_key="users.id", ondelete="CASCADE", index=True
    )

    user: Optional[UserRecord] = Relationship(back_populates="usage_history")


# 4. Table Documents : hérite de FileBase (name, size, icon, generated)
class FileRecord(FileBase, SQLModel, table=True):
    __tablename__ = "documents"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    owner: Optional[UUID] = Field(
        default=None, foreign_key="users.id", ondelete="SET NULL", index=True
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    owner_user: Optional[UserRecord] = Relationship(back_populates="documents")


# 5. Table Conversations : hérite de ConversationBase (name)
class ConversationRecord(ConversationBase, SQLModel, table=True):
    __tablename__ = "conversations"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: Optional[UUID] = Field(
        default=None, foreign_key="users.id", ondelete="CASCADE", index=True
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    user: Optional[UserRecord] = Relationship(back_populates="conversations")
    messages: list["MessageRecord"] = Relationship(
        back_populates="conversation"
    )


# 6. Table Messages : hérite de MessageBase (type, content, timestamp)
class MessageRecord(MessageBase, SQLModel, table=True):
    __tablename__ = "messages"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    conversation_id: UUID = Field(
        foreign_key="conversations.id", ondelete="CASCADE", index=True
    )

    conversation: Optional[ConversationRecord] = Relationship(
        back_populates="messages"
    )
    attachments: list[FileRecord] = Relationship(link_model=MessageAttachment)
```