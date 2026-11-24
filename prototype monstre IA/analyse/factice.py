"""AnalyseFactice : exécute vraiment le SQL (sans garde-fous), rend un PDF minimal."""

import html
import json
import re
from pathlib import Path

import duckdb
import typst

from contrats.interfaces import Base, ErreurOutil
from contrats.modeles import Alerte, Rapport, ResultatSQL, Section, Source, SpecGraphique

MAX_LIGNES_LLM = 50
_TEMPLATE_FACTICE = Path(__file__).parent / "rendu" / "template_factice.typ"


def _prochain_numero(dossier: Path, prefixe: str, extension: str) -> int:
    motif = re.compile(rf"^{prefixe}(\d+)\.{extension}$")
    numeros = [
        int(m.group(1))
        for f in dossier.glob(f"{prefixe}*.{extension}")
        if (m := motif.match(f.name))
    ]
    return max(numeros, default=0) + 1


class AnalyseFactice:
    """Implémente `contrats.interfaces.Analyse`."""

    def __init__(self, base: Base) -> None:
        self.base = base

    def requete_sql(self, sql: str, dossier: Path) -> ResultatSQL:
        dossier = Path(dossier)
        dossier.mkdir(parents=True, exist_ok=True)
        try:
            df = self.base.ouvrir_base().execute(sql).df()
        except duckdb.Error as e:
            raise ErreurOutil(f"Erreur SQL : {e}") from e

        resultat_id = f"q{_prochain_numero(dossier, 'q', 'parquet')}"
        chemin = dossier / f"{resultat_id}.parquet"
        df.to_parquet(chemin, index=False)
        apercu = df.head(MAX_LIGNES_LLM)
        lignes = json.loads(apercu.to_json(orient="values", date_format="iso", force_ascii=False))
        return ResultatSQL(
            id=resultat_id,
            sql=sql,
            colonnes=[str(c) for c in df.columns],
            lignes=lignes,
            nb_lignes_total=len(df),
            tronque=len(df) > MAX_LIGNES_LLM,
            sources=[
                Source(type="sql", libelle="FICTIF – emploi NAF × département", millesime="2023")
            ],
            chemin_parquet=str(chemin),
        )

    def creer_graphique(self, spec: SpecGraphique, dossier: Path) -> str:
        dossier = Path(dossier)
        dossier.mkdir(parents=True, exist_ok=True)
        chemin = dossier / f"graphique_{_prochain_numero(dossier, 'graphique_', 'svg')}.svg"
        titre = html.escape(f"FICTIF – {spec.titre} ({spec.type}, {spec.resultat_id})")
        chemin.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="300">'
            '<rect x="1" y="1" width="598" height="298" fill="#eef" stroke="#447"/>'
            f'<text x="300" y="150" text-anchor="middle" font-size="16">{titre}</text></svg>',
            encoding="utf-8",
        )
        return str(chemin)

    def verifier_chiffres(
        self, section: Section, resultats: dict[str, ResultatSQL]
    ) -> list[Alerte]:
        return []

    def rendre_pdf(self, rapport: Rapport, dossier: Path) -> bytes:
        dossier = Path(dossier)
        dossier.mkdir(parents=True, exist_ok=True)
        (dossier / "rapport.json").write_text(rapport.model_dump_json(indent=2), encoding="utf-8")
        source = dossier / "_rendu_factice.typ"
        source.write_text(_TEMPLATE_FACTICE.read_text(encoding="utf-8"), encoding="utf-8")
        pdf = typst.compile(str(source), root=str(dossier), format="pdf")
        (dossier / "rapport.pdf").write_bytes(pdf)
        return pdf
