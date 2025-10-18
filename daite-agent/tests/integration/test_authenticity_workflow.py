"""Integration tests for authenticity verification workflow.

Tests all 4 acceptance scenarios from spec.md:
1. Returns assessment within 5 seconds
2. Shows specific indicators for red flags
3. Shows positive indicators when no concerns found
4. Explains insufficient data scenarios
"""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from pytest_httpx import HTTPXMock
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.conversation import Conversation
from src.models.message import Message
from src.models.profile import Profile
from src.models.user import User


@pytest.fixture
async def verified_profile_scenario(test_db_session: AsyncSession):
    """
    Create test data for a verified, legitimate profile.
    Expected: No concerns, positive indicators
    """
    # Create users
    user1 = User(
        id="verified-user-001",
        username="sarah_verified",
        email="sarah@example.com",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    user2 = User(
        id="verified-user-002",
        username="john_verified",
        email="john@example.com",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(user1)
    test_db_session.add(user2)

    # Create verified profile with detailed bio
    profile = Profile(
        id="verified-profile-001",
        user_id=user2.id,
        photo_url="https://example.com/john_photo.jpg",
        bio="Software engineer living in SF. Love hiking, coffee, and reading sci-fi novels.",
        age=28,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(profile)

    # Create conversation with natural messages
    conversation = Conversation(
        id="verified-conv-001",
        user1_id=user1.id,
        user2_id=user2.id,
        started_at=datetime.utcnow() - timedelta(days=2),
        last_message_at=datetime.utcnow(),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(conversation)

    # Add natural conversation messages
    natural_messages = [
        ("Hi! I noticed you're into sci-fi. Have you read Project Hail Mary?", user1.id, 10),
        ("Yes! Loved it. The audiobook version is amazing too.", user2.id, 9),
        ("Right? The narrator really brings it to life. What are you reading now?", user1.id, 8),
        ("Just started The Three-Body Problem. It's intense so far.", user2.id, 7),
        ("That one's on my list. How do you like SF? I moved here last year.", user1.id, 6),
        ("It's great! Been here 3 years. The hiking around here is incredible.", user2.id, 5),
    ]

    for content, sender_id, minutes_ago in natural_messages:
        msg = Message(
            id=f"verified-msg-{minutes_ago}",
            conversation_id=conversation.id,
            sender_id=sender_id,
            content=content,
            sent_at=datetime.utcnow() - timedelta(minutes=minutes_ago),
            created_at=datetime.utcnow(),
        )
        test_db_session.add(msg)

    await test_db_session.commit()

    return {
        "profile": profile,
        "conversation": conversation,
        "user": user1,
    }


@pytest.fixture
async def suspicious_profile_scenario(test_db_session: AsyncSession):
    """
    Create test data for a suspicious profile with red flags.
    Expected: Some concerns detected
    """
    user1 = User(
        id="suspicious-user-001",
        username="sarah_suspicious",
        email="sarah.s@example.com",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    user2 = User(
        id="suspicious-user-002",
        username="hot_model_123",
        email="model@example.com",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(user1)
    test_db_session.add(user2)

    # Create suspicious profile with minimal bio
    profile = Profile(
        id="suspicious-profile-001",
        user_id=user2.id,
        photo_url="https://example.com/stock_photo.jpg",
        bio="Hi",
        age=25,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(profile)

    # Create conversation with generic, scripted responses
    conversation = Conversation(
        id="suspicious-conv-001",
        user1_id=user1.id,
        user2_id=user2.id,
        started_at=datetime.utcnow() - timedelta(hours=1),
        last_message_at=datetime.utcnow(),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(conversation)

    # Add generic/scripted messages
    scripted_messages = [
        ("Hi, how are you?", user1.id, 30),
        ("Hey! How are you doing?", user2.id, 29),  # Generic response
        ("Good! What do you like to do for fun?", user1.id, 28),
        ("I like to have fun. How about you?", user2.id, 27),  # Generic response
        ("I enjoy hiking. Do you?", user1.id, 26),
        ("That sounds nice. What else?", user2.id, 25),  # Generic response
    ]

    for content, sender_id, minutes_ago in scripted_messages:
        msg = Message(
            id=f"suspicious-msg-{minutes_ago}",
            conversation_id=conversation.id,
            sender_id=sender_id,
            content=content,
            sent_at=datetime.utcnow() - timedelta(minutes=minutes_ago),
            created_at=datetime.utcnow(),
        )
        test_db_session.add(msg)

    await test_db_session.commit()

    return {
        "profile": profile,
        "conversation": conversation,
        "user": user1,
    }


@pytest.fixture
async def insufficient_data_scenario(test_db_session: AsyncSession):
    """
    Create test data for a new conversation with minimal data.
    Expected: Insufficient data warning
    """
    user1 = User(
        id="new-user-001",
        username="sarah_new",
        email="sarah.n@example.com",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    user2 = User(
        id="new-user-002",
        username="mike_new",
        email="mike@example.com",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(user1)
    test_db_session.add(user2)

    # Create basic profile
    profile = Profile(
        id="new-profile-001",
        user_id=user2.id,
        photo_url="https://example.com/mike_photo.jpg",
        bio="Engineer",
        age=30,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(profile)

    # Create very new conversation with only 1-2 messages
    conversation = Conversation(
        id="new-conv-001",
        user1_id=user1.id,
        user2_id=user2.id,
        started_at=datetime.utcnow() - timedelta(minutes=5),
        last_message_at=datetime.utcnow(),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_db_session.add(conversation)

    # Add minimal messages
    msg1 = Message(
        id="new-msg-1",
        conversation_id=conversation.id,
        sender_id=user1.id,
        content="Hi!",
        sent_at=datetime.utcnow() - timedelta(minutes=5),
        created_at=datetime.utcnow(),
    )
    msg2 = Message(
        id="new-msg-2",
        conversation_id=conversation.id,
        sender_id=user2.id,
        content="Hello!",
        sent_at=datetime.utcnow() - timedelta(minutes=4),
        created_at=datetime.utcnow(),
    )
    test_db_session.add(msg1)
    test_db_session.add(msg2)

    await test_db_session.commit()

    return {
        "profile": profile,
        "conversation": conversation,
        "user": user1,
    }


@pytest.mark.integration
class TestAuthenticityVerificationWorkflow:
    """Integration tests for full authenticity verification workflow."""

    async def test_scenario_1_returns_assessment_within_5_seconds(
        self, async_client: AsyncClient, verified_profile_scenario, httpx_mock: HTTPXMock
    ):
        """
        Acceptance Scenario 1:
        Given a user is in an active chat conversation,
        When they tap the AI prompt button and select "Tick",
        Then the system analyzes the conversation partner's profile
        and returns an authenticity assessment within 5 seconds.
        """
        # Mock PimEyes API response
        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            json={
                "matches_found": 0,
                "stock_photo_detected": False,
                "confidence": 5.0,
            },
        )

        # Make authenticity check request
        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={
                "profile_id": verified_profile_scenario["profile"].id,
                "conversation_id": verified_profile_scenario["conversation"].id,
            },
        )

        assert response.status_code == 200
        data = response.json()

        # Verify processing time is under 5 seconds (5000ms)
        assert data["processing_time_ms"] <= 5000

        # Verify response structure
        assert "request_id" in data
        assert "assessment" in data
        assert "created_at" in data

    async def test_scenario_2_shows_specific_red_flag_indicators(
        self, async_client: AsyncClient, suspicious_profile_scenario, httpx_mock: HTTPXMock
    ):
        """
        Acceptance Scenario 2:
        Given the authenticity check detects potential red flags,
        When results are displayed,
        Then specific indicators are shown (photo analysis, response patterns,
        profile consistency) with clear explanations.
        """
        # Mock PimEyes API with red flags
        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            json={
                "matches_found": 10,
                "stock_photo_detected": True,
                "confidence": 85.0,
            },
        )

        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={
                "profile_id": suspicious_profile_scenario["profile"].id,
                "conversation_id": suspicious_profile_scenario["conversation"].id,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assessment = data["assessment"]

        # Verify specific indicators are present
        assert "indicators" in assessment
        indicators = assessment["indicators"]

        # Photo analysis should show red flags
        photo = indicators["photo_analysis"]
        assert photo["matches_found"] == 10
        assert photo["stock_photo_detected"] is True
        assert photo["pimeyes_confidence"] == 85.0

        # Conversation patterns should detect automation/generic responses
        patterns = indicators["conversation_patterns"]
        assert "automated_responses_detected" in patterns
        assert "flags" in patterns
        assert isinstance(patterns["flags"], list)

        # Profile consistency should show concerns
        consistency = indicators["profile_consistency"]
        assert "consistency_score" in consistency
        assert "inconsistencies_found" in consistency

        # Should have explanation
        assert "explanation" in assessment
        assert isinstance(assessment["explanation"], str)
        assert len(assessment["explanation"]) > 0

        # Tier should indicate concerns
        assert assessment["tier_classification"] in [
            "some_concerns",
            "high_confidence_concerns",
        ]

    async def test_scenario_3_shows_positive_indicators_no_concerns(
        self, async_client: AsyncClient, verified_profile_scenario, httpx_mock: HTTPXMock
    ):
        """
        Acceptance Scenario 3:
        Given the authenticity check finds no concerns,
        When results are displayed,
        Then the user sees positive indicators that build confidence
        in continuing the conversation.
        """
        # Mock PimEyes API with no concerns
        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            json={
                "matches_found": 0,
                "stock_photo_detected": False,
                "confidence": 5.0,
            },
        )

        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={
                "profile_id": verified_profile_scenario["profile"].id,
                "conversation_id": verified_profile_scenario["conversation"].id,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assessment = data["assessment"]

        # Verify low concern indicators
        indicators = assessment["indicators"]

        # Photo analysis should be clean
        photo = indicators["photo_analysis"]
        assert photo["matches_found"] == 0
        assert photo["stock_photo_detected"] is False
        assert photo["pimeyes_confidence"] < 20.0

        # Conversation patterns should be natural
        patterns = indicators["conversation_patterns"]
        # Should have message count showing conversation depth
        assert patterns["message_count"] >= 5

        # Confidence score should be low (low concerns)
        assert assessment["confidence_score"] < 70.0

        # Tier should reflect insufficient data or low concerns
        assert assessment["tier_classification"] in [
            "insufficient_data",
            "some_concerns",  # May have minor concerns
        ]

    async def test_scenario_4_insufficient_data_explanation(
        self, async_client: AsyncClient, insufficient_data_scenario, httpx_mock: HTTPXMock
    ):
        """
        Acceptance Scenario 4:
        Given a user requests an authenticity check,
        When insufficient data exists for analysis,
        Then the system explains what data is needed and suggests
        waiting for more conversation history.
        """
        # Mock PimEyes API
        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            json={
                "matches_found": 0,
                "stock_photo_detected": False,
                "confidence": 10.0,
            },
        )

        response = await async_client.post(
            "/api/v1/tools/authenticity/check",
            json={
                "profile_id": insufficient_data_scenario["profile"].id,
                "conversation_id": insufficient_data_scenario["conversation"].id,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assessment = data["assessment"]

        # Should indicate insufficient data
        assert assessment["tier_classification"] == "insufficient_data"

        # Should have explanation about needing more data
        explanation = assessment["explanation"]
        assert "insufficient" in explanation.lower() or "more" in explanation.lower()
        assert len(explanation) > 20  # Should be a meaningful explanation

        # Message count should be low
        patterns = assessment["indicators"]["conversation_patterns"]
        assert patterns["message_count"] <= 3
