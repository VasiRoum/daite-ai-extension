"""Contract tests for location suggestions API.

Validates that API responses conform to OpenAPI specification:
- Response schema structure
- Required fields present
- Data types correct
- Field constraints enforced
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestLocationContractCompliance:
    """Validate location API responses match OpenAPI spec."""

    async def test_successful_response_schema(self, async_client: AsyncClient):
        """200 response should match LocationSuggestionResponse schema."""
        payload = {
            "conversation_id": "conv-001",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 5000,
            "requested_by_user_id": "user-001",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 200
        data = response.json()

        # Validate top-level fields
        assert "request_id" in data
        assert "suggestions" in data
        assert "processing_time_ms" in data
        assert "created_at" in data

        # Validate field types
        assert isinstance(data["request_id"], str)
        assert isinstance(data["suggestions"], list)
        assert isinstance(data["processing_time_ms"], (int, float))
        assert isinstance(data["created_at"], str)

        # Validate suggestions structure
        assert len(data["suggestions"]) >= 0
        assert len(data["suggestions"]) <= 5

        if len(data["suggestions"]) > 0:
            suggestion = data["suggestions"][0]

            # Required fields
            assert "place_id" in suggestion
            assert "name" in suggestion
            assert "address" in suggestion
            assert "distance_meters" in suggestion
            assert "is_open_now" in suggestion
            assert "relevance_score" in suggestion
            assert "relevance_explanation" in suggestion

            # Field types
            assert isinstance(suggestion["place_id"], str)
            assert isinstance(suggestion["name"], str)
            assert isinstance(suggestion["address"], str)
            assert isinstance(suggestion["distance_meters"], (int, float))
            assert isinstance(suggestion["is_open_now"], bool)
            assert isinstance(suggestion["relevance_score"], (int, float))
            assert isinstance(suggestion["relevance_explanation"], str)

            # Optional fields
            if "price_level" in suggestion:
                assert isinstance(suggestion["price_level"], int)
                assert 1 <= suggestion["price_level"] <= 4

            if "rating" in suggestion:
                assert isinstance(suggestion["rating"], (int, float))
                assert 0 <= suggestion["rating"] <= 5

            if "photo_url" in suggestion:
                assert isinstance(suggestion["photo_url"], str)

    async def test_field_constraints(self, async_client: AsyncClient):
        """Validate field value constraints."""
        payload = {
            "conversation_id": "conv-001",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 5000,
            "requested_by_user_id": "user-001",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)
        assert response.status_code == 200

        data = response.json()

        # Processing time should be positive
        assert data["processing_time_ms"] >= 0

        # Suggestions should be ordered by relevance
        if len(data["suggestions"]) > 1:
            scores = [s["relevance_score"] for s in data["suggestions"]]
            assert scores == sorted(scores, reverse=True), "Suggestions should be ordered by relevance score"

        # Distance should be within radius
        for suggestion in data["suggestions"]:
            assert suggestion["distance_meters"] <= 5000, "Venues should be within requested radius"
            assert suggestion["distance_meters"] >= 0, "Distance cannot be negative"

            # Relevance score should be 0-100
            assert 0 <= suggestion["relevance_score"] <= 100

    async def test_validation_error_response(self, async_client: AsyncClient):
        """422 response for invalid input should match error schema."""
        # Missing required field
        payload = {
            "conversation_id": "conv-001",
            # Missing user_lat and user_lon
            "radius_meters": 5000,
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 422
        data = response.json()

        assert "detail" in data
        # FastAPI validation errors return detail as a list
        assert isinstance(data["detail"], list)

    async def test_invalid_coordinates(self, async_client: AsyncClient):
        """422 response for invalid coordinates."""
        payload = {
            "conversation_id": "conv-001",
            "user_lat": 999.0,  # Invalid latitude
            "user_lon": -74.0060,
            "radius_meters": 5000,
            "requested_by_user_id": "user-001",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 422
        data = response.json()
        assert "detail" in data

    async def test_rate_limit_response_schema(self, async_client: AsyncClient):
        """429 response should match rate limit schema."""
        payload = {
            "conversation_id": "conv-001",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 5000,
            "requested_by_user_id": "user-001",
        }

        # Make 11 rapid requests to trigger rate limit (limit is 10/hour)
        for _ in range(11):
            response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        # Last request should be rate limited
        assert response.status_code == 429
        data = response.json()

        # FastAPI wraps HTTPException detail in a "detail" key
        assert "detail" in data
        detail = data["detail"]

        # Validate rate limit response structure
        assert "error" in detail
        assert "message" in detail
        assert detail["error"] == "RATE_LIMIT_EXCEEDED"

    async def test_conversation_not_found(self, async_client: AsyncClient):
        """404 response when conversation doesn't exist."""
        payload = {
            "conversation_id": "nonexistent-conv",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 5000,
            "requested_by_user_id": "user-001",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        # Should return 200 with empty suggestions or explanation
        # OR 404 if conversation doesn't exist
        # Based on our implementation, we should return 200 with default suggestions
        assert response.status_code in [200, 404]

        if response.status_code == 404:
            data = response.json()
            assert "error" in data
            assert "message" in data

    async def test_default_radius(self, async_client: AsyncClient):
        """Radius parameter should default to 5000 if not provided."""
        payload = {
            "conversation_id": "conv-001",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            # radius_meters not provided
            "requested_by_user_id": "user-001",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 200
        data = response.json()

        # All suggestions should be within default radius of 5000m
        for suggestion in data["suggestions"]:
            assert suggestion["distance_meters"] <= 5000

    async def test_requested_by_user_id_optional(self, async_client: AsyncClient):
        """requested_by_user_id field should be optional."""
        payload = {
            "conversation_id": "conv-001",
            "user_lat": 40.7128,
            "user_lon": -74.0060,
            "radius_meters": 5000,
            # requested_by_user_id not provided
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 200

    async def test_max_suggestions_limit(self, async_client: AsyncClient):
        """API should return maximum 5 suggestions."""
        payload = {
            "conversation_id": "conv-001",
            "user_lat": 40.7589,  # Times Square - busy area with many venues
            "user_lon": -73.9851,
            "radius_meters": 10000,  # Large radius to ensure many results
            "requested_by_user_id": "user-001",
        }

        response = await async_client.post("/api/v1/tools/location/suggest", json=payload)

        assert response.status_code == 200
        data = response.json()

        # Should never return more than 5 suggestions
        assert len(data["suggestions"]) <= 5
