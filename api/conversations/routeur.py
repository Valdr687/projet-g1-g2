from datetime import datetime, timezone
from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException, status

from .schemas import (
    Conversation,
    ConversationCreate,
    Message,
    MessageCreate,
    TypeMessage,
)

router = APIRouter(prefix="/conversations", tags=["Conversations"])

# Données simulées en mémoire pour tester immédiatement
SAMPLE_ID = UUID("e8b1b228-7695-43ea-bb8b-944a10df4321")

MOCK_CONVERSATIONS: dict[UUID, Conversation] = {
    SAMPLE_ID: Conversation(
        id=SAMPLE_ID,
        name="Recherche cabinets d'avocats à Lille",
        created_at=datetime.now(timezone.utc),
        messages=[
            Message(
                type=TypeMessage.sent,
                content="Quels sont les cabinets d'avocats en droit des affaires à Lille ?",
            ),
            Message(
                type=TypeMessage.received,
                content="Voici 5 cabinets identifiés dans la métropole lilloise correspondant à vos critères...",
            ),
        ],
    )
}


@router.get("", response_model=list[Conversation], include_in_schema=False)
@router.get("/", response_model=list[Conversation])
async def list_conversations():
    """Récupère l'historique complet des conversations."""
    return list(MOCK_CONVERSATIONS.values())


@router.post("", response_model=Conversation, status_code=status.HTTP_201_CREATED, include_in_schema=False)
@router.post("/", response_model=Conversation, status_code=status.HTTP_201_CREATED)
async def create_conversation(payload: ConversationCreate):
    """Crée une nouvelle session de conversation vide."""
    new_conversation = Conversation(name=payload.name)
    MOCK_CONVERSATIONS[new_conversation.id] = new_conversation
    return new_conversation


@router.get("/{conversation_id}", response_model=Conversation)
async def get_conversation(conversation_id: UUID):
    """Récupère une conversation spécifique et tous ses messages par son identifiant."""
    conversation = MOCK_CONVERSATIONS.get(conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation {conversation_id} introuvable",
        )
    return conversation


@router.post(
    "/{conversation_id}/messages",
    response_model=Message,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(conversation_id: UUID, payload: MessageCreate):
    """Envoie un nouveau message dans une conversation existante."""
    conversation = MOCK_CONVERSATIONS.get(conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation {conversation_id} introuvable",
        )

    # 1. Ajout du message de l'utilisateur
    user_message = Message(
        type=TypeMessage.sent,
        content=payload.content,
    )
    conversation.messages.append(user_message)

    # TODO: Ici viendra l'appel au modèle d'IA ou à la recherche hybride (RAG)
    # 2. Simulation de la réponse automatique du système
    bot_reply = Message(
        type=TypeMessage.received,
        content=f"Analyse en cours pour votre demande : '{payload.content}'...",
    )
    conversation.messages.append(bot_reply)

    return user_message


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: UUID):
    """Supprime une conversation de l'historique."""
    if conversation_id not in MOCK_CONVERSATIONS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation {conversation_id} introuvable",
        )
    del MOCK_CONVERSATIONS[conversation_id]
    return None