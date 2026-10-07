# Frontend Vauban AI

Interface web du projet, écrite en [Vue 3](https://vuejs.org/) (`<script setup>`) et construite avec [Vite](https://vite.dev/). Le CSS est écrit à la main, sans framework. Le frontend parle à l'API FastAPI du dossier `api/`.

## Lancer en local

L'API doit tourner sur `http://localhost:8000` (voir le [guide de contribution](../CONTRIBUTING.md)). Ensuite, depuis ce dossier :

```bash
mise install    # installe la version de Node.js déclarée dans mise.toml
pnpm install
pnpm dev        # http://localhost:5173
```

En développement, le frontend appelle l'API sous le préfixe `/api`, que le proxy de `vite.config.js` redirige vers `http://localhost:8000`. Pour viser une autre adresse (en production par exemple), définir la variable `VITE_API_URL` avant le build.

Autres commandes : `pnpm build` (compilation dans `dist/`) et `pnpm preview` (aperçu du build).

## Organisation

```text
src/
├── main.js          # Point d'entrée : monte l'application, titre et icône de l'onglet
├── routeur.js       # Routes et protection des pages (connexion, administration)
├── api.js           # Tous les appels à l'API : jetons, renouvellement, flux de recherche
├── etat.js          # État partagé entre les pages (requête, rapport, utilisateur, instance)
├── components/
│   ├── BarreLaterale.vue   # Navigation latérale commune
│   └── Marque.vue          # Nom et icône de l'instance
├── views/           # Une vue par page
└── style/           # CSS : variables, base, mise en page, composants, pages
```

## Pages

| Route | Vue | Accès |
| :--- | :--- | :--- |
| `/connexion` | `ConnexionView.vue` | public |
| `/inscription` | `InscriptionView.vue` | public |
| `/` | `AccueilView.vue` | connecté |
| `/chargement` | `ChargementView.vue` | connecté |
| `/rapport/:id` | `RapportView.vue` | connecté |
| `/historique` | `HistoriqueView.vue` | connecté |
| `/profil` | `ProfilView.vue` | connecté |
| `/admin` | `AdminView.vue` | administrateur |

Les routes de l'API utilisées sont décrites dans [docs/Routes.md](../docs/Routes.md).

## Connexion

Les jetons renvoyés par l'API sont conservés dans le `localStorage` du navigateur. `api.js` ajoute l'en-tête `Authorization` à chaque appel et renouvelle le jeton d'accès quand il a expiré ; si le renouvellement échoue, l'utilisateur est renvoyé à la page de connexion.

Le profil est chargé une fois par chargement de page : un changement de rôle fait par un administrateur n'est visible qu'après un rechargement.
