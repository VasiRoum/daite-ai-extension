"""Integration tests for location suggestions workflow.

Tests the complete flow from request to response including:
- Interest extraction from conversation
- Google Places API integration
- Relevance scoring
- Distance calculations
- Response formatting
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.conversation import Conversation
from src.models.message import Message
from src.models.profile import Profile
from src.models.user import User


@pytest.mark.asyncio
class TestLocationSuggestionWorkflow:
    """Integration tests for location suggestion scenarios."""

    async def test_scenario_1_coffee_date_suggestion(
        self, async_client: AsyncClient, test_db_session: AsyncSession
    ):
        """
        Scenario 1: User and match discuss coffee
        Expected: Returns nearby coffee shops with high relevance
        """
        # Setup test data
        user = User(
            user_id="user-001",
            email="test@example.com",
            name="Test User",
        )
        profile = Profile(
            profile_id="profile-001",
            user_id="user-001",
            bio="Coffee enthusiast",
        )
        conversation = Conversation(
            conversation_id="conv-001",
            user1_id="user-001",
            user2_id="user-002",
        )

        test_db_session.add_all([user, profile, conversation])
        await test_db_session.commit()

        # Add messages discussing coffee
        messages = [
            Message(
                message_id="msg-001",
                conversation_id="conv-001",
                sender_id="user-001",
                content="I love trying new coffee places!",
            ),
            Message(
                message_id="msg-002",
                conversation_id="conv-001",
                sender_id="user-002",
                content="Me too! We should grab coffee sometime.",
            ),
            Message(
                message_id="msg-003",
                conversation_id="conv-001",
                sender_id="user-001",
                content="That sounds great! I know some good cafes around here.",
            ),
        ]
        test_db_session.add_all(messages)
        await test_db_session.commit()

        # Make location suggestion request
        payload = {
            "conversation_id": "conv-001",
            "user_lat": 40.7128,  # NYC coordinates
            "user_lon": -74.0060,
            "radius_meters": 3000,
            "requested_by_user_id": "user-001",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 200
        data = response.json()

        # Should have suggestions
        assert len(data["suggestions"]) > 0
        assert len(data["suggestions"]) <= 5

        # At least one suggestion should be a cafe
        suggestion_types = []
        for suggestion in data["suggestions"]:
            assert suggestion["distance_meters"] <= 3000
            assert suggestion["relevance_score"] > 0
            assert len(suggestion["relevance_explanation"]) > 0

            # Check if relevance explanation mentions coffee/cafe
            explanation = suggestion["relevance_explanation"].lower()
            if "coffee" in explanation or "cafe" in explanation:
                suggestion_types.append("cafe")

        # Should have at least one cafe suggestion
        assert "cafe" in suggestion_types, "Should suggest cafes when conversation mentions coffee"

    async def test_scenario_2_diverse_interests(
        self, async_client: AsyncClient, test_db_session: AsyncSession
    ):
        """
        Scenario 2: Conversation mentions multiple interests (food, music, art)
        Expected: Returns diverse venue types with balanced scoring
        """
        # Setup test data
        user = User(user_id="user-003", email="user3@example.com", name="User 3")
        profile = Profile(profile_id="profile-003", user_id="user-003", bio="Foodie and music lover")
        conversation = Conversation(
            conversation_id="conv-003",
            user1_id="user-003",
            user2_id="user-004",
        )

        test_db_session.add_all([user, profile, conversation])
        await test_db_session.commit()

        # Messages with diverse interests
        messages = [
            Message(
                message_id="msg-101",
                conversation_id="conv-003",
                sender_id="user-003",
                content="I love trying new restaurants and checking out live music venues.",
            ),
            Message(
                message_id="msg-102",
                conversation_id="conv-003",
                sender_id="user-004",
                content="That's cool! I'm also into art galleries and museums.",
            ),
        ]
        test_db_session.add_all(messages)
        await test_db_session.commit()

        # Make request
        payload = {
            "conversation_id": "conv-003",
            "user_lat": 40.7589,  # Times Square
            "user_lon": -73.9851,
            "radius_meters": 5000,
            "requested_by_user_id": "user-003",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 200
        data = response.json()

        assert len(data["suggestions"]) > 0

        # Check for diversity in suggestions
        explanations = [s["relevance_explanation"].lower() for s in data["suggestions"]]
        combined_text = " ".join(explanations)

        # Should mention at least 2 different interest areas
        interest_mentions = 0
        if "food" in combined_text or "restaurant" in combined_text:
            interest_mentions += 1
        if "music" in combined_text or "live" in combined_text:
            interest_mentions += 1
        if "art" in combined_text or "gallery" in combined_text or "museum" in combined_text:
            interest_mentions += 1

        assert interest_mentions >= 2, "Should provide diverse suggestions based on multiple interests"

    async def test_scenario_3_no_conversation_context(
        self, async_client: AsyncClient, test_db_session: AsyncSession
    ):
        """
        Scenario 3: New conversation with minimal messages
        Expected: Returns safe first-date venues (cafes, restaurants, parks)
        """
        # Setup test data
        user = User(user_id="user-005", email="user5@example.com", name="User 5")
        conversation = Conversation(
            conversation_id="conv-005",
            user1_id="user-005",
            user2_id="user-006",
        )

        test_db_session.add_all([user, conversation])
        await test_db_session.commit()

        # Just one generic message
        message = Message(
            message_id="msg-201",
            conversation_id="conv-005",
            sender_id="user-005",
            content="Hi there!",
        )
        test_db_session.add(message)
        await test_db_session.commit()

        # Make request
        payload = {
            "conversation_id": "conv-005",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 5000,
            "requested_by_user_id": "user-005",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 200
        data = response.json()

        # Should still return suggestions even without specific interests
        assert len(data["suggestions"]) > 0

        # All suggestions should have reasonable relevance scores
        for suggestion in data["suggestions"]:
            assert suggestion["relevance_score"] >= 30, "Default venues should have decent relevance"
            assert suggestion["distance_meters"] <= 5000

    async def test_scenario_4_sorting_by_relevance(
        self, async_client: AsyncClient, test_db_session: AsyncSession
    ):
        """
        Scenario 4: Verify suggestions are sorted by relevance score
        Expected: Highest relevance venues appear first
        """
        # Setup test data
        user = User(user_id="user-007", email="user7@example.com", name="User 7")
        conversation = Conversation(
            conversation_id="conv-007",
            user1_id="user-007",
            user2_id="user-008",
        )

        test_db_session.add_all([user, conversation])
        await test_db_session.commit()

        messages = [
            Message(
                message_id="msg-301",
                conversation_id="conv-007",
                sender_id="user-007",
                content="I'm really into specialty coffee and artisan cafes.",
            ),
        ]
        test_db_session.add_all(messages)
        await test_db_session.commit()

        # Make request
        payload = {
            "conversation_id": "conv-007",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 5000,
            "requested_by_user_id": "user-007",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 200
        data = response.json()

        if len(data["suggestions"]) > 1:
            scores = [s["relevance_score"] for s in data["suggestions"]]
            # Verify descending order
            for i in range(len(scores) - 1):
                assert scores[i] >= scores[i + 1], "Suggestions should be sorted by relevance (descending)"

    async def test_scenario_5_distance_filtering(
        self, async_client: AsyncClient, test_db_session: AsyncSession
    ):
        """
        Scenario 5: Request with small radius
        Expected: Only returns venues within specified radius
        """
        # Setup test data
        user = User(user_id="user-009", email="user9@example.com", name="User 9")
        conversation = Conversation(
            conversation_id="conv-009",
            user1_id="user-009",
            user2_id="user-010",
        )

        test_db_session.add_all([user, conversation])
        await test_db_session.commit()

        message = Message(
            message_id="msg-401",
            conversation_id="conv-009",
            sender_id="user-009",
            content="Let's meet up nearby!",
        )
        test_db_session.add(message)
        await test_db_session.commit()

        # Make request with small radius
        payload = {
            "conversation_id": "conv-009",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 1000,  # Only 1km radius
            "requested_by_user_id": "user-009",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 200
        data = response.json()

        # All suggestions must be within 1000m
        for suggestion in data["suggestions"]:
            assert (
                suggestion["distance_meters"] <= 1000
            ), f"Venue at {suggestion['distance_meters']}m exceeds 1000m radius"

    async def test_scenario_6_response_time_requirement(
        self, async_client: AsyncClient, test_db_session: AsyncSession
    ):
        """
        Scenario 6: Verify response time is acceptable
        Expected: Completes within 3 seconds (API timeout requirement)
        """
        import time

        # Setup test data
        user = User(user_id="user-011", email="user11@example.com", name="User 11")
        conversation = Conversation(
            conversation_id="conv-011",
            user1_id="user-011",
            user2_id="user-012",
        )

        test_db_session.add_all([user, conversation])
        await test_db_session.commit()

        message = Message(
            message_id="msg-501",
            conversation_id="conv-011",
            sender_id="user-011",
            content="Let's grab dinner!",
        )
        test_db_session.add(message)
        await test_db_session.commit()

        # Measure request time
        start_time = time.time()

        payload = {
            "conversation_id": "conv-011",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 5000,
            "requested_by_user_id": "user-011",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        elapsed_time = time.time() - start_time

        assert response.status_code == 200
        assert elapsed_time < 3.0, f"Request took {elapsed_time:.2f}s, should complete within 3s"

        # Also check reported processing time
        data = response.json()
        assert data["processing_time_ms"] < 3000

    async def test_nonexistent_conversation(self, async_client: AsyncClient):
        """Test handling of nonexistent conversation."""
        payload = {
            "conversation_id": "nonexistent-conv",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 5000,
            "requested_by_user_id": "user-001",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        # Should handle gracefully - either 200 with default suggestions or 404
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            # Should still provide suggestions with generic explanation
            assert "suggestions" in data
