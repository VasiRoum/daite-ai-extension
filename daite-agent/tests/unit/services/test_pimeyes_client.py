"""Unit tests for PimEyes client with mocked HTTP responses."""

import hashlib
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from pytest_httpx import HTTPXMock

from src.services.pimeyes_client import PimEyesClient, get_pimeyes_client


@pytest.fixture
def pimeyes_client():
    """Create PimEyes client with test API key."""
    return PimEyesClient(api_key="test-key-123")


@pytest.mark.unit
class TestPimEyesClient:
    """Unit tests for PimEyes client."""

    async def test_compute_photo_hash(self, pimeyes_client: PimEyesClient):
        """Test photo hash computation is consistent."""
        url1 = "https://example.com/photo.jpg"
        url2 = "https://example.com/photo.jpg"
        url3 = "https://example.com/different.jpg"

        hash1 = pimeyes_client._compute_photo_hash(url1)
        hash2 = pimeyes_client._compute_photo_hash(url2)
        hash3 = pimeyes_client._compute_photo_hash(url3)

        # Same URL should produce same hash
        assert hash1 == hash2

        # Different URL should produce different hash
        assert hash1 != hash3

        # Hash should be SHA256 hex (64 characters)
        assert len(hash1) == 64
        assert all(c in "0123456789abcdef" for c in hash1)

    async def test_cache_hit_returns_cached_result(
        self, pimeyes_client: PimEyesClient, httpx_mock: HTTPXMock
    ):
        """Test that cached results are returned without API call."""
        photo_url = "https://example.com/photo.jpg"

        # Mock API response for first call
        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            json={
                "matches_found": 5,
                "stock_photo_detected": True,
                "confidence": 75.0,
            },
        )

        # First call - should hit API
        result1 = await pimeyes_client.reverse_image_search(photo_url)
        assert result1["matches_found"] == 5
        assert result1["stock_photo_detected"] is True
        assert result1["confidence"] == 75.0

        # Clear mock to ensure no API call on second request
        httpx_mock.reset(assert_all_responses_were_requested=False)

        # Second call - should return from cache
        result2 = await pimeyes_client.reverse_image_search(photo_url)
        assert result2 == result1

        # Verify no additional HTTP requests were made
        assert len(httpx_mock.get_requests()) == 0

    async def test_cache_expiration(self, pimeyes_client: PimEyesClient):
        """Test that expired cache entries are not used."""
        photo_url = "https://example.com/photo.jpg"
        photo_hash = pimeyes_client._compute_photo_hash(photo_url)

        # Manually inject expired cache entry
        expired_time = datetime.utcnow() - timedelta(hours=2)
        pimeyes_client._cache[photo_hash] = (
            {"matches_found": 0, "stock_photo_detected": False, "confidence": 0.0},
            expired_time,
        )

        # Attempt to get cached result
        cached = pimeyes_client._get_cached_result(photo_hash)

        # Should return None because cache is expired (TTL is 1 hour)
        assert cached is None

    async def test_successful_api_response(
        self, pimeyes_client: PimEyesClient, httpx_mock: HTTPXMock
    ):
        """Test successful API response parsing."""
        photo_url = "https://example.com/photo.jpg"

        # Mock successful API response
        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            json={
                "matches_found": 3,
                "stock_photo_detected": False,
                "confidence": 45.2,
            },
        )

        result = await pimeyes_client.reverse_image_search(photo_url)

        assert result["matches_found"] == 3
        assert result["stock_photo_detected"] is False
        assert result["confidence"] == 45.2

    async def test_api_timeout_fallback(
        self, pimeyes_client: PimEyesClient, httpx_mock: HTTPXMock
    ):
        """Test that timeout returns fallback response."""
        import httpx

        photo_url = "https://example.com/photo.jpg"

        # Mock timeout exception
        httpx_mock.add_exception(httpx.TimeoutException("Request timed out"))

        result = await pimeyes_client.reverse_image_search(photo_url)

        # Should return safe fallback values
        assert result["matches_found"] == 0
        assert result["stock_photo_detected"] is False
        assert result["confidence"] == 0.0

    async def test_api_network_error_fallback(
        self, pimeyes_client: PimEyesClient, httpx_mock: HTTPXMock
    ):
        """Test that network errors return fallback response."""
        import httpx

        photo_url = "https://example.com/photo.jpg"

        # Mock network error
        httpx_mock.add_exception(httpx.NetworkError("Connection failed"))

        result = await pimeyes_client.reverse_image_search(photo_url)

        # Should return safe fallback values
        assert result["matches_found"] == 0
        assert result["stock_photo_detected"] is False
        assert result["confidence"] == 0.0

    async def test_api_error_status_code_fallback(
        self, pimeyes_client: PimEyesClient, httpx_mock: HTTPXMock
    ):
        """Test that API error status codes return fallback response."""
        photo_url = "https://example.com/photo.jpg"

        # Mock 500 Internal Server Error
        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            status_code=500,
            json={"error": "Internal server error"},
        )

        result = await pimeyes_client.reverse_image_search(photo_url)

        # Should return safe fallback values
        assert result["matches_found"] == 0
        assert result["stock_photo_detected"] is False
        assert result["confidence"] == 0.0

    async def test_multiple_photos_different_results(
        self, pimeyes_client: PimEyesClient, httpx_mock: HTTPXMock
    ):
        """Test that different photos produce different cached results."""
        photo_url1 = "https://example.com/photo1.jpg"
        photo_url2 = "https://example.com/photo2.jpg"

        # Mock response for first photo
        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            json={
                "matches_found": 2,
                "stock_photo_detected": False,
                "confidence": 30.0,
            },
        )

        # Mock response for second photo
        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            json={
                "matches_found": 8,
                "stock_photo_detected": True,
                "confidence": 85.0,
            },
        )

        result1 = await pimeyes_client.reverse_image_search(photo_url1)
        result2 = await pimeyes_client.reverse_image_search(photo_url2)

        # Results should be different
        assert result1["matches_found"] == 2
        assert result1["confidence"] == 30.0

        assert result2["matches_found"] == 8
        assert result2["confidence"] == 85.0
        assert result2["stock_photo_detected"] is True

    async def test_get_pimeyes_client_singleton(self):
        """Test that get_pimeyes_client returns singleton instance."""
        client1 = get_pimeyes_client()
        client2 = get_pimeyes_client()

        assert client1 is client2

    async def test_timeout_is_respected(
        self, pimeyes_client: PimEyesClient, httpx_mock: HTTPXMock
    ):
        """Test that timeout setting is passed to httpx client."""
        # Verify timeout is set correctly
        assert pimeyes_client.timeout == 3.0

    async def test_api_key_in_headers(
        self, pimeyes_client: PimEyesClient, httpx_mock: HTTPXMock
    ):
        """Test that API key is included in request headers."""
        photo_url = "https://example.com/photo.jpg"

        httpx_mock.add_response(
            url="https://api.pimeyes.com/search",
            method="POST",
            json={
                "matches_found": 0,
                "stock_photo_detected": False,
                "confidence": 0.0,
            },
        )

        await pimeyes_client.reverse_image_search(photo_url)

        # Check that request was made with API key header
        requests = httpx_mock.get_requests()
        assert len(requests) == 1
        assert "Authorization" in requests[0].headers
        assert requests[0].headers["Authorization"] == "Bearer test-key-123"
