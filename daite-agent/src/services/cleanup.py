"""Data retention cleanup service for D-AI-TE.

Implements 30-day rolling window for AI request data per GDPR data minimization.
"""

import os
from datetime import datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.activity_suggestion import ActivitySuggestion
from src.models.authenticity_assessment import AuthenticityAssessment
from src.models.conversation_prompt import ConversationPrompt


class DataRetentionService:
    """Service for cleaning up old AI request data."""

    def __init__(self, retention_days: int = 30):
        """
        Initialize data retention service.

        Args:
            retention_days: Number of days to retain data (default 30)
        """
        self.retention_days = retention_days

    async def cleanup_old_data(self, session: AsyncSession) -> dict[str, int]:
        """
        Delete AI request data older than retention period.

        This implements GDPR data minimization by removing old data after 30 days.

        Args:
            session: Database session

        Returns:
            Dictionary with counts of deleted records per table
        """
        cutoff_date = datetime.utcnow() - timedelta(days=self.retention_days)

        deleted_counts = {}

        # Delete old authenticity assessments
        stmt = delete(AuthenticityAssessment).where(
            AuthenticityAssessment.created_at < cutoff_date
        )
        result = await session.execute(stmt)
        deleted_counts["authenticity_assessments"] = result.rowcount

        # Delete old activity suggestions
        stmt = delete(ActivitySuggestion).where(
            ActivitySuggestion.created_at < cutoff_date
        )
        result = await session.execute(stmt)
        deleted_counts["activity_suggestions"] = result.rowcount

        # Delete old conversation prompts
        stmt = delete(ConversationPrompt).where(
            ConversationPrompt.created_at < cutoff_date
        )
        result = await session.execute(stmt)
        deleted_counts["conversation_prompts"] = result.rowcount

        await session.commit()

        return deleted_counts

    async def vacuum_database(self, session: AsyncSession) -> None:
        """
        Reclaim space from deleted records (SQLite VACUUM).

        Should be run periodically (e.g., weekly) after cleanup operations.

        Args:
            session: Database session
        """
        await session.execute("VACUUM")


# Singleton instance
_retention_service: DataRetentionService | None = None


def get_retention_service() -> DataRetentionService:
    """
    Get singleton instance of DataRetentionService.

    Returns:
        DataRetentionService instance
    """
    global _retention_service
    if _retention_service is None:
        retention_days = int(os.getenv("DATA_RETENTION_DAYS", "30"))
        _retention_service = DataRetentionService(retention_days=retention_days)
    return _retention_service
