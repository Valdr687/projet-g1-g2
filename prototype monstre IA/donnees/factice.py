"""BaseFactice : mini-base DuckDB en mémoire. Toutes les données sont FICTIVES."""

import unicodedata

import duckdb

from contrats.modeles import CodeReferentiel

_REF_NAF = [
    ("13", "Fabrication de textiles"),
    ("14", "Industrie de l'habillement"),
    ("15", "Industrie du cuir et de la chaussure"),
    ("24", "Métallurgie"),
    ("29", "Industrie automobile"),
]

_REF_GEO = [
    ("region", "75", "Nouvelle-Aquitaine"),
    ("region", "84", "Auvergne-Rhône-Alpes"),
    ("departement", "33", "Gironde"),
    ("departement", "64", "Pyrénées-Atlantiques"),
    ("departement", "87", "Haute-Vienne"),
    ("departement", "69", "Rhône"),
    ("commune", "33063", "Bordeaux"),
    ("commune", "87085", "Limoges"),
]

# (dep_code, dep_libelle, region_code) × naf_division → effectif de départ en 2019
_DEPARTEMENTS = [
    ("33", "Gironde", "75"),
    ("64", "Pyrénées-Atlantiques", "75"),
    ("87", "Haute-Vienne", "75"),
]
_EFFECTIFS_2019 = {
    ("33", "13"): 300,
    ("33", "14"): 350,
    ("64", "13"): 180,
    ("64", "14"): 230,
    ("87", "13"): 420,
    ("87", "14"): 540,
}
_ANNEES = range(2019, 2024)


def _sans_accents(texte: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texte)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()


def _lignes_emploi() -> list[tuple]:
    """30 lignes inventées : 3 départements × 2 divisions NAF × 5 années."""
    lignes = []
    for dep_code, dep_libelle, region_code in _DEPARTEMENTS:
        for naf in ("13", "14"):
            depart = _EFFECTIFS_2019[(dep_code, naf)]
            for i, annee in enumerate(_ANNEES):
                lignes.append((annee, dep_code, dep_libelle, region_code, naf, depart + 5 * i))
    return lignes


class BaseFactice:
    """Implémente `contrats.interfaces.Base` avec une base en mémoire."""

    def __init__(self) -> None:
        self._con = duckdb.connect(":memory:")
        self._con.execute(
            "CREATE TABLE emploi_naf_dep (annee INTEGER, dep_code VARCHAR, dep_libelle VARCHAR, "
            "region_code VARCHAR, naf_division VARCHAR, effectifs INTEGER)"
        )
        self._con.executemany(
            "INSERT INTO emploi_naf_dep VALUES (?, ?, ?, ?, ?, ?)", _lignes_emploi()
        )
        self._con.execute("CREATE TABLE ref_naf (code VARCHAR, libelle VARCHAR)")
        self._con.executemany("INSERT INTO ref_naf VALUES (?, ?)", _REF_NAF)
        self._con.execute("CREATE TABLE ref_geo (type VARCHAR, code VARCHAR, libelle VARCHAR)")
        self._con.executemany("INSERT INTO ref_geo VALUES (?, ?, ?)", _REF_GEO)

    def ouvrir_base(self) -> duckdb.DuckDBPyConnection:
        # Une base en mémoire ne peut pas être ouverte en lecture seule : on renvoie un curseur
        # sur la même base. La version réelle ouvrira base.duckdb avec read_only=True.
        return self._con.cursor()

    def catalogue_texte(self) -> str:
        return """\
# Catalogue des données (FICTIF)

## `emploi_naf_dep` — effectifs salariés par division NAF et département
| colonne | type | description |
|---|---|---|
| annee | INTEGER | année (2019 à 2023) |
| dep_code | VARCHAR | code département ("33", "87"…) |
| dep_libelle | VARCHAR | nom du département |
| region_code | VARCHAR | code région ("75" = Nouvelle-Aquitaine) |
| naf_division | VARCHAR | division NAF sur 2 caractères ("13", "14"…) |
| effectifs | INTEGER | nombre de salariés au 31/12 |

Piège : les codes sont des chaînes (`'13'`, pas `13`).

## `ref_naf` — nomenclature NAF (divisions)
| colonne | type | description |
|---|---|---|
| code | VARCHAR | code de la division |
| libelle | VARCHAR | libellé |

## `ref_geo` — référentiel géographique
| colonne | type | description |
|---|---|---|
| type | VARCHAR | "region", "departement" ou "commune" |
| code | VARCHAR | code officiel |
| libelle | VARCHAR | nom |
"""

    def chercher_referentiel(self, terme: str, type: str | None = None) -> list[CodeReferentiel]:
        cherche = _sans_accents(terme.strip())
        candidats = [("naf", c, lib) for c, lib in _REF_NAF] + list(_REF_GEO)
        return [
            CodeReferentiel(type=t, code=code, libelle=lib)
            for t, code, lib in candidats
            if (type is None or t == type) and (cherche in _sans_accents(lib) or cherche == code)
        ]
