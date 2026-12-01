from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pathlib import PureWindowsPath
from config import settings
from .storage import file_path
from sqlmodel import select
from uuid import UUID

# Import the required schemas
from .schemas import Document, DocumentPublic, DocumentCreate
from database.db import SessionDep

# Security
from service.security import CurrentUser

router = APIRouter()


def get_owned_document(session: SessionDep, document_id: UUID, user_id: UUID) -> Document:
    """Return the document if it belongs to the user, 404 otherwise."""
    document = session.get(Document, document_id)
    if not document or document.owner_id != user_id:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


# --- Authenticated User Endpoints ---

@router.get("/", response_model=list[DocumentPublic])
def read_documents(session: SessionDep, current_user: CurrentUser):
    """List the current user's documents, most recent first."""
    statement = (
        select(Document)
        .where(Document.owner_id == current_user.id)
        .order_by(Document.created_at.desc())
    )
    return session.exec(statement).all()


@router.post("/", response_model=DocumentPublic, status_code=201)
def create_document(document: DocumentCreate, session: SessionDep, current_user: CurrentUser):
    """Register document metadata, preserving the existing JSON contract."""
    db_document = Document.model_validate(document, update={"owner_id": current_user.id})
    session.add(db_document)
    session.commit()
    session.refresh(db_document)
    return db_document


@router.post("/upload", response_model=DocumentPublic, status_code=201)
def upload_document(file: UploadFile, session: SessionDep, current_user: CurrentUser):
    """Store an uploaded file and its server-measured metadata."""
    name = PureWindowsPath(file.filename or "document").name
    if not name or name in {".", ".."} or len(name) > 255:
        raise HTTPException(status_code=422, detail="Invalid filename")
    document = Document(name=name, owner_id=current_user.id)
    path = file_path(current_user.id, document.id)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as destination:
            while chunk := file.file.read(64 * 1024):
                document.size += len(chunk)
                if document.size > settings.MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="File too large")
                destination.write(chunk)
        session.add(document)
        session.commit()
    except Exception:
        session.rollback()
        path.unlink(missing_ok=True)
        raise
    finally:
        file.file.close()
    session.refresh(document)
    return document


@router.get("/{document_id}/download")
def download_document(document_id: UUID, session: SessionDep, current_user: CurrentUser):
    document = get_owned_document(session, document_id, current_user.id)
    path = file_path(current_user.id, document.id)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Document content not found")
    return FileResponse(path, filename=document.name, media_type="application/octet-stream")


@router.get("/{document_id}", response_model=DocumentPublic)
def read_document(document_id: UUID, session: SessionDep, current_user: CurrentUser):
    """Get one of the current user's documents."""
    return get_owned_document(session, document_id, current_user.id)


@router.delete("/{document_id}")
def delete_document(document_id: UUID, session: SessionDep, current_user: CurrentUser):
    """Delete one of the current user's documents."""
    document = get_owned_document(session, document_id, current_user.id)
    session.delete(document)
    session.commit()
    file_path(current_user.id, document.id).unlink(missing_ok=True)
    return {"ok": True}
