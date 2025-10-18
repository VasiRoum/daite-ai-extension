"""Activity Suggestion model for D-AI-TE."""

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class ActivitySuggestion(Base):
    """
    Activity Suggestion entity representing Location tool results.

    Attributes:
        id: Unique suggestion identifier
        ai_request_id: Parent request (FK to ai_requests)
        place_id: Google Places API place identifier
        name: Venue name
        address: Full address
        distance_meters: Distance from user location
        price_level: 0-4 ($ to $$$$)
        rating: 1.0-5.0 rating
        is_open_now: Current operational status
        relevance_score: 0-100 relevance to conversation context
        relevance_explanation: Why this venue matches conversation
        place_data: JSON full Google Places API response for caching
        created_at: Suggestion timestamp
    """

    __tablename__ = "activity_suggestions"

    # Primary key
    id: Mapped[str] = mapped_column(String, primary_key=True)

    # Foreign keys
    ai_request_id: Mapped[str] = mapped_column(
        String, ForeignKey("ai_requests.id", ondelete="CASCADE"), nullable=False
    )

    # Place details
    place_id: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    distance_meters: Mapped[int] = mapped_column(Integer, nullable=False)
    price_level: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_open_now: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relevance
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False)
    relevance_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    place_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    ai_request: Mapped["AIRequest"] = relationship(
        "AIRequest", back_populates="activity_suggestions"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "distance_meters >= 0 AND distance_meters <= 50000",
            name="valid_distance",
        ),
        CheckConstraint(
            "price_level IS NULL OR (price_level >= 0 AND price_level <= 4)",
            name="valid_price_level",
        ),
        CheckConstraint(
            "rating IS NULL OR (rating >= 1.0 AND rating <= 5.0)",
            name="valid_rating",
        ),
        CheckConstraint(
            "relevance_score >= 0 AND relevance_score <= 100",
            name="valid_relevance_score",
        ),
    )

    def __repr__(self) -> str:
        return f"<ActivitySuggestion(id={self.id}, name={self.name}, relevance={self.relevance_score})>"
