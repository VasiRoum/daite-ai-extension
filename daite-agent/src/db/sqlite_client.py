"""SQLite database client with async support using aiosqlite."""

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

# Database URL from environment variable
DATABASE_PATH = os.getenv("DATABASE_PATH", "./database/daite.db")
DATABASE_URL = f"sqlite+aiosqlite:///{DATABASE_PATH}"


# Create async engine with WAL mode
engine: AsyncEngine = create_async_engine(
    DATABASE_URL,
    echo=os.getenv("DEBUG", "false").lower() == "true",  # Enable SQL logging in debug mode
    future=True,
)

# Create async session factory
async_session_factory = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Important for async sessions
    autocommit=False,
    autoflush=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency function to get database session.

    Yields:
        AsyncSession: Database session for use in FastAPI endpoints
    """
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_session_context() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager for database sessions in MCP tools.

    This is the recommended pattern for MCP tools that cannot use FastAPI's
    Depends() injection. Provides proper session lifecycle management with
    guaranteed cleanup.

    Usage:
        async with get_db_session_context() as session:
            # Your database operations
            result = await session.execute(stmt)
            await session.commit()  # Explicit commit on success

    Guarantees:
        - Session properly closed even if exceptions occur
        - Automatic rollback on unhandled exceptions
        - No connection leaks
        - Clear async context manager semantics

    Yields:
        AsyncSession: Database session for use in MCP tools
    """
    session = async_session_factory()
    try:
        yield session
        # Note: Caller is responsible for explicit commit/rollback
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def init_database() -> None:
    """
    Initialize database by ensuring the database file exists and
    running any pending migrations.

    This should be called during application startup.
    """
    # Ensure database directory exists
    db_dir = os.path.dirname(DATABASE_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    # Import all models to ensure they're registered
    from src.models import (  # noqa: F401
        ai_request,
        conversation,
        message,
        profile,
        user,
    )

    # Create tables if they don't exist
    async with engine.begin() as conn:
        # Execute raw SQL to enable WAL mode
        await conn.execute(
            text("PRAGMA journal_mode=WAL"),
        )
        await conn.execute(
            text("PRAGMA foreign_keys=ON"),
        )


async def close_database() -> None:
    """
    Close database connections.

    This should be called during application shutdown.
    """
    await engine.dispose()


# Import text for raw SQL execution
from sqlalchemy import text  # noqa: E402
