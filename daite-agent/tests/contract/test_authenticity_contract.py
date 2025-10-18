"""Contract tests for authenticity verification API.

Validates that API responses conform to the OpenAPI specification in
specs/001-daite-ai-extension/contracts/authenticity-api.yaml
"""

import json
from datetime import datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db_session
from src.models.conversation import Conversation
from src.models.message import Message
from src.models.profile import Profile
from src.models.user import User


@pytest.fixture
async def test_db_session() -> AsyncSession:
    """Get test database session."""
    async for session in get_db_session():
        yield session


@pytest.fixture
async def test_user(test_db_session: AsyncSession) -> User:
    """Create test user."""
    user = User(
        id="test-user-001",
        username="test_user",
        email="test@example.com",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(user)
    await test_db_session.commit()
    return user


@pytest.fixture
async def test_profile(test_db_session: AsyncSession, test_user: User) -> Profile:
    """Create test profile."""
    profile = Profile(
        id="test-profile-001",
        user_id=test_user.id,
        photo_url="https://example.com/photo.jpg",
        bio="Test bio",
        age=25,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(profile)
    await test_db_session.commit()
    return profile


@pytest.fixture
async def test_conversation(
    test_db_session: AsyncSession, test_user: User
) -> Conversation:
    """Create test conversation."""
    other_user = User(
        id="test-user-002",
        username="other_user",
        email="other@example.com",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(other_user)

    conversation = Conversation(
        id="test-conv-001",
        user1_id=test_user.id,
        user2_id=other_user.id,
        started_at=datetime.utcnow(),
        last_message_at=datetime.utcnow(),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(conversation)

    # Add some messages for conversation analysis
    messages = [
        Message(
            id=f"msg-{i}",
            conversation_id=conversation.id,
            sender_id=test_user.id if i % 2 == 0 else other_user.id,
            content=f"Test message {i}",
            sent_at=datetime.utcnow() - timedelta(minutes=10 - i),
            created_at=datetime.utcnow(),
        )
        for i in range(5)
    ]
    for msg in messages:
        test_db_session.add(msg)

    await test_db_session.commit()
    return conversation


@pytest.mark.contract
class TestAuthenticityCheckContract:
    """Contract tests for POST /tools/authenticity/check endpoint."""

    async def test_successful_response_schema(
        self,
        async_client: AsyncClient,
        test_profile: Profile,
        test_conversation: Conversation,
    ):
        """Test that successful 200 response matches schema."""
        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={
                "profile_id": test_profile.id,
                "conversation_id": test_conversation.id,
            },
        )

        assert response.status_code == 200
        data = response.json()

        # Validate required top-level fields
        assert "request_id" in data
        assert "assessment" in data
        assert "processing_time_ms" in data
        assert "created_at" in data

        # Validate request_id is string
        assert isinstance(data["request_id"], str)

        # Validate processing_time_ms constraints (0-5000ms per spec)
        assert isinstance(data["processing_time_ms"], int)
        assert 0 <= data["processing_time_ms"] <= 5000

        # Validate created_at is ISO 8601 datetime
        assert isinstance(data["created_at"], str)
        datetime.fromisoformat(data["created_at"].replace("Z", "+00:00"))

        # Validate assessment object
        assessment = data["assessment"]
        assert "confidence_score" in assessment
        assert "tier_classification" in assessment
        assert "indicators" in assessment

        # Validate confidence_score (0-100)
        assert isinstance(assessment["confidence_score"], (int, float))
        assert 0 <= assessment["confidence_score"] <= 100

        # Validate tier_classification enum
        assert assessment["tier_classification"] in [
            "insufficient_data",
            "some_concerns",
            "high_confidence_concerns",
        ]

        # Validate indicators
        indicators = assessment["indicators"]
        assert "photo_analysis" in indicators
        assert "conversation_patterns" in indicators
        assert "profile_consistency" in indicators

        # Validate photo_analysis
        photo = indicators["photo_analysis"]
        assert "matches_found" in photo
        assert "stock_photo_detected" in photo
        assert "pimeyes_confidence" in photo
        assert isinstance(photo["matches_found"], int)
        assert isinstance(photo["stock_photo_detected"], bool)
        assert isinstance(photo["pimeyes_confidence"], (int, float))
        assert 0 <= photo["pimeyes_confidence"] <= 100

        # Validate conversation_patterns
        patterns = indicators["conversation_patterns"]
        assert "automated_responses_detected" in patterns
        assert "message_count" in patterns
        assert "flags" in patterns
        assert isinstance(patterns["automated_responses_detected"], bool)
        assert isinstance(patterns["message_count"], int)
        assert isinstance(patterns["flags"], list)

        # Validate profile_consistency
        consistency = indicators["profile_consistency"]
        assert "consistency_score" in consistency
        assert "inconsistencies_found" in consistency
        assert isinstance(consistency["consistency_score"], (int, float))
        assert 0 <= consistency["consistency_score"] <= 100
        assert isinstance(consistency["inconsistencies_found"], list)

    async def test_profile_not_found_error_schema(self, async_client: AsyncClient):
        """Test 404 error response matches error schema."""
        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={
                "profile_id": "nonexistent-profile",
                "conversation_id": "conv-001",
            },
        )

        assert response.status_code == 404
        data = response.json()

        # Validate error response structure
        assert "detail" in data
        detail = data["detail"]
        assert "error" in detail
        assert "message" in detail
        assert detail["error"] == "PROFILE_NOT_FOUND"
        assert isinstance(detail["message"], str)

    async def test_rate_limit_response_schema(
        self,
        async_client: AsyncClient,
        test_profile: Profile,
        test_conversation: Conversation,
    ):
        """Test 429 rate limit response matches schema."""
        # Make 11 requests to trigger rate limit (limit is 10/hour)
        for i in range(11):
            response = await async_client.post(
                "/api/v1/tools/authenticity/check",
                json={
                    "profile_id": test_profile.id,
                    "conversation_id": test_conversation.id,
                },
            )

            if i < 10:
                # First 10 should succeed
                assert response.status_code == 200
            else:
                # 11th should be rate limited
                assert response.status_code == 429
                data = response.json()

                # Validate rate limit response structure
                assert "detail" in data
                detail = data["detail"]
                assert "error" in detail
                assert "message" in detail
                assert "rate_limit" in detail

                assert detail["error"] == "RATE_LIMIT_EXCEEDED"
                assert isinstance(detail["message"], str)

                # Validate rate_limit object
                rate_limit = detail["rate_limit"]
                assert "limit" in rate_limit
                assert "remaining" in rate_limit
                assert "reset_at" in rate_limit

                assert rate_limit["limit"] == 10
                assert isinstance(rate_limit["remaining"], int)
                assert rate_limit["remaining"] >= 0

                # Validate reset_at is valid datetime if present
                if rate_limit["reset_at"] is not None:
                    datetime.fromisoformat(
                        rate_limit["reset_at"].replace("Z", "+00:00")
                    )

    async def test_missing_required_fields(self, async_client: AsyncClient):
        """Test 422 validation error for missing fields."""
        # Missing profile_id
        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={"conversation_id": "conv-001"},
        )
        assert response.status_code == 422

        # Missing conversation_id
        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={"profile_id": "profile-001"},
        )
        assert response.status_code == 422

        # Missing both
        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={},
        )
        assert response.status_code == 422

    async def test_optional_fields_accepted(
        self,
        async_client: AsyncClient,
        test_profile: Profile,
        test_conversation: Conversation,
    ):
        """Test that optional requested_by_user_id field is accepted."""
        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={
                "profile_id": test_profile.id,
                "conversation_id": test_conversation.id,
                "requested_by_user_id": "custom-user-123",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "request_id" in data
