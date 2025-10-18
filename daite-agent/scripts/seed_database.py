"""Seed database with minimal initial data for GPT-5 chat demo."""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path to import src modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession

from src.db import engine, init_database
from src.models.conversation import Conversation
from src.models.profile import Profile
from src.models.user import User


async def seed_database():
    """Seed database with minimal conversation setup."""
    print("🌱 Seeding database for GPT-5 chat demo...")

    # Initialize database
    await init_database()

    async with AsyncSession(engine) as session:
        # Create users first (required for foreign key constraints)
        user1 = User(
            id="user-001",
            username="demo_user",
            email="user@example.com",
            location_lat=37.7749,  # San Francisco
            location_lon=-122.4194,
            location_permissions_granted=True,
            created_at=datetime.utcnow(),
        )

        user2 = User(
            id="user-002",
            username="alex_ai",
            email="alex@example.com",
            location_lat=37.7749,
            location_lon=-122.4194,
            location_permissions_granted=True,
            created_at=datetime.utcnow(),
        )

        session.add(user1)
        session.add(user2)

        # Create profiles
        profile1 = Profile(
            id="profile-001",
            user_id="user-001",
            age=28,
            bio="Dating app user looking for meaningful connections",
            interests="coffee, hiking, music, photography",
            photo_url="https://example.com/photos/user.jpg",
            created_at=datetime.utcnow(),
        )

        profile2 = Profile(
            id="profile-002",
            user_id="user-002",
            age=29,
            bio="Creative professional who loves exploring the city, trying new restaurants, and weekend adventures. Always up for good conversation over coffee!",
            interests="cooking, hiking, craft beer, concerts, travel, photography",
            photo_url="https://example.com/photos/alex.jpg",
            created_at=datetime.utcnow(),
        )

        session.add(profile1)
        session.add(profile2)

        # Create conversation (initially empty - messages will be added via chat)
        conversation = Conversation(
            id="conv-001",
            user1_id="user-001",
            user2_id="user-002",
            started_at=datetime.utcnow(),
            last_message_at=datetime.utcnow(),
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        session.add(conversation)

        await session.commit()

    print("✅ Database seeded successfully!")
    print("\nSetup:")
    print("  - Profile 1 (You): user-001 / profile-001")
    print("  - Profile 2 (Alex - GPT-5): user-002 / profile-002")
    print("  - Conversation: conv-001")
    print("\nReady for GPT-5 integration! 🤖")


if __name__ == "__main__":
    asyncio.run(seed_database())
