"""User model for D-AI-TE."""

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class User(Base):
    """
    User entity representing a dating app user.

    Attributes:
        id: Unique user identifier
        username: Display name (3-50 characters, alphanumeric + underscores)
        email: Email address (valid format)
        location_lat: Latitude coordinate (-90 to 90)
        location_lon: Longitude coordinate (-180 to 180)
        location_permissions_granted: Whether user granted location access
        created_at: Account creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "users"

    # Primary key
    id: Mapped[str] = mapped_column(String, primary_key=True)

    # Required fields
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    # Optional location fields
    location_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_lon: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_permissions_granted: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    profile: Mapped[Optional["Profile"]] = relationship(
        "Profile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    conversations_as_user1: Mapped[list["Conversation"]] = relationship(
        "Conversation",
        foreign_keys="Conversation.user1_id",
        back_populates="user1",
        cascade="all, delete-orphan",
    )
    conversations_as_user2: Mapped[list["Conversation"]] = relationship(
        "Conversation",
        foreign_keys="Conversation.user2_id",
        back_populates="user2",
        cascade="all, delete-orphan",
    )
    messages: Mapped[list["Message"]] = relationship(
        "Message", back_populates="sender", cascade="all, delete-orphan"
    )
    ai_requests: Mapped[list["AIRequest"]] = relationship(
        "AIRequest", back_populates="user", cascade="all, delete-orphan"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "length(username) >= 3 AND length(username) <= 50",
            name="username_length",
        ),
        CheckConstraint(
            "location_lat IS NULL OR (location_lat >= -90 AND location_lat <= 90)",
            name="valid_latitude",
        ),
        CheckConstraint(
            "location_lon IS NULL OR (location_lon >= -180 AND location_lon <= 180)",
            name="valid_longitude",
        ),
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username})>"
