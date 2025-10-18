"""Database migration runner for D-AI-TE.

This module handles running database migrations on application startup.
Uses SQLAlchemy's metadata to create tables from ORM models.
"""

import logging
from typing import List

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

logger = logging.getLogger(__name__)


async def run_migrations(engine: AsyncEngine) -> None:
    """
    Run database migrations by creating all tables from SQLAlchemy models.

    Args:
        engine: AsyncEngine instance to execute migrations against
    """
    # Import Base to get all model metadata
    from src.models.base import Base

    # Import all models to ensure they're registered with Base.metadata
    from src.models import (  # noqa: F401
        User,
        Profile,
        Conversation,
        Message,
        AIRequest,
        AuthenticityAssessment,
        ActivitySuggestion,
        ConversationPrompt,
    )

    # Create all tables
    async with engine.begin() as conn:
        # Create all tables defined in the metadata
        await conn.run_sync(Base.metadata.create_all)

    logger.info("✓ Applied database schema from SQLAlchemy models")


async def get_applied_migrations(engine: AsyncEngine) -> List[str]:
    """
    Get list of already applied migrations.

    Args:
        engine: AsyncEngine instance

    Returns:
        List of migration filenames that have been applied
    """
    # For simplicity in this demo, we'll just track whether schema exists
    # by checking if users table exists
    async with engine.connect() as conn:
        result = await conn.execute(
            text(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
            )
        )
        rows = result.fetchall()
        if rows:
            return ["schema.sql"]
        return []


async def check_migrations_needed(engine: AsyncEngine) -> bool:
    """
    Check if any migrations need to be run.

    Args:
        engine: AsyncEngine instance

    Returns:
        True if migrations are needed, False otherwise
    """
    applied = await get_applied_migrations(engine)
    return len(applied) == 0
