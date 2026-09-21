# Spécification des Routes (Bêta)

Ce document détaille l'architecture et les différentes routes de l'application frontend pour la version bêta. L'application utilise **SvelteKit** et son système de routage basé sur l'arborescence de fichiers (`src/routes/`).

---

## 1. Tableau récapitulatif des routes

| Route (URL) | Fichier SvelteKit | Accès | Description |
| :--- | :--- | :--- | :--- |
| **`/`** | `src/routes/+page.svelte` | 🔒 Authentifié | Page d'accueil avec interface de chat. Redirige vers `/account/login` si non connecté. |
| **`/account`** | `src/routes/account/+page.svelte` | 🔒 Authentifié | Profil utilisateur : nom, suivi de consommation (tokens/requêtes), rôles. |
| **`/account/login`** | `src/routes/account/login/+page.svelte` | 🌐 Public | Interface de connexion. |
| **`/account/register`** | `src/routes/account/register/+page.svelte` | 🌐 Public | Interface d'inscription. |
| **`/login`** | `src/routes/login/+page.svelte` | 🌐 Public | *Alias* : redirection ou affichage direct vers `/account/login`. |
| **`/register`** | `src/routes/register/+page.svelte` | 🌐 Public | *Alias* : redirection ou affichage direct vers `/account/register`. |
| **`/conversations`** | `src/routes/conversations/+page.svelte` | 🔒 Authentifié | Historique des conversations sous forme de liste filtrable. |
| **`/conversations/[id]`** | `src/routes/conversations/[id]/+page.svelte` | 🔒 Authentifié | Consultation et reprise de la conversation d'identifiant `id`. |
| **`/documents`** | `src/routes/documents/+page.svelte` | 🔒 Authentifié | Galerie et liste des différents documents vectorisés. |
| **`/documents/[id]`** | `src/routes/documents/[id]/+page.svelte` | 🔒 Authentifié | Affichage, métadonnées et analyse détaillée du document d'identifiant `id`. |
| **`/admin`** | `src/routes/admin/+page.svelte` | 🛡️ Admin | Tableau de bord d'administration (gestion utilisateurs, système, quotas). |

---

## 2. Détail des fonctionnalités par route

### `/` — Accueil & Chat
- **Rôle :** Point d'entrée principal de l'application (recherche hybride / dialogue IA).
- **Protection :** Route protégée. Si l'utilisateur n'est pas connecté, il est automatiquement redirigé vers l'interface de connexion (`/account/login`).
- **Composants clés :** Zone de saisie conversationnelle, suggestions d'entreprises, flux de réponse.

### `/account` — Espace utilisateur
- **Rôle :** Vue d'ensemble du compte utilisateur.
- **Données affichées :**
  - Identité (nom, prénom, email).
  - Rôles et autorisations (utilisateur standard, contributeur, admin).
  - Suivi de la consommation (historique des quotas de recherche et de tokens consommés).
- **Sous-routes :**
  - `/account/login` (et son alias `/login`) : Authentification par email / mot de passe.
  - `/account/register` (et son alias `/register`) : Création de compte.

### `/conversations` — Historique des conversations
- **Rôle :** Vue d'ensemble des échanges passés.
- **Fonctionnalités :** Liste chronologique simple, champ de filtre/recherche, bouton d'archivage ou de suppression.
- **`/conversations/[id]` :** Charge dynamiquement l'historique complet des messages de la session `id`.

### `/documents` — Exploration des documents
- **Rôle :** Visualisation des bases de données et documents indexés (fichiers Siren, NAF, bilans...).
- **Fonctionnalités :** Liste tabulaire, recherche par mots-clés, pagination ou défilement infini.
- **`/documents/[id]` :** Affichage unitaire d'un document spécifique avec métadonnées, synthèse et extraits vectorisés.

### `/admin` — Administration
- **Rôle :** Console réservée aux administrateurs.
- **Protection :** Vérification du rôle `admin`. Redirection avec erreur 403 / accès refusé si rôle insuffisant.
- **Fonctionnalités :** Gestion des utilisateurs, journalisation des flux, santé de l'API et métriques système.

---

## 3. Arborescence SvelteKit (`app/src/`)

```text
app/src/
├── app.html                       # Gabarit HTML racine SvelteKit
├── lib/
│   └── navigation.svelte          # Barre de navigation latérale (sidebar) globale
└── routes/
    ├── +layout.svelte             # Layout principal (structure sidebar + header + contenu)
    ├── +page.svelte               # Route / (Chat)
    ├── account/
    │   ├── +page.svelte           # Route /account (Profil, consommation, rôles)
    │   ├── login/
    │   │   └── +page.svelte       # Route /account/login
    │   └── register/
    │       └── +page.svelte       # Route /account/register
    ├── login/
    │   └── +page.svelte           # Alias route /login -> /account/login
    ├── register/
    │   └── +page.svelte           # Alias route /register -> /account/register
    ├── conversations/
    │   ├── +page.svelte           # Route /conversations (Liste historique)
    │   └── [id]/
    │       └── +page.svelte       # Route /conversations/[id] (Détail conversation)
    ├── documents/
    │   ├── +page.svelte           # Route /documents (Liste documents)
    │   └── [id]/
    │       └── +page.svelte       # Route /documents/[id] (Détail document)
    └── admin/
        └── +page.svelte           # Route /admin (Administration)
```