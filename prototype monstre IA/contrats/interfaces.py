"""Signatures promises par chaque bloc.

Tout ce qui traverse une frontière de bloc passe par ces Protocols.
⚠️ Contrat commun : toute modification passe par une PR validée à 4.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Protocol

import duckdb

from contrats.modeles import (
    Alerte,
    CodeReferentiel,
    Extrait,
    PlanType,
    Rapport,
    ResultatSQL,
    Section,
    SpecGraphique,
)


class ErreurOutil(Exception):
    """Erreur dont le message est renvoyé tel quel au LLM pour qu'il corrige.
    Ex. : « colonne 'effectif' inconnue, colonnes disponibles : effectifs, annee… »"""


class Base(Protocol):  # BLOC 1
    def ouvrir_base(self) -> duckdb.DuckDBPyConnection: ...  # lecture seule
    def catalogue_texte(self) -> str: ...  # markdown pour le prompt
    def chercher_referentiel(
        self, terme: str, type: str | None = None
    ) -> list[CodeReferentiel]: ...


class Analyse(Protocol):  # BLOC 2
    def requete_sql(self, sql: str, dossier: Path) -> ResultatSQL: ...
    def creer_graphique(self, spec: SpecGraphique, dossier: Path) -> str: ...  # chemin du SVG
    def verifier_chiffres(
        self, section: Section, resultats: dict[str, ResultatSQL]
    ) -> list[Alerte]: ...
    def rendre_pdf(self, rapport: Rapport, dossier: Path) -> bytes: ...


class Connaissance(Protocol):  # BLOC 3
    def rechercher(
        self, requete: str, k: int = 8, filtres: dict | None = None
    ) -> list[Extrait]: ...
    def gabarits(self, theme: str) -> list[PlanType]: ...
    def lire_pdf(self, contenu: bytes, nom: str) -> str: ...


class Redaction(Protocol):  # BLOC 4
    def generer(
        self,
        demande: str,
        pdfs: list[tuple[str, bytes]] | None = None,
        progression: Callable[[str], None] | None = None,  # proposé : cf. DECISIONS.md
    ) -> Rapport: ...
    def reviser_section(self, rapport: Rapport, section_id: str, commentaire: str) -> Section: ...
