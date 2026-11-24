# Socle du projet : assistant IA de rapports industriels

> Document de référence pour construire le socle commun (contrats, versions factices, assemblage, tests), avant que chacun des 4 blocs ne développe sa partie.
> **Règle d'or :** une fois `contrats/` validé en réunion, on ne le modifie qu'avec l'accord des 4.

---

## 1. Rappel de l'architecture

L'utilisateur envoie une demande (texte + PDF éventuels) depuis le **front, déjà développé**, à une **API FastAPI**. Un **workflow Python** pilote le **LLM local** (Ollama, `gpt-oss:20b`) à travers des étapes fixes :

```
1. Cadrage     → secteurs NAF + territoires + période    (outil : chercher_referentiel)
2. Plan        → sections et besoins en données           (outils : gabarits, rechercher)
3. Requêtes    → un ou plusieurs SQL par besoin           (outil : requete_sql, boucle de correction)
4. Rédaction   → une Section JSON à la fois               (outil : creer_graphique)
5. Vérification→ chiffres du texte ↔ résultats SQL        (verifier_chiffres)
6. Révision    → commentaire du conseiller → régénère une section
7. Rendu       → template Typst + rapport.json → PDF      (rendre_pdf)
```

**Principes :**
- **Le LLM est une fonction texte → texte.** C'est Python qui orchestre, exécute les outils et rappelle le LLM.
- **Le LLM ne calcule jamais**, il écrit du SQL. **Il ne met jamais en page**, il remplit du JSON.
- **Chaque chiffre est traçable** jusqu'à une requête SQL (`q3`) ou un extrait de rapport (`x12`).

---

## 2. Décisions figées

| Sujet | Décision |
|---|---|
| Identifiants | Résultats SQL : `q1`, `q2`… · Extraits RAG : `x1`, `x2`… (uniques au sein d'un rapport) |
| Fichiers d'un rapport | Tout dans `travail/<rapport_id>/` : `q*.parquet`, `*.svg`, `rapport.json`, `rapport.pdf` |
| Synchrone / asynchrone | Les fonctions des blocs sont **synchrones**. Seule l'API gère l'asynchrone (jobs) |
| Erreurs d'outil | Lever `ErreurOutil("message lisible par le LLM")`. La boucle d'agent renvoie ce message au LLM |
| Unité générée par le LLM | **Une `Section` à la fois**, avec la sortie JSON contrainte au schéma |
| Mise en page | Template Typst écrit par un humain (bloc 2). Brique `typst_libre` compilée à part, avec 2 essais puis repli |
| Modèle | Interchangeable via `config.yaml` (`gpt-oss:20b` par défaut, `qwen3.6:35b-a3b` à tester) |
| Données | Base **DuckDB + Parquet préchargée** (pas d'appel API pendant la génération) |
| PDF de l'utilisateur | Convertis en texte (`lire_pdf`), **non indexés** dans le RAG (le RAG = corpus fixe) |
| Environnement | Python 3.12 · `uv` · `pytest` · `ruff` · dépendances optionnelles par bloc |

---

## 3. Arborescence et responsabilités

```
projet/
├── contrats/                  ← TOUS (jour 1), puis modification à 4 uniquement
│   ├── modeles.py             # modèles Pydantic partagés
│   ├── interfaces.py          # signatures promises par chaque bloc + ErreurOutil
│   └── exemples/
│       └── rapport_exemple.json   # un rapport complet valide (sert au template et au front)
│
├── donnees/                   ← BLOC 1 · Base de données
│   ├── imports/               # insee.py, sirene.py, douanes.py, georisques.py…
│   ├── construire_base.py     # brut → Parquet détaillé → vues agrégées (base.duckdb)
│   ├── referentiels.py        # NAF + géo
│   ├── catalogue.yaml         # description de chaque table / colonne / unité / piège
│   ├── reel.py                # BaseReelle (implémente l'interface Base)
│   └── factice.py             # BaseFactice : mini-base en mémoire
│
├── analyse/                   ← BLOC 2 · Outils d'analyse + rendu
│   ├── sql.py                 # requete_sql + garde-fous
│   ├── graphiques.py          # creer_graphique → SVG
│   ├── verification.py        # verifier_chiffres
│   ├── rendu/
│   │   ├── template.typ       # charte + briques
│   │   └── compiler.py        # rendre_pdf (+ typst_libre)
│   ├── tests_sql.yaml         # jeu de test : question → résultat attendu
│   ├── reel.py                # AnalyseReelle
│   └── factice.py             # AnalyseFactice
│
├── connaissance/              ← BLOC 3 · RAG
│   ├── ingestion.py           # corpus PDF → Docling → morceaux → Qdrant (script)
│   ├── recherche.py           # recherche hybride + reranker
│   ├── gabarits.py            # plans types tirés des rapports
│   ├── pdf_upload.py          # lire_pdf (PDF utilisateur → texte)
│   ├── reel.py                # ConnaissanceReelle
│   └── factice.py             # ConnaissanceFactice
│
├── agent/                     ← BLOC 4 · Agent
│   ├── llm.py                 # ClientLLM (Ollama, API compatible OpenAI) + ClientLLMFactice
│   ├── outils.py              # schémas JSON des outils exposés au LLM → appels aux blocs 1 à 3
│   ├── workflow.py            # Agent : les étapes 1 à 6
│   ├── factice.py             # AgentFactice : renvoie rapport_exemple.json
│   └── prompts/               # cadrage.md, plan.md, requetes.md, redaction.md, revision.md
│
├── api/                       ← BLOC 4 · API
│   ├── main.py                # endpoints (à caler sur le front existant)
│   └── jobs.py                # file de tâches (une génération à la fois sur le GPU)
│
├── assemblage.py              ← BLOC 4 · le SEUL endroit où les blocs se rencontrent
├── config.yaml
├── pyproject.toml
├── docker-compose.yml         # qdrant + redis (Ollama tourne nativement pour le GPU)
├── .github/workflows/ci.yml   # ruff + pytest à chaque PR
└── tests/
    ├── test_contrats.py       # chaque implémentation renvoie les bons types
    └── test_bout_en_bout.py   # toute la chaîne en factice → PDF
```

---

## 4. Points de branchement

Ces fonctions sont **tout ce qui traverse les frontières**. Le reste est interne à chaque bloc.

| Fonction | Fournie par | Utilisée par |
|---|---|---|
| `ouvrir_base()`, `catalogue_texte()` | Bloc 1 | Bloc 2 (exécution SQL), Bloc 4 (catalogue dans le prompt) |
| `chercher_referentiel(terme)` | Bloc 1 | Bloc 4 (outil du LLM) |
| `requete_sql(sql, dossier)` | Bloc 2 | Bloc 4 (outil du LLM) |
| `creer_graphique(spec, dossier)` | Bloc 2 | Bloc 4 |
| `verifier_chiffres(section, resultats)` | Bloc 2 | Bloc 4 |
| `rendre_pdf(rapport, dossier)` | Bloc 2 | Bloc 4 (API) |
| `rechercher(requete)`, `gabarits(theme)` | Bloc 3 | Bloc 4 (outils du LLM) |
| `lire_pdf(contenu, nom)` | Bloc 3 | Bloc 4 (API) |
| `generer(demande, pdfs)`, `reviser_section(...)` | Bloc 4 | API |
| `Rapport` (JSON) | `contrats/` | Bloc 4 le produit · Bloc 2 le rend · le front l'affiche et le modifie |

**Dépendances :** les blocs 1 et 3 ne dépendent de personne. Le bloc 2 dépend du bloc 1 (via `ouvrir_base`). Le bloc 4 dépend de tous, **uniquement via `assemblage.py`**.

---

## 5. `contrats/modeles.py`

```python
from typing import Annotated, Literal
from pydantic import BaseModel, Field

# ---------- Traçabilité ----------
class Source(BaseModel):
    type: Literal["sql", "rapport_cabinet", "pdf_utilisateur"]
    libelle: str                     # "INSEE – emploi NAF × dép." / "Rapport X 2025"
    url: str | None = None
    page: int | None = None
    millesime: str | None = None

# ---------- Bloc 1 : référentiels ----------
class CodeReferentiel(BaseModel):
    type: Literal["naf", "region", "departement", "commune"]
    code: str
    libelle: str

class Cadrage(BaseModel):            # produit à l'étape 1
    secteurs: list[CodeReferentiel]
    territoires: list[CodeReferentiel]
    periode: tuple[int, int]         # (2015, 2024)

# ---------- Bloc 2 : analyse ----------
class ResultatSQL(BaseModel):
    id: str                          # "q3"
    sql: str
    colonnes: list[str]
    lignes: list[list]               # 50 max : ce que voit le LLM
    nb_lignes_total: int
    tronque: bool
    sources: list[Source]
    chemin_parquet: str              # résultat complet, pour graphiques et tableaux

class SpecGraphique(BaseModel):
    type: Literal["barres", "courbe", "camembert", "carte"]
    resultat_id: str
    x: str
    y: list[str]
    titre: str

class Alerte(BaseModel):
    section_id: str
    bloc_index: int
    message: str                     # "« 23 % » introuvable dans q1…q5"

# ---------- Bloc 3 : connaissance ----------
class Extrait(BaseModel):
    id: str                          # "x12"
    texte: str
    source: Source
    score: float

class PlanType(BaseModel):
    theme: str
    sections: list[str]

# ---------- Le rapport ----------
class Paragraphe(BaseModel):
    type: Literal["paragraphe"] = "paragraphe"
    texte: str
    citations: list[str] = []        # ["q3", "x12"]
    statut: Literal["brouillon", "a_verifier", "valide"] = "brouillon"

class ChiffreCle(BaseModel):
    type: Literal["chiffre_cle"] = "chiffre_cle"
    valeur: str
    libelle: str
    citation: str                    # obligatoire : un chiffre sans source n'existe pas

class Graphique(BaseModel):
    type: Literal["graphique"] = "graphique"
    spec: SpecGraphique
    legende: str
    fichier: str | None = None       # rempli par creer_graphique, jamais par le LLM

class Tableau(BaseModel):
    type: Literal["tableau"] = "tableau"
    resultat_id: str                 # lu directement dans le Parquet : le LLM ne recopie aucun chiffre
    colonnes: list[str]
    titre: str

class TypstLibre(BaseModel):
    type: Literal["typst_libre"] = "typst_libre"
    code: str
    description: str

Bloc = Annotated[
    Paragraphe | ChiffreCle | Graphique | Tableau | TypstLibre,
    Field(discriminator="type"),
]

class Section(BaseModel):            # ← l'unité que génère le LLM
    id: str
    titre: str
    blocs: list[Bloc]
    verrouillee: bool = False        # validée par le conseiller : on n'y touche plus

class Rapport(BaseModel):
    id: str
    demande: str
    titre: str
    cadrage: Cadrage | None = None
    sections: list[Section] = []
    resultats: dict[str, ResultatSQL] = {}
    extraits: dict[str, Extrait] = {}
```

---

## 6. `contrats/interfaces.py`

```python
from pathlib import Path
from typing import Protocol

import duckdb

from contrats.modeles import (
    Alerte, CodeReferentiel, Extrait, PlanType, Rapport,
    ResultatSQL, Section, SpecGraphique,
)


class ErreurOutil(Exception):
    """Erreur dont le message est renvoyé tel quel au LLM pour qu'il corrige.
    Ex. : « colonne 'effectif' inconnue, colonnes disponibles : effectifs, annee… »"""


class Base(Protocol):                                   # BLOC 1
    def ouvrir_base(self) -> duckdb.DuckDBPyConnection: ...          # lecture seule
    def catalogue_texte(self) -> str: ...                            # markdown pour le prompt
    def chercher_referentiel(
        self, terme: str, type: str | None = None
    ) -> list[CodeReferentiel]: ...


class Analyse(Protocol):                                # BLOC 2
    def requete_sql(self, sql: str, dossier: Path) -> ResultatSQL: ...
    def creer_graphique(self, spec: SpecGraphique, dossier: Path) -> str: ...  # chemin du SVG
    def verifier_chiffres(
        self, section: Section, resultats: dict[str, ResultatSQL]
    ) -> list[Alerte]: ...
    def rendre_pdf(self, rapport: Rapport, dossier: Path) -> bytes: ...


class Connaissance(Protocol):                           # BLOC 3
    def rechercher(
        self, requete: str, k: int = 8, filtres: dict | None = None
    ) -> list[Extrait]: ...
    def gabarits(self, theme: str) -> list[PlanType]: ...
    def lire_pdf(self, contenu: bytes, nom: str) -> str: ...


class Redaction(Protocol):                              # BLOC 4
    def generer(
        self, demande: str, pdfs: list[tuple[str, bytes]] | None = None
    ) -> Rapport: ...
    def reviser_section(
        self, rapport: Rapport, section_id: str, commentaire: str
    ) -> Section: ...
```

---

## 7. Les versions factices (à livrer avec le socle)

Chaque bloc a un `factice.py` qui respecte **exactement** son interface, avec des données en dur. Toutes les données factices sont marquées `FICTIF` pour ne jamais être confondues avec du réel.

| Fichier | Comportement attendu |
|---|---|
| `donnees/factice.py` → `BaseFactice` | DuckDB **en mémoire** avec 3 tables : `emploi_naf_dep(annee, dep_code, dep_libelle, region_code, naf_division, effectifs)` (~30 lignes inventées), `ref_naf(code, libelle)`, `ref_geo(type, code, libelle)`. `catalogue_texte()` décrit ces 3 tables. `chercher_referentiel` cherche par sous-chaîne dans les libellés |
| `analyse/factice.py` → `AnalyseFactice` | `requete_sql` exécute vraiment le SQL sur la base reçue (sans garde-fous), numérote `q1, q2…` selon les fichiers du dossier, écrit le Parquet. `creer_graphique` écrit un SVG rectangle avec le titre. `verifier_chiffres` renvoie `[]`. `rendre_pdf` compile un template Typst minimal (paquet `typst`) qui affiche titres et paragraphes |
| `connaissance/factice.py` → `ConnaissanceFactice` | `rechercher` renvoie 3 extraits en dur. `gabarits` renvoie 1 plan type (« Diagnostic / Poids de la filière / Forces et faiblesses / Recommandations »). `lire_pdf` renvoie `"FICTIF : texte du PDF {nom}"` |
| `agent/factice.py` → `AgentFactice` | `generer` charge `contrats/exemples/rapport_exemple.json`. `reviser_section` renvoie la section avec `[révisé : {commentaire}]` ajouté au premier paragraphe |
| `agent/llm.py` → `ClientLLMFactice` | Renvoie des réponses scriptées étape par étape (cadrage, plan, un SQL, une section), pour tester le workflow **sans GPU** |

**`rapport_exemple.json`** : un rapport complet et réaliste (3 sections, toutes les briques représentées). Il sert de cible au template Typst (bloc 2) et au front, avant que l'agent ne marche.

---

## 8. Assemblage et configuration

**`config.yaml`**
```yaml
modele: gpt-oss:20b                  # ou "factice" pour les tests sans GPU
ollama_url: http://localhost:11434/v1
implementations:
  base: factice                      # factice | reel
  analyse: factice
  connaissance: factice
  agent: reel
dossier_travail: travail/
liberte_typst: stricte               # stricte | large (selon le modèle)
```

**`assemblage.py`**
```python
from pathlib import Path
import yaml

def construire(chemin_config: str = "config.yaml"):
    cfg = yaml.safe_load(Path(chemin_config).read_text())
    impl = cfg["implementations"]

    if impl["base"] == "reel":
        from donnees.reel import BaseReelle as B
    else:
        from donnees.factice import BaseFactice as B
    base = B()

    if impl["analyse"] == "reel":
        from analyse.reel import AnalyseReelle as A
    else:
        from analyse.factice import AnalyseFactice as A
    analyse = A(base)

    if impl["connaissance"] == "reel":
        from connaissance.reel import ConnaissanceReelle as C
    else:
        from connaissance.factice import ConnaissanceFactice as C
    connaissance = C()

    if impl["agent"] == "reel":
        from agent.llm import creer_client
        from agent.workflow import Agent
        redaction = Agent(creer_client(cfg), base, analyse, connaissance, cfg)
    else:
        from agent.factice import AgentFactice
        redaction = AgentFactice()

    return {"base": base, "analyse": analyse,
            "connaissance": connaissance, "redaction": redaction}
```

Les imports sont **à l'intérieur des `if`** : celui qui n'a pas installé Docling peut quand même lancer le projet avec `connaissance: factice`.

---

## 9. Tests

- **`tests/test_contrats.py`** : pour chaque implémentation (factice aujourd'hui, réelle demain), vérifier que les fonctions renvoient bien les types de `contrats/modeles.py`. Vérifier aussi que `rapport_exemple.json` est valide (`Rapport.model_validate_json`).
- **`tests/test_bout_en_bout.py`** : config tout en factice + `modele: factice` → `generer("filière textile Nouvelle-Aquitaine")` → un `Rapport` valide → `rendre_pdf` renvoie des octets qui commencent par `%PDF`.

**Règle :** quand un bloc passe de `factice` à `reel`, ces deux tests doivent toujours passer. La CI les lance à chaque PR (sans GPU).

---

## 10. API (à caler sur le front existant)

⚠️ **À adapter au front avant de coder.** Les endpoints ci-dessous ne sont qu'une proposition.

| Endpoint | Rôle |
|---|---|
| `POST /rapports` | Reçoit texte + PDF (multipart), crée un job, renvoie `{rapport_id}` |
| `GET /rapports/{id}` | Statut (`en_attente`, `cadrage`, `plan`, `requetes`, `redaction`, `verification`, `pret`, `erreur`) + `Rapport` JSON |
| `GET /rapports/{id}/pdf` | Le PDF compilé |
| `GET /rapports/{id}/fichiers/{nom}` | Les images (SVG/PNG) |
| `PATCH /rapports/{id}/sections/{section_id}` | Modification manuelle, verrouillage, ou commentaire → `reviser_section` |

Questions à régler avec le front : format exact des requêtes et des réponses, gestion de l'attente (polling ou réponse directe), envoi des fichiers.

---

## 11. Environnement

**`pyproject.toml`** (extrait)
```toml
[project]
name = "rapports-ia"
requires-python = ">=3.12"
dependencies = ["pydantic>=2", "duckdb", "pandas", "pyarrow", "pyyaml", "typst"]

[project.optional-dependencies]
agent = ["openai", "fastapi", "uvicorn[standard]", "python-multipart", "arq"]
analyse = ["matplotlib"]
connaissance = ["docling", "qdrant-client", "FlagEmbedding"]
dev = ["pytest", "ruff"]
```

Chacun installe ce dont il a besoin, par exemple `uv sync --extra dev --extra agent`.

**`docker-compose.yml`** : `qdrant` + `redis`. Ollama tourne **nativement** sur le PC équipé du GPU, ou est partagé sur le réseau avec `OLLAMA_HOST=0.0.0.0`.

**`.gitignore`** : `travail/`, `data/`, `*.duckdb`, `*.parquet`, `.env`, `.venv/`.

---

## 12. Travail en groupe (Git)

- `main` est **protégée** : on y entre uniquement par une pull request, relue par une autre personne, avec la CI au vert.
- Les branches sont nommées par bloc : `bloc1/import-sirene`, `bloc4/boucle-sql`…
- **On ne modifie jamais le dossier d'un autre bloc.** Un besoin d'interface se traite en issue, puis en PR sur `contrats/` validée à 4.
- `DECISIONS.md` garde une trace d'une ligne par décision importante, avec la date et la raison.

---

## 13. Étapes pour construire le socle (dans l'ordre)

1. [ ] Créer le dépôt : `pyproject.toml`, `uv`, `.gitignore`, `ruff`, la structure de dossiers avec des `__init__.py`
2. [ ] `contrats/modeles.py` et `contrats/interfaces.py` (sections 5 et 6)
3. [ ] `contrats/exemples/rapport_exemple.json`, validé par Pydantic
4. [ ] Les 4 `factice.py` et `ClientLLMFactice` (section 7)
5. [ ] `agent/workflow.py` : le squelette des étapes 1 à 6 qui appelle les interfaces (même naïf)
6. [ ] `assemblage.py` et `config.yaml` (section 8)
7. [ ] `tests/test_contrats.py` et `tests/test_bout_en_bout.py` au vert (section 9)
8. [ ] `api/main.py` : le squelette, branché sur `assemblage.construire()`, à caler sur le front
9. [ ] Un `README.md` par bloc : mission, interface à respecter, définition de « fini », premières tâches
10. [ ] La CI GitHub Actions (`ruff check` + `pytest`), push, protection de `main`, invitation des 3 autres
11. [ ] **Réunion de validation des contrats** (1 à 2 h) : chacun relit les objets qu'il reçoit et produit

---

## 14. Points ouverts

- [ ] Format exact attendu par le front (section 10)
- [ ] Région cible de la démo (données détaillées), en plus de la France entière en agrégé
- [ ] Liste définitive des sources open data à importer (bloc 1)
- [ ] Corpus de rapports de cabinets pour le RAG : lesquels, et sont-ils utilisables ? (bloc 3)
- [ ] Comparaison `gpt-oss:20b` vs `qwen3.6:35b-a3b` sur le jeu d'évaluation
