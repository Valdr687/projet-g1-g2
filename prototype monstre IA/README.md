# Rapports IA : assistant de rapports industriels

Un conseiller décrit sa demande (texte + PDF éventuels) dans le front. L'API lance un workflow Python qui pilote un **LLM local** (Ollama, `gpt-oss:20b`) : cadrage → plan → requêtes SQL → rédaction section par section → vérification des chiffres → rendu PDF Typst.

- Le LLM **ne calcule jamais** : il écrit du SQL. Il **ne met jamais en page** : il remplit du JSON.
- Chaque chiffre est **traçable** jusqu'à une requête SQL (`q3`) ou un extrait de rapport (`x12`).

Le document de référence de l'architecture est [`docs/SOCLE.md`](docs/SOCLE.md).

## Démarrer

Il faut [uv](https://docs.astral.sh/uv/) (`pip install uv` ou `winget install astral-sh.uv`). uv télécharge Python 3.12 tout seul.

```bash
uv sync --extra dev --extra agent --extra analyse   # + --extra connaissance pour le bloc 3
uv run pytest                                       # tout tourne en factice, sans GPU
uv run uvicorn api.main:app --reload                # API sur http://localhost:8000/docs
```

Dans VS Code, ouvrez le dossier, installez les extensions recommandées, puis choisissez l'interpréteur `.venv`. Les tâches (`Ctrl+Shift+P` → *Run Task*) et les configurations de debug (API, tests) sont prêtes.

Pour utiliser le vrai LLM : lancez Ollama (`ollama pull gpt-oss:20b`), puis mettez `implementations.agent: reel` et `modele: gpt-oss:20b` dans `config.yaml` (c'est le réglage par défaut).

## Organisation

| Dossier | Bloc | Rôle |
|---|---|---|
| [`contrats/`](contrats/) | **Tous** | Modèles Pydantic et interfaces partagés. Modification **à 4 uniquement** |
| [`donnees/`](donnees/README.md) | Bloc 1 | Base DuckDB + Parquet, référentiels, catalogue |
| [`analyse/`](analyse/README.md) | Bloc 2 | SQL + garde-fous, graphiques, vérification, rendu Typst |
| [`connaissance/`](connaissance/README.md) | Bloc 3 | RAG (Docling, Qdrant), gabarits, lecture des PDF |
| [`agent/`](agent/README.md), [`api/`](api/), `assemblage.py` | Bloc 4 | Workflow LLM, API, assemblage |

Chaque bloc a une version **factice** (`factice.py`) et une version **réelle** (`reel.py`). On choisit laquelle utiliser dans `config.yaml` → `implementations`. `assemblage.py` est le **seul** endroit où les blocs se rencontrent.

## Règles de travail

- `main` est protégée : on y entre par une PR relue par une autre personne, avec la CI au vert (`ruff` + `pytest`).
- Les branches sont nommées par bloc : `bloc1/import-sirene`, `bloc4/boucle-sql`…
- On ne modifie jamais le dossier d'un autre bloc. Un besoin d'interface passe par une issue, puis une PR sur `contrats/` validée à 4.
- Chaque décision importante est notée en une ligne dans [`DECISIONS.md`](DECISIONS.md).
- `tests/test_contrats.py` et `tests/test_bout_en_bout.py` doivent **toujours** passer, en particulier quand un bloc passe de `factice` à `reel`.
