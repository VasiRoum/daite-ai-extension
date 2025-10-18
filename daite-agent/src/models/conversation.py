"""Conversation model for D-AI-TE."""

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class Conversation(Base):
    """
    Conversation entity representing a chat thread between two users.

    Attributes:
        id: Unique conversation identifier
        user1_id: First participant (FK to users)
        user2_id: Second participant (FK to users)
        started_at: Conversation start timestamp
        last_message_at: Timestamp of most recent message
        is_active: Whether conversation is still active
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "conversations"

    # Primary key
    id: Mapped[str] = mapped_column(String, primary_key=True)

    # Foreign keys
    user1_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    user2_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    # Timestamps
    started_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    last_message_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Audit timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    user1: Mapped["User"] = relationship(
        "User", foreign_keys=[user1_id], back_populates="conversations_as_user1"
    )
    user2: Mapped["User"] = relationship(
        "User", foreign_keys=[user2_id], back_populates="conversations_as_user2"
    )
    messages: Mapped[list["Message"]] = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan"
    )
    ai_requests: Mapped[list["AIRequest"]] = relationship(
        "AIRequest", back_populates="conversation"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "user1_id != user2_id",
            name="different_users",
        ),
    )

    def __repr__(self) -> str:
        return f"<Conversation(id={self.id}, user1_id={self.user1_id}, user2_id={self.user2_id})>"
