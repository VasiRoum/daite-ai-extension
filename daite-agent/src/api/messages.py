"""Messages API endpoints for chat functionality."""

import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db_session
from src.models.conversation import Conversation
from src.models.message import Message
from src.models.profile import Profile
from src.services.gpt_chat import get_gpt_chat_service
from src.validators import InputValidator, ValidationError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/messages", tags=["Messages"])


# Request/Response Models
class SendMessageRequest(BaseModel):
    """Request model for sending a message."""

    conversation_id: str = Field(..., description="ID of conversation")
    sender_id: str = Field(..., description="ID of message sender")
    content: str = Field(..., min_length=1, max_length=5000, description="Message content")


class MessageResponse(BaseModel):
    """Message response model."""

    id: str
    conversation_id: str
    sender_id: str
    content: str
    sent_at: str


class SendMessageResponse(BaseModel):
    """Response model for sending a message."""

    user_message: MessageResponse
    ai_response: MessageResponse | None = None


@router.post("/send", response_model=SendMessageResponse)
async def send_message(
    request: SendMessageRequest,
    session: AsyncSession = Depends(get_db_session),
) -> SendMessageResponse:
    """
    Send a message in a conversation and get AI response.

    1. Validates and saves user message
    2. Fetches conversation history
    3. Generates GPT-5 response
    4. Saves AI response
    5. Returns both messages
    """
    # Validate inputs
    try:
        validated_conversation_id = InputValidator.validate_conversation_id(
            request.conversation_id
        )
        validated_sender_id = InputValidator.validate_user_id(request.sender_id)
        validated_content = request.content.strip()

        if not validated_content:
            raise ValidationError("Message content cannot be empty")

    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "VALIDATION_ERROR", "message": str(e)},
        )

    # Fetch conversation
    conv_stmt = select(Conversation).where(Conversation.id == validated_conversation_id)
    conv_result = await session.execute(conv_stmt)
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "CONVERSATION_NOT_FOUND", "message": "Conversation not found"},
        )

    # Determine AI partner ID
    if validated_sender_id == conversation.user1_id:
        ai_partner_id = conversation.user2_id
    elif validated_sender_id == conversation.user2_id:
        ai_partner_id = conversation.user1_id
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "FORBIDDEN",
                "message": "Sender is not part of this conversation",
            },
        )

    # Save user message
    user_message = Message(
        id=f"msg-{uuid.uuid4().hex[:8]}",
        conversation_id=validated_conversation_id,
        sender_id=validated_sender_id,
        content=validated_content,
        sent_at=datetime.utcnow(),
        created_at=datetime.utcnow(),
    )
    session.add(user_message)

    # Fetch conversation history for GPT-5 context
    msg_stmt = (
        select(Message)
        .where(Message.conversation_id == validated_conversation_id)
        .order_by(Message.sent_at.asc())
    )
    msg_result = await session.execute(msg_stmt)
    messages = list(msg_result.scalars().all())

    # Build conversation history for GPT-5
    conversation_history = []
    for msg in messages:
        role = "user" if msg.sender_id == ai_partner_id else "assistant"
        conversation_history.append({"role": role, "content": msg.content})

    # Add the new user message
    conversation_history.append({"role": "user", "content": validated_content})

    # Fetch AI partner profile for character consistency
    profile_stmt = select(Profile).where(Profile.user_id == ai_partner_id)
    profile_result = await session.execute(profile_stmt)
    ai_profile = profile_result.scalar_one_or_none()

    partner_bio = (
        ai_profile.bio
        if ai_profile and ai_profile.bio
        else "Dating app user looking for meaningful connections"
    )

    # Generate GPT-5 response
    try:
        gpt_service = get_gpt_chat_service()
        ai_response_content = await gpt_service.generate_response(
            conversation_history, partner_bio
        )

        # Save AI response
        ai_message = Message(
            id=f"msg-{uuid.uuid4().hex[:8]}",
            conversation_id=validated_conversation_id,
            sender_id=ai_partner_id,
            content=ai_response_content,
            sent_at=datetime.utcnow(),
            created_at=datetime.utcnow(),
        )
        session.add(ai_message)

        # Update conversation last_message_at
        conversation.last_message_at = datetime.utcnow()
        conversation.updated_at = datetime.utcnow()

        await session.commit()

        return SendMessageResponse(
            user_message=MessageResponse(
                id=user_message.id,
                conversation_id=user_message.conversation_id,
                sender_id=user_message.sender_id,
                content=user_message.content,
                sent_at=user_message.sent_at.isoformat(),
            ),
            ai_response=MessageResponse(
                id=ai_message.id,
                conversation_id=ai_message.conversation_id,
                sender_id=ai_message.sender_id,
                content=ai_message.content,
                sent_at=ai_message.sent_at.isoformat(),
            ),
        )

    except Exception as e:
        logger.error(f"Failed to generate AI response: {e}", exc_info=True)

        # Still save the user message even if AI fails
        await session.commit()

        return SendMessageResponse(
            user_message=MessageResponse(
                id=user_message.id,
                conversation_id=user_message.conversation_id,
                sender_id=user_message.sender_id,
                content=user_message.content,
                sent_at=user_message.sent_at.isoformat(),
            ),
            ai_response=None,
        )


@router.get("/{conversation_id}", response_model=list[MessageResponse])
async def get_messages(
    conversation_id: str,
    session: AsyncSession = Depends(get_db_session),
) -> list[MessageResponse]:
    """
    Get all messages for a conversation.
    """
    # Validate conversation ID
    try:
        validated_conversation_id = InputValidator.validate_conversation_id(conversation_id)
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "VALIDATION_ERROR", "message": str(e)},
        )

    # Fetch messages
    msg_stmt = (
        select(Message)
        .where(Message.conversation_id == validated_conversation_id)
        .order_by(Message.sent_at.asc())
    )
    msg_result = await session.execute(msg_stmt)
    messages = list(msg_result.scalars().all())

    return [
        MessageResponse(
            id=msg.id,
            conversation_id=msg.conversation_id,
            sender_id=msg.sender_id,
            content=msg.content,
            sent_at=msg.sent_at.isoformat(),
        )
        for msg in messages
    ]
