"""Conversation Prompt model for D-AI-TE."""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class ConversationStage(str, Enum):
    """Enum for conversation stages."""

    INITIAL = "initial"
    MID = "mid"
    STALLED = "stalled"
    TRANSITION = "transition"


class ConversationPrompt(Base):
    """
    Conversation Prompt entity representing Chat tool results.

    Attributes:
        id: Unique prompt identifier
        ai_request_id: Parent request (FK to ai_requests)
        prompt_text: Suggested message text (10-500 characters)
        conversation_stage: When to use this prompt
        relevance_score: 0-100 relevance to current conversation
        context_explanation: Why this prompt is relevant
        created_at: Prompt timestamp
    """

    __tablename__ = "conversation_prompts"

    # Primary key
    id: Mapped[str] = mapped_column(String, primary_key=True)

    # Foreign keys
    ai_request_id: Mapped[str] = mapped_column(
        String, ForeignKey("ai_requests.id", ondelete="CASCADE"), nullable=False
    )

    # Prompt details
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    conversation_stage: Mapped[str] = mapped_column(String, nullable=False)
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False)
    context_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    ai_request: Mapped["AIRequest"] = relationship(
        "AIRequest", back_populates="conversation_prompts"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "length(prompt_text) >= 10 AND length(prompt_text) <= 500",
            name="valid_prompt_text_length",
        ),
        CheckConstraint(
            "conversation_stage IN ('initial', 'mid', 'stalled', 'transition')",
            name="valid_conversation_stage",
        ),
        CheckConstraint(
            "relevance_score >= 0 AND relevance_score <= 100",
            name="valid_relevance_score",
        ),
    )

    def __repr__(self) -> str:
        return f"<ConversationPrompt(id={self.id}, stage={self.conversation_stage}, relevance={self.relevance_score})>"
