"""Message model for D-AI-TE."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class Message(Base):
    """
    Message entity representing an individual message within a conversation.

    Attributes:
        id: Unique message identifier
        conversation_id: Parent conversation (FK to conversations)
        sender_id: Message sender (FK to users)
        content: Message text (1-2000 characters)
        sent_at: When message was sent
        created_at: Creation timestamp
    """

    __tablename__ = "messages"

    # Primary key
    id: Mapped[str] = mapped_column(String, primary_key=True)

    # Foreign keys
    conversation_id: Mapped[str] = mapped_column(
        String, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    sender_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    # Content
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Timestamps
    sent_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    conversation: Mapped["Conversation"] = relationship(
        "Conversation", back_populates="messages"
    )
    sender: Mapped["User"] = relationship("User", back_populates="messages")

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "length(content) >= 1 AND length(content) <= 2000",
            name="content_length",
        ),
    )

    def __repr__(self) -> str:
        return f"<Message(id={self.id}, conversation_id={self.conversation_id}, sender_id={self.sender_id})>"
