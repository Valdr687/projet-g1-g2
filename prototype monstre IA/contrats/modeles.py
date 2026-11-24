"""Modèles Pydantic partagés par les 4 blocs.

⚠️ Contrat commun : toute modification passe par une PR validée à 4 (voir DECISIONS.md).
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field


# ---------- Traçabilité ----------
class Source(BaseModel):
    type: Literal["sql", "rapport_cabinet", "pdf_utilisateur"]
    libelle: str  # "INSEE – emploi NAF × dép." / "Rapport X 2025"
    url: str | None = None
    page: int | None = None
    millesime: str | None = None


# ---------- Bloc 1 : référentiels ----------
class CodeReferentiel(BaseModel):
    type: Literal["naf", "region", "departement", "commune"]
    code: str
    libelle: str


class Cadrage(BaseModel):  # produit à l'étape 1
    secteurs: list[CodeReferentiel]
    territoires: list[CodeReferentiel]
    periode: tuple[int, int]  # (2015, 2024)


# ---------- Bloc 2 : analyse ----------
class ResultatSQL(BaseModel):
    id: str  # "q3"
    sql: str
    colonnes: list[str]
    lignes: list[list]  # 50 max : ce que voit le LLM
    nb_lignes_total: int
    tronque: bool
    sources: list[Source]
    chemin_parquet: str  # résultat complet, pour graphiques et tableaux


class SpecGraphique(BaseModel):
    type: Literal["barres", "courbe", "camembert", "carte"]
    resultat_id: str
    x: str
    y: list[str]
    titre: str


class Alerte(BaseModel):
    section_id: str
    bloc_index: int
    message: str  # "« 23 % » introuvable dans q1…q5"


# ---------- Bloc 3 : connaissance ----------
class Extrait(BaseModel):
    id: str  # "x12"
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
    citations: list[str] = []  # ["q3", "x12"]
    statut: Literal["brouillon", "a_verifier", "valide"] = "brouillon"


class ChiffreCle(BaseModel):
    type: Literal["chiffre_cle"] = "chiffre_cle"
    valeur: str
    libelle: str
    citation: str  # obligatoire : un chiffre sans source n'existe pas


class Graphique(BaseModel):
    type: Literal["graphique"] = "graphique"
    spec: SpecGraphique
    legende: str
    fichier: str | None = None  # rempli par creer_graphique, jamais par le LLM


class Tableau(BaseModel):
    type: Literal["tableau"] = "tableau"
    resultat_id: str  # lu directement dans le Parquet : le LLM ne recopie aucun chiffre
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


class Section(BaseModel):  # ← l'unité que génère le LLM
    id: str
    titre: str
    blocs: list[Bloc]
    verrouillee: bool = False  # validée par le conseiller : on n'y touche plus


class Rapport(BaseModel):
    id: str
    demande: str
    titre: str
    cadrage: Cadrage | None = None
    sections: list[Section] = []
    resultats: dict[str, ResultatSQL] = {}
    extraits: dict[str, Extrait] = {}
