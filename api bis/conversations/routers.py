import json
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select
from uuid import UUID

# Import the required schemas
from .schemas import (
    DEFAULT_CONVERSATION_NAME,
    Conversation,
    ConversationPublic,
    ConversationPublicWithMessages,
    ConversationCreate,
    ConversationUpdate,
    Message,
    MessageCreate,
    MessageExchange,
    MessageType,
    _utcnow,
)
from documents.schemas import Document
from config import settings
from database.db import SessionDep, engine

# Security
from service.security import CurrentUser

# Search pipeline and quotas
from service import quota as quota_service
from service.ai import SearchUnavailableError, run_pipeline

router = APIRouter()


def get_owned_conversation(session: Session, conversation_id: UUID, user_id: UUID) -> Conversation:
    """Return the conversation if it belongs to the user, 404 otherwise."""
    conversation = session.get(Conversation, conversation_id)
    if not conversation or conversation.user_id != user_id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


def add_user_message(
    session: Session,
    conversation: Conversation,
    payload: MessageCreate,
    user_id: UUID,
) -> Message:
    """Check the quota and the attachments, then store the user's message."""
    quota_service.ensure_quota_available(session, user_id)

    attachments = []
    for document_id in dict.fromkeys(payload.attachments_ids):
        document = session.get(Document, document_id)
        if not document or document.owner_id != user_id:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found")
        attachments.append(document)

    message = Message(
        conversation_id=conversation.id,
        type=MessageType.sent,
        content=payload.content,
        attachments=attachments,
    )
    # The first question gives its name to a conversation left unnamed
    if conversation.name == DEFAULT_CONVERSATION_NAME and not conversation.messages:
        conversation.name = payload.content[:80]
    conversation.updated_at = _utcnow()
    session.add(message)
    session.add(conversation)
    session.commit()
    session.refresh(message)
    return message


def add_system_reply(session: Session, conversation_id: UUID, user_id: UUID, report: dict) -> Message:
    """Store the answer of the pipeline and count it against the user's quota."""
    reply = Message(
        conversation_id=conversation_id,
        type=MessageType.received,
        content=report["synthese"],
        report=report,
    )
    session.add(reply)
    conversation = session.get(Conversation, conversation_id)
    if conversation:
        conversation.updated_at = _utcnow()
        session.add(conversation)
    session.commit()
    session.refresh(reply)
    quota_service.record_usage(session, user_id)
    return reply


def format_sse(event: str, data: dict) -> str:
    """Format a Server-Sent Event."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


# --- Conversation Endpoints ---

@router.get("/", response_model=list[ConversationPublic])
def read_conversations(session: SessionDep, current_user: CurrentUser):
    """List the current user's conversations, most recently active first."""
    statement = (
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
    )
    return session.exec(statement).all()


@router.post("/", response_model=ConversationPublic, status_code=201)
def create_conversation(
    conversation: ConversationCreate,
    session: SessionDep,
    current_user: CurrentUser,
):
    """Create an empty conversation."""
    db_conversation = Conversation.model_validate(
        conversation, update={"user_id": current_user.id}
    )
    session.add(db_conversation)
    session.commit()
    session.refresh(db_conversation)
    return db_conversation


@router.get("/{conversation_id}", response_model=ConversationPublicWithMessages)
def read_conversation(conversation_id: UUID, session: SessionDep, current_user: CurrentUser):
    """Get a conversation and all its messages."""
    return get_owned_conversation(session, conversation_id, current_user.id)


@router.patch("/{conversation_id}", response_model=ConversationPublic)
def update_conversation(
    conversation_id: UUID,
    conversation: ConversationUpdate,
    session: SessionDep,
    current_user: CurrentUser,
):
    """Rename a conversation."""
    conversation_db = get_owned_conversation(session, conversation_id, current_user.id)
    conversation_db.name = conversation.name
    session.add(conversation_db)
    session.commit()
    session.refresh(conversation_db)
    return conversation_db


@router.delete("/{conversation_id}")
def delete_conversation(conversation_id: UUID, session: SessionDep, current_user: CurrentUser):
    """Delete a conversation and its messages."""
    conversation = get_owned_conversation(session, conversation_id, current_user.id)
    session.delete(conversation)
    session.commit()
    return {"ok": True}


# --- Message Endpoints ---

@router.post("/{conversation_id}/messages", response_model=MessageExchange, status_code=201)
async def send_message(
    conversation_id: UUID,
    payload: MessageCreate,
    session: SessionDep,
    current_user: CurrentUser,
):
    """Send a message and wait for the complete answer of the search pipeline."""
    conversation = get_owned_conversation(session, conversation_id, current_user.id)
    user_message = add_user_message(session, conversation, payload, current_user.id)

    report = None
    try:
        async for event, data in run_pipeline(payload.content):
            if event == "rapport":
                report = data
    except SearchUnavailableError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error))
    if report is None:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Search returned no report")

    reply = add_system_reply(session, conversation.id, current_user.id, report)
    return MessageExchange(sent=user_message, received=reply)


@router.post("/{conversation_id}/messages/stream")
async def send_message_stream(
    conversation_id: UUID,
    payload: MessageCreate,
    session: SessionDep,
    current_user: CurrentUser,
):
    """Send a message and follow the search pipeline step by step (Server-Sent Events).

    Events: `connexion`, `etape` (x5), `prompt_rag`, then `rapport` with the final report
    and the ids of the stored messages, or `erreur` if the pipeline fails.
    """
    conversation = get_owned_conversation(session, conversation_id, current_user.id)
    user_message = add_user_message(session, conversation, payload, current_user.id)
    user_id = current_user.id
    user_message_id = user_message.id
    query = payload.content

    async def event_stream():
        try:
            async for event, data in run_pipeline(query, step_delay=settings.DEMO_STEP_DELAY):
                if event == "rapport":
                    # The request session may be closed once streaming has started
                    with Session(engine) as stream_session:
                        reply = add_system_reply(stream_session, conversation_id, user_id, data)
                        data = {
                            **data,
                            "conversation_id": str(conversation_id),
                            "sent_message_id": str(user_message_id),
                            "message_id": str(reply.id),
                        }
                yield format_sse(event, data)
        except SearchUnavailableError as error:
            yield format_sse("erreur", {"message": str(error)})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
