"""Rate limiter service for D-AI-TE.

Implements rate limiting logic: 10 requests per feature per hour per user.
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ai_request import AIRequest, FeatureType


class RateLimiter:
    """Rate limiter for AI tool requests."""

    def __init__(self, limit_per_hour: int = 10):
        """
        Initialize rate limiter.

        Args:
            limit_per_hour: Maximum requests per feature per hour (default 10)
        """
        self.limit_per_hour = limit_per_hour

    async def check_rate_limit(
        self,
        session: AsyncSession,
        user_id: str,
        feature_type: FeatureType,
    ) -> tuple[bool, int, Optional[datetime]]:
        """
        Check if user has exceeded rate limit for a feature.

        Args:
            session: Database session
            user_id: User ID to check
            feature_type: Feature type (authenticity, location, conversation)

        Returns:
            Tuple of (is_allowed, remaining_requests, reset_at)
            - is_allowed: True if request is allowed, False if rate limited
            - remaining_requests: Number of requests remaining in current window
            - reset_at: When the rate limit resets (if exceeded)
        """
        # Calculate time window (1 hour ago)
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)

        # Count requests in the last hour for this user and feature
        stmt = select(func.count()).where(
            AIRequest.user_id == user_id,
            AIRequest.feature_type == feature_type.value,
            AIRequest.created_at > one_hour_ago,
            AIRequest.deleted_at.is_(None),
        )

        result = await session.execute(stmt)
        count = result.scalar() or 0

        # Calculate remaining requests
        remaining = max(0, self.limit_per_hour - count)

        # Check if limit exceeded
        is_allowed = count < self.limit_per_hour

        # Calculate reset time (oldest request in window + 1 hour)
        reset_at = None
        if not is_allowed:
            # Get oldest request in window
            oldest_stmt = (
                select(AIRequest.created_at)
                .where(
                    AIRequest.user_id == user_id,
                    AIRequest.feature_type == feature_type.value,
                    AIRequest.created_at > one_hour_ago,
                    AIRequest.deleted_at.is_(None),
                )
                .order_by(AIRequest.created_at.asc())
                .limit(1)
            )

            oldest_result = await session.execute(oldest_stmt)
            oldest_created_at = oldest_result.scalar()

            if oldest_created_at:
                reset_at = oldest_created_at + timedelta(hours=1)

        return is_allowed, remaining, reset_at

    async def record_request(
        self,
        session: AsyncSession,
        ai_request_id: str,
    ) -> None:
        """
        Record a request for rate limiting purposes.

        This is automatically called when creating AIRequest records,
        but can be used to update the count.

        Args:
            session: Database session
            ai_request_id: AI request ID to record
        """
        # Request is already recorded in database via AIRequest creation
        # This method exists for explicit rate limit tracking if needed
        pass
