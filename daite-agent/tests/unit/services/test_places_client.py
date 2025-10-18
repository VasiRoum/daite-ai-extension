"""Unit tests for Google Places API client.

Tests PlacesClient in isolation with mocked API responses:
- Nearby search functionality
- Place details fetching
- Interest-to-type mapping
- Distance calculations
- Caching behavior
- Error handling
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import HTTPStatusError, Response

from src.services.places_client import PlacesClient


@pytest.fixture
def places_client():
    """Create a PlacesClient instance for testing."""
    return PlacesClient(api_key="test-api-key")


@pytest.fixture
def mock_nearby_search_response():
    """Mock Google Places nearby search API response."""
    return {
        "results": [
            {
                "place_id": "ChIJ123",
                "name": "Great Coffee Shop",
                "vicinity": "123 Main St, New York",
                "geometry": {"location": {"lat": 40.7128, "lng": -74.0060}},
                "rating": 4.5,
                "price_level": 2,
                "opening_hours": {"open_now": True},
                "types": ["cafe", "food"],
            },
            {
                "place_id": "ChIJ456",
                "name": "Nice Restaurant",
                "vicinity": "456 Broadway, New York",
                "geometry": {"location": {"lat": 40.7130, "lng": -74.0062}},
                "rating": 4.2,
                "price_level": 3,
                "opening_hours": {"open_now": False},
                "types": ["restaurant", "food"],
            },
        ],
        "status": "OK",
    }


@pytest.fixture
def mock_place_details_response():
    """Mock Google Places place details API response."""
    return {
        "result": {
            "place_id": "ChIJ123",
            "name": "Great Coffee Shop",
            "formatted_address": "123 Main St, New York, NY 10001",
            "geometry": {"location": {"lat": 40.7128, "lng": -74.0060}},
            "rating": 4.5,
            "price_level": 2,
            "opening_hours": {"open_now": True},
            "photos": [
                {
                    "photo_reference": "photo123",
                    "height": 1000,
                    "width": 1500,
                }
            ],
        },
        "status": "OK",
    }


class TestPlacesClientNearbySearch:
    """Test nearby search functionality."""

    @pytest.mark.asyncio
    async def test_nearby_search_success(self, places_client, mock_nearby_search_response):
        """Test successful nearby search."""
        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_nearby_search_response
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response

            results = await places_client.nearby_search(
                latitude=40.7128,
                longitude=-74.0060,
                radius=5000,
                place_types=["cafe"],
            )

            assert len(results) == 2
            assert results[0]["place_id"] == "ChIJ123"
            assert results[0]["name"] == "Great Coffee Shop"
            assert results[0]["rating"] == 4.5
            assert results[0]["price_level"] == 2
            assert results[0]["is_open_now"] is True

            # Verify API was called with correct parameters
            mock_get.assert_called_once()
            call_kwargs = mock_get.call_args[1]
            assert "params" in call_kwargs
            params = call_kwargs["params"]
            assert params["location"] == "40.7128,-74.0060"
            assert params["radius"] == 5000
            assert params["type"] == "cafe"

    @pytest.mark.asyncio
    async def test_nearby_search_empty_results(self, places_client):
        """Test nearby search with no results."""
        empty_response = {"results": [], "status": "ZERO_RESULTS"}

        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = empty_response
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response

            results = await places_client.nearby_search(
                latitude=40.7128,
                longitude=-74.0060,
                radius=5000,
                place_types=["cafe"],
            )

            assert len(results) == 0

    @pytest.mark.asyncio
    async def test_nearby_search_api_error(self, places_client):
        """Test handling of API errors."""
        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.raise_for_status.side_effect = HTTPStatusError(
                "Bad Request", request=MagicMock(), response=mock_response
            )
            mock_get.return_value = mock_response

            with pytest.raises(Exception):
                await places_client.nearby_search(
                    latitude=40.7128,
                    longitude=-74.0060,
                    radius=5000,
                    place_types=["cafe"],
                )

    @pytest.mark.asyncio
    async def test_nearby_search_handles_missing_fields(self, places_client):
        """Test handling of places with missing optional fields."""
        response_with_missing = {
            "results": [
                {
                    "place_id": "ChIJ789",
                    "name": "Minimal Place",
                    "vicinity": "789 Street",
                    "geometry": {"location": {"lat": 40.7128, "lng": -74.0060}},
                    # No rating, price_level, opening_hours
                    "types": ["cafe"],
                }
            ],
            "status": "OK",
        }

        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = response_with_missing
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response

            results = await places_client.nearby_search(
                latitude=40.7128,
                longitude=-74.0060,
                radius=5000,
                place_types=["cafe"],
            )

            assert len(results) == 1
            place = results[0]
            assert place["place_id"] == "ChIJ789"
            assert place["rating"] is None
            assert place["price_level"] is None
            assert place["is_open_now"] is False  # Should default to False


class TestPlacesClientPlaceDetails:
    """Test place details functionality."""

    @pytest.mark.asyncio
    async def test_get_place_details_success(self, places_client, mock_place_details_response):
        """Test successful place details fetch."""
        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_place_details_response
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response

            details = await places_client.get_place_details("ChIJ123")

            assert details["place_id"] == "ChIJ123"
            assert details["name"] == "Great Coffee Shop"
            assert details["formatted_address"] == "123 Main St, New York, NY 10001"
            assert len(details["photos"]) == 1
            assert details["photos"][0]["photo_reference"] == "photo123"

    @pytest.mark.asyncio
    async def test_get_place_details_caching(self, places_client, mock_place_details_response):
        """Test that place details are cached."""
        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_place_details_response
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response

            # First call should hit API
            details1 = await places_client.get_place_details("ChIJ123")
            assert mock_get.call_count == 1

            # Second call should use cache
            details2 = await places_client.get_place_details("ChIJ123")
            assert mock_get.call_count == 1  # Should not call API again

            assert details1 == details2

    @pytest.mark.asyncio
    async def test_get_place_details_not_found(self, places_client):
        """Test handling of place not found."""
        error_response = {"status": "NOT_FOUND"}

        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = error_response
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response

            details = await places_client.get_place_details("nonexistent")
            assert details is None


class TestInterestMapping:
    """Test interest-to-place-type mapping."""

    def test_map_coffee_interests(self, places_client):
        """Test mapping coffee-related interests."""
        interests = ["coffee", "espresso", "latte"]
        types = places_client._map_interests_to_types(interests)

        assert "cafe" in types

    def test_map_food_interests(self, places_client):
        """Test mapping food-related interests."""
        interests = ["dinner", "food", "eating"]
        types = places_client._map_interests_to_types(interests)

        assert "restaurant" in types

    def test_map_music_interests(self, places_client):
        """Test mapping music-related interests."""
        interests = ["music", "concert", "live music"]
        types = places_client._map_interests_to_types(interests)

        assert "night_club" in types or "bar" in types

    def test_map_outdoor_interests(self, places_client):
        """Test mapping outdoor interests."""
        interests = ["hiking", "park", "outdoors"]
        types = places_client._map_interests_to_types(interests)

        assert "park" in types

    def test_map_multiple_diverse_interests(self, places_client):
        """Test mapping multiple diverse interests."""
        interests = ["coffee", "music", "art"]
        types = places_client._map_interests_to_types(interests)

        # Should include multiple types
        assert len(types) >= 2
        assert "cafe" in types  # From coffee

    def test_default_types_when_no_interests(self, places_client):
        """Test default venue types when no specific interests."""
        interests = []
        types = places_client._map_interests_to_types(interests)

        # Should return safe first-date venues
        assert len(types) > 0
        default_types = {"cafe", "restaurant", "park"}
        assert any(t in types for t in default_types)

    def test_unknown_interests_get_defaults(self, places_client):
        """Test that unknown interests fall back to defaults."""
        interests = ["quantum_physics", "underwater_basket_weaving"]
        types = places_client._map_interests_to_types(interests)

        # Should still return default safe venues
        assert len(types) > 0


class TestDistanceCalculation:
    """Test Haversine distance calculations."""

    def test_calculate_distance_same_point(self, places_client):
        """Test distance between same coordinates."""
        distance = places_client.calculate_distance(
            40.7128, -74.0060, 40.7128, -74.0060
        )
        assert distance == 0

    def test_calculate_distance_nearby_points(self, places_client):
        """Test distance between nearby coordinates."""
        # Times Square to Central Park (approximately 2.5 km)
        distance = places_client.calculate_distance(
            40.7589, -73.9851,  # Times Square
            40.7829, -73.9654,  # Central Park
        )

        # Should be approximately 2500 meters
        assert 2000 < distance < 3000

    def test_calculate_distance_cross_country(self, places_client):
        """Test distance between far apart coordinates."""
        # NYC to LA (approximately 4000 km)
        distance = places_client.calculate_distance(
            40.7128, -74.0060,  # NYC
            34.0522, -118.2437,  # LA
        )

        # Should be approximately 4,000,000 meters
        assert 3_500_000 < distance < 4_500_000

    def test_calculate_distance_negative_coordinates(self, places_client):
        """Test distance with negative longitude coordinates."""
        distance = places_client.calculate_distance(
            51.5074, -0.1278,  # London
            48.8566, 2.3522,   # Paris
        )

        # London to Paris is approximately 340 km
        assert 300_000 < distance < 380_000


class TestCachingBehavior:
    """Test caching functionality."""

    @pytest.mark.asyncio
    async def test_search_results_caching(self, places_client, mock_nearby_search_response):
        """Test that search results are cached."""
        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_nearby_search_response
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response

            # First call
            results1 = await places_client.nearby_search(
                latitude=40.7128,
                longitude=-74.0060,
                radius=5000,
                place_types=["cafe"],
            )

            # Second call with same parameters
            results2 = await places_client.nearby_search(
                latitude=40.7128,
                longitude=-74.0060,
                radius=5000,
                place_types=["cafe"],
            )

            # API should only be called once due to caching
            assert mock_get.call_count == 1
            assert results1 == results2

    @pytest.mark.asyncio
    async def test_different_parameters_bypass_cache(self, places_client, mock_nearby_search_response):
        """Test that different search parameters bypass cache."""
        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_nearby_search_response
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response

            # First call
            await places_client.nearby_search(
                latitude=40.7128,
                longitude=-74.0060,
                radius=5000,
                place_types=["cafe"],
            )

            # Second call with different location
            await places_client.nearby_search(
                latitude=40.7589,  # Different latitude
                longitude=-73.9851,
                radius=5000,
                place_types=["cafe"],
            )

            # Should call API twice (different parameters)
            assert mock_get.call_count == 2
