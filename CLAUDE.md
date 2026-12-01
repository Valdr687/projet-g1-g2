# Vauban AI — Project Context

## Stack obligatoire — ne pas dévier

### Frontend
- **Vue.js** — framework UI (pas React, pas Angular, pas vanilla JS)
- **CSS** — styles manuels (pas Tailwind, pas Bootstrap)

### Backend API
- **Python + FastAPI** — API dans `api/` (pas PHP, pas Node.js), dépendances gérées avec `uv`
- **SQLModel** — tables et schémas ; SQLite par défaut, autre base via `DATABASE_URL`
- **Qdrant** — base de données vectorielle
- **BGE-M3** — modèle d'embeddings pour la vectorisation

### Infra / DevOps
- **Podman + podman-compose** — conteneurisation, rootless sur le VPS (le `compose.yaml` racine reste lançable en local)
- **GitHub** — versioning
- **VPS** — cible de déploiement (via Ansible)

### LLM & IA
- **Modèle RAG custom** — pipeline RAG maison, pas d'API LLM externe type OpenAI/Anthropic
- **Zero Data Retention** — aucune donnée utilisateur conservée côté serveur
- **Prompt Engineering** — optimisation des prompts pour le pipeline RAG

## Règles de développement

- Le frontend, la documentation et les messages affichés sont **en français** ; le code de l'API (`api/`) est écrit en anglais
- Ne jamais suggérer ou introduire une technologie hors stack ci-dessus
- Le pipeline RAG suit 5 étapes fixes : analyse requête → pré-filtrage structuré → recherche vectorielle Qdrant → re-ranking → synthèse
- Les données sources sont des CSV INSEE/SIREN dans `données/csv/`
- Le déploiement se fait via les playbooks Ansible dans `ansible/`

## Structure du projet

```
projet-g1-g2/
├── api/          # Backend FastAPI (routes : docs/Routes.md, base : docs/DB.md)
├── app/          # Frontend Vue.js
├── web/          # Anciennes maquettes HTML + ancienne API PHP de démonstration
├── docs/         # Documentation (routes, base de données, déploiement)
├── ansible/      # Déploiement (playbooks, rôles Docker/Compose)
├── données/csv/  # Données brutes (SIREN, NAF, mots-clés...)
└── vectorisation/ # Pipeline d'embeddings BGE-M3 / Qdrant
```
