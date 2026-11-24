# Bloc 3 : Connaissance (RAG)

**Mission :** rendre interrogeable un corpus **fixe** de rapports de cabinets (recherche hybride + reranker), en tirer des plans types, et convertir en texte les PDF envoyés par l'utilisateur (non indexés).

## Interface à respecter (`contrats.interfaces.Connaissance`)

```python
def rechercher(self, requete: str, k: int = 8, filtres: dict | None = None) -> list[Extrait]
def gabarits(self, theme: str) -> list[PlanType]
def lire_pdf(self, contenu: bytes, nom: str) -> str
```

Les `Extrait.id` sont `x1`, `x2`… et doivent être **uniques au sein d'un rapport**. Chaque extrait porte sa `Source` (libellé, page, millésime).

## Fichiers

- `factice.py` : `ConnaissanceFactice` (3 extraits, 1 plan type, texte PDF fictif).
- `reel.py` : `ConnaissanceReelle`, **à écrire**.
- `ingestion.py` (script : PDF → Docling → morceaux → Qdrant), `recherche.py`, `gabarits.py`, `pdf_upload.py`.

Dépendances : `uv sync --extra connaissance` ; Qdrant via `docker compose up -d qdrant`.

## Définition de « fini »

- L'ingestion est rejouable (script idempotent) et documentée.
- `rechercher` renvoie des extraits pertinents avec leur page.
- `lire_pdf` gère un PDF texte et un PDF scanné (ou renvoie un message clair).
- `tests/test_contrats.py` passe avec `ConnaissanceReelle`.

## Premières tâches

1. Réunir le corpus et vérifier qu'il est utilisable (point ouvert du SOCLE §14).
2. Ingestion Docling → Qdrant sur 3 à 5 rapports.
3. Recherche dense, puis hybride, puis reranker.
4. `lire_pdf` avec Docling.
