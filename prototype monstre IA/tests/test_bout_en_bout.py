"""Toute la chaîne en factice : demande → Rapport → PDF."""

import time
from pathlib import Path

import pytest
import yaml

from assemblage import construire
from contrats.modeles import Graphique, Rapport


def test_chaine_complete_factice(config_factice):
    c = construire(config_factice)
    etapes: list[str] = []
    rapport = c["redaction"].generer(
        "filière textile Nouvelle-Aquitaine",
        [("note.pdf", b"%PDF-1.4 fictif")],
        progression=etapes.append,
    )

    rapport = Rapport.model_validate_json(rapport.model_dump_json())  # aller-retour JSON
    assert etapes == ["cadrage", "plan", "requetes", "redaction", "verification"]
    assert {t.code for t in rapport.cadrage.territoires} == {"75"}
    assert {s.code for s in rapport.cadrage.secteurs} == {"13", "14"}
    assert set(rapport.resultats) == {"q1", "q2"}
    assert [s.id for s in rapport.sections] == ["s1", "s2"]

    dossier = Path(config_factice["dossier_travail"]) / rapport.id
    graphiques = [b for s in rapport.sections for b in s.blocs if isinstance(b, Graphique)]
    assert graphiques and all((dossier / g.fichier).is_file() for g in graphiques)

    pdf = c["analyse"].rendre_pdf(rapport, dossier)
    assert pdf.startswith(b"%PDF")
    assert (dossier / "rapport.pdf").is_file()


def test_boucle_correction_sql(config_factice):
    """Un SQL faux est corrigé au 2e essai grâce au message d'ErreurOutil."""
    from agent.llm import REPONSES_FACTICES

    c = construire(config_factice)
    agent = c["redaction"]
    bon = REPONSES_FACTICES["requetes"]
    reponses = iter(['{"sql": "SELECT effectif FROM nulle_part"}', bon] * 10)
    completer = agent.llm.completer
    agent.llm.completer = lambda m, schema=None, etape=None: (
        next(reponses) if etape == "requetes" else completer(m, schema, etape)
    )
    rapport = agent.generer("filière textile")
    assert set(rapport.resultats) == {"q1", "q2"}


@pytest.fixture
def client_api(config_factice, tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    chemin = tmp_path / "config.yaml"
    chemin.write_text(yaml.safe_dump(config_factice), encoding="utf-8")
    monkeypatch.setenv("RAPPORTS_CONFIG", str(chemin))
    from api.main import app

    with TestClient(app) as client:
        yield client


def _attendre(client, rapport_id: str) -> dict:
    for _ in range(100):
        etat = client.get(f"/rapports/{rapport_id}").json()
        if etat["statut"] in ("pret", "erreur"):
            return etat
        time.sleep(0.05)
    raise AssertionError("génération trop longue")


def test_api(client_api):
    r = client_api.post(
        "/rapports",
        data={"demande": "filière textile Nouvelle-Aquitaine"},
        files=[("fichiers", ("note.pdf", b"%PDF-1.4", "application/pdf"))],
    )
    rapport_id = r.json()["rapport_id"]
    etat = _attendre(client_api, rapport_id)
    assert etat["statut"] == "pret", etat["erreur"]

    pdf = client_api.get(f"/rapports/{rapport_id}/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    fichier = etat["rapport"]["sections"][0]["blocs"][2]["fichier"]
    assert client_api.get(f"/rapports/{rapport_id}/fichiers/{fichier}").status_code == 200

    url = f"/rapports/{rapport_id}/sections/s1"
    revisee = client_api.patch(url, json={"commentaire": "plus court"}).json()
    assert "révisée" in revisee["blocs"][0]["texte"]
    assert client_api.patch(url, json={"verrouillee": True}).json()["verrouillee"] is True
    assert client_api.patch(url, json={"commentaire": "encore"}).status_code == 409
