from fastapi import APIRouter, HTTPException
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
    """Register a document's metadata for the current user."""
    db_document = Document.model_validate(document, update={"owner_id": current_user.id})
    session.add(db_document)
    session.commit()
    session.refresh(db_document)
    return db_document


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
    return {"ok": True}
