"""Authenticity Assessment model for D-AI-TE."""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class TierClassification(str, Enum):
    """Enum for three-tier confidence classification."""

    INSUFFICIENT_DATA = "insufficient_data"
    SOME_CONCERNS = "some_concerns"
    HIGH_CONFIDENCE_CONCERNS = "high_confidence_concerns"


class AuthenticityAssessment(Base):
    """
    Authenticity Assessment entity representing Tick verification results.

    Attributes:
        id: Unique assessment identifier
        ai_request_id: Parent request (FK to ai_requests)
        profile_id: Profile being assessed (FK to profiles)
        confidence_score: 0-100 confidence percentage
        tier_classification: Three-tier system
        photo_verification_result: JSON PimEyes API response
        conversation_pattern_flags: JSON array of detected patterns
        profile_consistency_score: 0-100 profile internal consistency
        created_at: Assessment timestamp
    """

    __tablename__ = "authenticity_assessments"

    # Primary key
    id: Mapped[str] = mapped_column(String, primary_key=True)

    # Foreign keys
    ai_request_id: Mapped[str] = mapped_column(
        String, ForeignKey("ai_requests.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    profile_id: Mapped[str] = mapped_column(
        String, ForeignKey("profiles.id", ondelete="SET NULL"), nullable=False
    )

    # Assessment results
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    tier_classification: Mapped[str] = mapped_column(String, nullable=False)
    photo_verification_result: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    conversation_pattern_flags: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    profile_consistency_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    ai_request: Mapped["AIRequest"] = relationship(
        "AIRequest", back_populates="authenticity_assessment"
    )
    profile: Mapped["Profile"] = relationship(
        "Profile", back_populates="authenticity_assessments"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 100",
            name="valid_confidence_score",
        ),
        CheckConstraint(
            "tier_classification IN ('insufficient_data', 'some_concerns', 'high_confidence_concerns')",
            name="valid_tier_classification",
        ),
        CheckConstraint(
            "profile_consistency_score IS NULL OR (profile_consistency_score >= 0 AND profile_consistency_score <= 100)",
            name="valid_consistency_score",
        ),
    )

    def __repr__(self) -> str:
        return f"<AuthenticityAssessment(id={self.id}, profile_id={self.profile_id}, score={self.confidence_score}, tier={self.tier_classification})>"
