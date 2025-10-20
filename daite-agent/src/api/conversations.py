"""Conversations management API endpoints."""

import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db_session
from src.models.conversation import Conversation
from src.models.message import Message
from src.models.profile import Profile
from src.models.user import User
from src.validators import InputValidator, ValidationError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/conversations", tags=["Conversations"])


# Request/Response Models
class ConversationMetadata(BaseModel):
    """Metadata for a conversation."""

    id: str
    user1_id: str
    user1_username: str | None = None
    user1_profile_id: str | None = None
    user2_id: str
    user2_username: str | None = None
    user2_profile_id: str | None = None
    started_at: str
    last_message_at: str | None = None
    is_active: bool
    message_count: int = 0


class ListConversationsResponse(BaseModel):
    """Response model for listing conversations."""

    conversations: list[ConversationMetadata]
    total_count: int


class CreateConversationRequest(BaseModel):
    """Request model for creating a new conversation."""

    user1_username: str = Field(..., min_length=3, max_length=50, description="First user username")
    user2_username: str = Field(..., min_length=3, max_length=50, description="Second user username")
    user1_bio: str | None = Field(None, max_length=500, description="First user bio")
    user2_bio: str | None = Field(None, max_length=500, description="Second user bio")


class CreateConversationResponse(BaseModel):
    """Response model for creating a conversation."""

    conversation_id: str
    user1_id: str
    user2_id: str
    created_at: str


@router.get("", response_model=ListConversationsResponse)
async def list_conversations(
    session: AsyncSession = Depends(get_db_session),
) -> ListConversationsResponse:
    """
    List all conversations with metadata.

    Returns conversations sorted by most recent activity.
    """
    # Fetch all conversations
    stmt = select(Conversation).order_by(Conversation.last_message_at.desc().nullslast())
    result = await session.execute(stmt)
    conversations = list(result.scalars().all())

    # Build response with metadata
    conversation_metadata = []
    for conv in conversations:
        # Fetch users
        user1_stmt = select(User).where(User.id == conv.user1_id)
        user2_stmt = select(User).where(User.id == conv.user2_id)

        user1_result = await session.execute(user1_stmt)
        user2_result = await session.execute(user2_stmt)

        user1 = user1_result.scalar_one_or_none()
        user2 = user2_result.scalar_one_or_none()

        # Fetch profiles
        profile1_stmt = select(Profile).where(Profile.user_id == conv.user1_id)
        profile2_stmt = select(Profile).where(Profile.user_id == conv.user2_id)

        profile1_result = await session.execute(profile1_stmt)
        profile2_result = await session.execute(profile2_stmt)

        profile1 = profile1_result.scalar_one_or_none()
        profile2 = profile2_result.scalar_one_or_none()

        # Count messages for this conversation
        count_stmt = select(func.count()).select_from(Message).where(Message.conversation_id == conv.id)
        count_result = await session.execute(count_stmt)
        message_count = count_result.scalar() or 0

        conversation_metadata.append(
            ConversationMetadata(
                id=conv.id,
                user1_id=conv.user1_id,
                user1_username=user1.username if user1 else None,
                user1_profile_id=profile1.id if profile1 else None,
                user2_id=conv.user2_id,
                user2_username=user2.username if user2 else None,
                user2_profile_id=profile2.id if profile2 else None,
                started_at=conv.started_at.isoformat(),
                last_message_at=conv.last_message_at.isoformat() if conv.last_message_at else None,
                is_active=conv.is_active,
                message_count=message_count,
            )
        )

    return ListConversationsResponse(
        conversations=conversation_metadata,
        total_count=len(conversation_metadata),
    )


@router.post("", response_model=CreateConversationResponse)
async def create_conversation(
    request: CreateConversationRequest,
    session: AsyncSession = Depends(get_db_session),
) -> CreateConversationResponse:
    """
    Create a new conversation between two users.

    If users don't exist, creates them with basic profiles.
    Returns the new conversation ID.
    """
    # Generate IDs
    user1_id = f"user-{uuid.uuid4().hex[:8]}"
    user2_id = f"user-{uuid.uuid4().hex[:8]}"
    conversation_id = f"conv-{uuid.uuid4().hex[:8]}"
    profile1_id = f"profile-{uuid.uuid4().hex[:8]}"
    profile2_id = f"profile-{uuid.uuid4().hex[:8]}"

    # Validate usernames
    if request.user1_username == request.user2_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "VALIDATION_ERROR",
                "message": "Users must have different usernames",
            },
        )

    # Check if users already exist by username
    user1_stmt = select(User).where(User.username == request.user1_username)
    user2_stmt = select(User).where(User.username == request.user2_username)

    user1_result = await session.execute(user1_stmt)
    user2_result = await session.execute(user2_stmt)

    existing_user1 = user1_result.scalar_one_or_none()
    existing_user2 = user2_result.scalar_one_or_none()

    # Use existing users or create new ones
    if existing_user1:
        user1_id = existing_user1.id
    else:
        # Create user 1
        user1 = User(
            id=user1_id,
            username=request.user1_username,
            email=f"{request.user1_username}@daite-demo.com",
            location_lat=40.7128,  # Default NYC coordinates
            location_lon=-74.0060,
            location_permissions_granted=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        session.add(user1)

        # Create profile 1
        profile1 = Profile(
            id=profile1_id,
            user_id=user1_id,
            photo_url=f"https://demo.com/photos/{request.user1_username}.jpg",
            bio=request.user1_bio or f"Dating app user {request.user1_username}",
            interests='["conversation", "dating"]',
            age=28,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        session.add(profile1)

    if existing_user2:
        user2_id = existing_user2.id
    else:
        # Create user 2
        user2 = User(
            id=user2_id,
            username=request.user2_username,
            email=f"{request.user2_username}@daite-demo.com",
            location_lat=40.7580,  # Default NYC coordinates
            location_lon=-73.9855,
            location_permissions_granted=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        session.add(user2)

        # Create profile 2
        profile2 = Profile(
            id=profile2_id,
            user_id=user2_id,
            photo_url=f"https://demo.com/photos/{request.user2_username}.jpg",
            bio=request.user2_bio or f"Dating app user {request.user2_username}",
            interests='["conversation", "dating"]',
            age=30,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        session.add(profile2)

    # Create conversation
    conversation = Conversation(
        id=conversation_id,
        user1_id=user1_id,
        user2_id=user2_id,
        started_at=datetime.utcnow(),
        is_active=True,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    session.add(conversation)

    # Commit all changes
    await session.commit()

    logger.info(
        f"Created conversation {conversation_id} between {request.user1_username} and {request.user2_username}"
    )

    return CreateConversationResponse(
        conversation_id=conversation_id,
        user1_id=user1_id,
        user2_id=user2_id,
        created_at=datetime.utcnow().isoformat(),
    )
