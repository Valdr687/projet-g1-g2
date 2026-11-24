"""Chaque implémentation (factice aujourd'hui, réelle demain) renvoie les types des contrats.

Les implémentations réelles encore vides (NotImplementedError) sont ignorées ; dès qu'un
bloc écrit la sienne, elle est testée automatiquement.
"""

import importlib
from pathlib import Path

import duckdb
import pytest

from contrats.interfaces import ErreurOutil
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

EXEMPLE = Path(__file__).resolve().parents[1] / "contrats" / "exemples" / "rapport_exemple.json"


def _instancier(module: str, classe: str, *args):
    cls = getattr(importlib.import_module(module), classe)
    try:
        return cls(*args)
    except NotImplementedError as e:
        pytest.skip(f"{classe} : {e}")


@pytest.fixture(params=["donnees.factice:BaseFactice", "donnees.reel:BaseReelle"])
def base(request):
    return _instancier(*request.param.split(":"))


@pytest.fixture(params=["analyse.factice:AnalyseFactice", "analyse.reel:AnalyseReelle"])
def analyse(request):
    from donnees.factice import BaseFactice

    return _instancier(*request.param.split(":"), BaseFactice())


@pytest.fixture(
    params=["connaissance.factice:ConnaissanceFactice", "connaissance.reel:ConnaissanceReelle"]
)
def connaissance(request):
    return _instancier(*request.param.split(":"))


@pytest.fixture
def rapport() -> Rapport:
    return Rapport.model_validate_json(EXEMPLE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- rapport_exemple.json
def test_rapport_exemple_valide(rapport):
    assert len(rapport.sections) == 3
    types = {b.type for s in rapport.sections for b in s.blocs}
    assert types == {"paragraphe", "chiffre_cle", "graphique", "tableau", "typst_libre"}


def test_rapport_exemple_citations_connues(rapport):
    connus = set(rapport.resultats) | set(rapport.extraits)
    for s in rapport.sections:
        for b in s.blocs:
            cites = getattr(b, "citations", []) + ([b.citation] if hasattr(b, "citation") else [])
            assert set(cites) <= connus, (s.id, cites)


# ---------------------------------------------------------------- Bloc 1
def test_base(base):
    con = base.ouvrir_base()
    assert isinstance(con, duckdb.DuckDBPyConnection)
    assert isinstance(base.catalogue_texte(), str) and base.catalogue_texte()
    codes = base.chercher_referentiel("textile")
    assert codes and all(isinstance(c, CodeReferentiel) for c in codes)
    assert all(c.type == "region" for c in base.chercher_referentiel("aquitaine", "region"))


# ---------------------------------------------------------------- Bloc 2
def test_analyse_requete_sql(analyse, tmp_path):
    r1 = analyse.requete_sql("SELECT 1 AS un", tmp_path)
    r2 = analyse.requete_sql("SELECT 2 AS deux", tmp_path)
    assert isinstance(r1, ResultatSQL) and (r1.id, r2.id) == ("q1", "q2")
    assert Path(r1.chemin_parquet).is_file()
    assert r1.colonnes == ["un"] and r1.lignes == [[1]] and not r1.tronque


def test_analyse_erreur_sql(analyse, tmp_path):
    with pytest.raises(ErreurOutil):
        analyse.requete_sql("SELECT colonne_inexistante FROM table_inexistante", tmp_path)


def test_analyse_graphique_et_verification(analyse, rapport, tmp_path):
    spec = SpecGraphique(type="barres", resultat_id="q1", x="annee", y=["effectifs"], titre="T")
    analyse.requete_sql("SELECT 2023 AS annee, 10 AS effectifs", tmp_path)
    chemin = analyse.creer_graphique(spec, tmp_path)
    assert isinstance(chemin, str) and Path(chemin).is_file()
    alertes = analyse.verifier_chiffres(rapport.sections[0], rapport.resultats)
    assert all(isinstance(a, Alerte) for a in alertes)


def test_analyse_rendre_pdf(analyse, rapport, tmp_path):
    pdf = analyse.rendre_pdf(rapport, tmp_path)
    assert isinstance(pdf, bytes) and pdf.startswith(b"%PDF")


# ---------------------------------------------------------------- Bloc 3
def test_connaissance(connaissance):
    extraits = connaissance.rechercher("textile", k=2)
    assert 0 < len(extraits) <= 2 and all(isinstance(e, Extrait) for e in extraits)
    assert all(isinstance(p, PlanType) for p in connaissance.gabarits("textile"))
    assert isinstance(connaissance.lire_pdf(b"%PDF-1.4", "a.pdf"), str)


# ---------------------------------------------------------------- Bloc 4
@pytest.mark.parametrize("agent", ["factice", "reel"])
def test_redaction(agent, config_factice, rapport):
    from assemblage import construire

    config_factice["implementations"]["agent"] = agent
    redaction = construire(config_factice)["redaction"]
    produit = redaction.generer("filière textile Nouvelle-Aquitaine")
    assert isinstance(produit, Rapport) and produit.sections
    section = redaction.reviser_section(produit, produit.sections[0].id, "plus court")
    assert isinstance(section, Section) and section.id == produit.sections[0].id
