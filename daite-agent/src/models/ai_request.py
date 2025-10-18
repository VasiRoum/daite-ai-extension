"""AI Request model for D-AI-TE."""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class FeatureType(str, Enum):
    """Enum for AI feature types."""

    AUTHENTICITY = "authenticity"
    LOCATION = "location"
    CONVERSATION = "conversation"


class ResultStatus(str, Enum):
    """Enum for AI request result statuses."""

    PENDING = "pending"
    SUCCESS = "success"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


class AIRequest(Base):
    """
    AI Request entity representing a user-initiated request for an AI feature.

    Attributes:
        id: Unique request identifier
        user_id: User who made the request (FK to users)
        conversation_id: Context conversation if applicable (FK to conversations)
        feature_type: Which AI tool was requested
        request_data: JSON input parameters for the tool
        processing_time_ms: Time taken to process request (milliseconds)
        result_status: Request outcome
        error_message: Error details if failed
        created_at: Request timestamp
        deleted_at: Soft delete for 30-day retention
    """

    __tablename__ = "ai_requests"

    # Primary key
    id: Mapped[str] = mapped_column(String, primary_key=True)

    # Foreign keys
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    conversation_id: Mapped[Optional[str]] = mapped_column(
        String, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=True
    )

    # Request details
    feature_type: Mapped[str] = mapped_column(String, nullable=False)
    request_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    processing_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Result
    result_status: Mapped[str] = mapped_column(String, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="ai_requests")
    conversation: Mapped[Optional["Conversation"]] = relationship(
        "Conversation", back_populates="ai_requests"
    )
    authenticity_assessment: Mapped[Optional["AuthenticityAssessment"]] = relationship(
        "AuthenticityAssessment", back_populates="ai_request", uselist=False
    )
    activity_suggestions: Mapped[list["ActivitySuggestion"]] = relationship(
        "ActivitySuggestion", back_populates="ai_request", cascade="all, delete-orphan"
    )
    conversation_prompts: Mapped[list["ConversationPrompt"]] = relationship(
        "ConversationPrompt", back_populates="ai_request", cascade="all, delete-orphan"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "feature_type IN ('authenticity', 'location', 'conversation')",
            name="valid_feature_type",
        ),
        CheckConstraint(
            "result_status IN ('pending', 'success', 'error', 'rate_limited')",
            name="valid_result_status",
        ),
        CheckConstraint(
            "processing_time_ms IS NULL OR (processing_time_ms >= 0 AND processing_time_ms <= 30000)",
            name="valid_processing_time",
        ),
    )

    def __repr__(self) -> str:
        return f"<AIRequest(id={self.id}, user_id={self.user_id}, feature_type={self.feature_type}, status={self.result_status})>"
