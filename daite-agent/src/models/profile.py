"""Profile model for D-AI-TE."""

from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class Profile(Base):
    """
    Profile entity containing user profile data and photos.

    Attributes:
        id: Unique profile identifier
        user_id: Owner of this profile (FK to users)
        photo_url: URL to profile photo
        photo_hash: SHA-256 hash of photo for caching PimEyes results
        bio: Profile biography (max 500 characters)
        interests: JSON array of interest tags
        age: User age (18-100)
        created_at: Profile creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "profiles"

    # Primary key
    id: Mapped[str] = mapped_column(String, primary_key=True)

    # Foreign keys
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    # Required fields
    photo_url: Mapped[str] = mapped_column(String(500), nullable=False)

    # Optional fields
    photo_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    interests: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="profile")
    authenticity_assessments: Mapped[list["AuthenticityAssessment"]] = relationship(
        "AuthenticityAssessment", back_populates="profile"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "bio IS NULL OR length(bio) <= 500",
            name="bio_max_length",
        ),
        CheckConstraint(
            "age IS NULL OR (age >= 18 AND age <= 100)",
            name="valid_age",
        ),
    )

    def __repr__(self) -> str:
        return f"<Profile(id={self.id}, user_id={self.user_id})>"
