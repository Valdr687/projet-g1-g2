# Bloc 1 : Base de données

**Mission :** construire une base DuckDB + Parquet **préchargée** (aucun appel API pendant la génération) à partir des sources open data, avec des référentiels NAF et géographiques, et un catalogue qui explique chaque table au LLM.

## Interface à respecter (`contrats.interfaces.Base`)

```python
def ouvrir_base(self) -> duckdb.DuckDBPyConnection        # lecture seule
def catalogue_texte(self) -> str                          # markdown injecté dans le prompt SQL
def chercher_referentiel(self, terme: str, type: str | None = None) -> list[CodeReferentiel]
```

Utilisée par : bloc 2 (exécution SQL), bloc 4 (catalogue dans le prompt, outil `chercher_referentiel`).

## Fichiers

- `factice.py` : `BaseFactice`, la référence de comportement (3 tables en mémoire, données FICTIVES).
- `reel.py` : `BaseReelle`, **à écrire**.
- `imports/` : un script par source (`insee.py`, `sirene.py`, `douanes.py`, `georisques.py`…).
- `construire_base.py` : brut → Parquet détaillé → vues agrégées (`base.duckdb`).
- `referentiels.py`, `catalogue.yaml`.

## Définition de « fini »

- `BaseReelle` ouvre `base.duckdb` en `read_only=True`.
- `catalogue_texte()` décrit chaque table, colonne, unité, millésime et piège (secret statistique, codes en chaîne…).
- `chercher_referentiel` trouve « textile », « Nouvelle Aquitaine » (sans tiret, sans accent) et les codes exacts.
- `tests/test_contrats.py` passe avec `BaseReelle`, et `config.yaml` peut passer à `base: reel`.

## Premières tâches

1. Lister les sources définitives (point ouvert du SOCLE §14) et la région de démo.
2. Écrire l'import INSEE emploi NAF × département et la table agrégée équivalente à `emploi_naf_dep`.
3. Référentiels NAF (rév. 2) et géo (COG), puis `chercher_referentiel`.
4. `catalogue.yaml` → `catalogue_texte()`.
