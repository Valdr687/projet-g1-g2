"""API FastAPI. ⚠️ Endpoints PROPOSÉS : à caler sur le front existant (SOCLE §10).

Lancer : uv run uvicorn api.main:app --reload
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from api.jobs import FileJobs, Job
from assemblage import construire
from contrats.modeles import Rapport, Section


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.composants = construire(os.environ.get("RAPPORTS_CONFIG", "config.yaml"))
    app.state.jobs = FileJobs()
    yield
    app.state.jobs.fermer()


app = FastAPI(title="Rapports IA", lifespan=lifespan)
app.add_middleware(  # à restreindre à l'URL du front
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


class ModificationSection(BaseModel):
    section: Section | None = None  # modification manuelle (remplace la section)
    verrouillee: bool | None = None  # verrouillage / déverrouillage
    commentaire: str | None = None  # → reviser_section (LLM)


def _job(request: Request, rapport_id: str) -> Job:
    job = request.app.state.jobs.obtenir(rapport_id)
    if job is None:
        raise HTTPException(404, "rapport inconnu")
    return job


def _rapport_pret(request: Request, rapport_id: str) -> tuple[Job, Rapport]:
    job = _job(request, rapport_id)
    if job.statut != "pret" or job.rapport is None:
        raise HTTPException(409, f"rapport pas prêt (statut : {job.statut})")
    return job, job.rapport


def _dossier(request: Request, rapport: Rapport) -> Path:
    return Path(request.app.state.composants["config"]["dossier_travail"]) / rapport.id


@app.get("/sante")
def sante(request: Request) -> dict:
    impl = request.app.state.composants["config"]["implementations"]
    return {
        "ok": True,
        "implementations": impl,
        "modele": request.app.state.composants["config"]["modele"],
    }


@app.post("/rapports")
async def creer_rapport(
    request: Request,
    demande: str = Form(...),
    fichiers: list[UploadFile] = File(default=[]),
) -> dict:
    pdfs = [(f.filename or "document.pdf", await f.read()) for f in fichiers]
    redaction = request.app.state.composants["redaction"]
    job = request.app.state.jobs.soumettre(
        lambda progression: redaction.generer(demande, pdfs or None, progression=progression)
    )
    return {"rapport_id": job.id}


@app.get("/rapports/{rapport_id}")
def lire_rapport(request: Request, rapport_id: str) -> dict:
    job = _job(request, rapport_id)
    return {
        "rapport_id": job.id,
        "statut": job.statut,
        "erreur": job.erreur,
        "rapport": job.rapport.model_dump(mode="json") if job.rapport else None,
    }


@app.get("/rapports/{rapport_id}/pdf")
def lire_pdf(request: Request, rapport_id: str) -> Response:
    _, rapport = _rapport_pret(request, rapport_id)
    pdf = request.app.state.composants["analyse"].rendre_pdf(rapport, _dossier(request, rapport))
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{rapport.id}.pdf"'},
    )


@app.get("/rapports/{rapport_id}/fichiers/{nom}")
def lire_fichier(request: Request, rapport_id: str, nom: str) -> FileResponse:
    _, rapport = _rapport_pret(request, rapport_id)
    if Path(nom).name != nom or nom.startswith("."):
        raise HTTPException(400, "nom de fichier invalide")
    chemin = _dossier(request, rapport) / nom
    if not chemin.is_file():
        raise HTTPException(404, "fichier introuvable")
    return FileResponse(chemin)


@app.patch("/rapports/{rapport_id}/sections/{section_id}")
def modifier_section(
    request: Request, rapport_id: str, section_id: str, modif: ModificationSection
) -> dict:
    job, rapport = _rapport_pret(request, rapport_id)
    index = next((i for i, s in enumerate(rapport.sections) if s.id == section_id), None)
    if index is None:
        raise HTTPException(404, "section inconnue")

    section = rapport.sections[index]
    if modif.section is not None:
        section = modif.section.model_copy(update={"id": section_id})
    if modif.commentaire:
        if section.verrouillee:
            raise HTTPException(409, "section verrouillée")
        redaction = request.app.state.composants["redaction"]
        section = request.app.state.jobs.executer_sur_gpu(
            lambda: redaction.reviser_section(rapport, section_id, modif.commentaire)
        )
    if modif.verrouillee is not None:
        section = section.model_copy(update={"verrouillee": modif.verrouillee})

    with job.verrou:
        rapport.sections[index] = section
    return section.model_dump(mode="json")
