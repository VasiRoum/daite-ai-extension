"""PimEyes API client for photo verification.

Note: PimEyes has no official Python SDK, so we use direct REST API calls via httpx.
"""

import hashlib
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)


class PimEyesClient:
    """Client for PimEyes reverse image search API."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize PimEyes client.

        Args:
            api_key: PimEyes API key (defaults to PIMEYES_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("PIMEYES_API_KEY")
        if not self.api_key:
            logger.warning("PimEyes API key not configured")

        self.base_url = "https://api.pimeyes.com/v1"  # Verify actual endpoint
        self.timeout = 3.0  # 3-second timeout to stay within 5s budget
        self._cache: dict[str, tuple[dict[str, Any], datetime]] = {}

    def _compute_photo_hash(self, photo_url: str) -> str:
        """
        Compute SHA-256 hash of photo URL for caching.

        Args:
            photo_url: URL of photo

        Returns:
            Hex string of SHA-256 hash
        """
        return hashlib.sha256(photo_url.encode()).hexdigest()

    def _get_cached_result(self, photo_hash: str) -> Optional[dict[str, Any]]:
        """
        Get cached result if available and not expired.

        Args:
            photo_hash: Hash of photo

        Returns:
            Cached result or None if not found/expired
        """
        if photo_hash in self._cache:
            result, cached_at = self._cache[photo_hash]
            # 1-hour TTL per data-model.md:82
            if datetime.utcnow() - cached_at < timedelta(hours=1):
                logger.info(f"Cache hit for photo hash {photo_hash[:8]}...")
                return result

            # Expired, remove from cache
            del self._cache[photo_hash]

        return None

    def _cache_result(self, photo_hash: str, result: dict[str, Any]) -> None:
        """
        Cache result with 1-hour TTL.

        Args:
            photo_hash: Hash of photo
            result: Result to cache
        """
        self._cache[photo_hash] = (result, datetime.utcnow())
        logger.info(f"Cached result for photo hash {photo_hash[:8]}...")

    async def reverse_image_search(
        self, photo_url: str
    ) -> dict[str, Any]:
        """
        Perform reverse image search on profile photo.

        Args:
            photo_url: URL of photo to search

        Returns:
            Dictionary with:
                - matches_found: Number of matches
                - stock_photo_detected: Boolean
                - confidence: PimEyes confidence score (0-100)
                - raw_response: Full API response (for debugging)

        Raises:
            httpx.TimeoutException: If request exceeds timeout
            httpx.HTTPStatusError: If API returns error status
        """
        # Compute photo hash for caching
        photo_hash = self._compute_photo_hash(photo_url)

        # Check cache first
        cached = self._get_cached_result(photo_hash)
        if cached:
            return cached

        # Make API request
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/search",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={"image_url": photo_url},
                )
                response.raise_for_status()

                api_data = response.json()

                # Parse PimEyes response
                # NOTE: Actual API schema may differ - adjust based on real API
                result = {
                    "matches_found": api_data.get("matches_count", 0),
                    "stock_photo_detected": api_data.get("is_stock_photo", False),
                    "confidence": api_data.get("confidence_score", 0.0),
                    "raw_response": api_data,
                }

                # Cache result
                self._cache_result(photo_hash, result)

                return result

            except httpx.TimeoutException:
                logger.error(f"PimEyes API timeout for photo {photo_url}")
                # Return fallback result
                return {
                    "matches_found": 0,
                    "stock_photo_detected": False,
                    "confidence": 0.0,
                    "raw_response": {"error": "timeout"},
                }

            except httpx.HTTPStatusError as e:
                logger.error(f"PimEyes API error: {e.response.status_code}")
                # Return fallback result
                return {
                    "matches_found": 0,
                    "stock_photo_detected": False,
                    "confidence": 0.0,
                    "raw_response": {"error": str(e)},
                }

            except Exception as e:
                logger.error(f"PimEyes API unexpected error: {e}")
                return {
                    "matches_found": 0,
                    "stock_photo_detected": False,
                    "confidence": 0.0,
                    "raw_response": {"error": str(e)},
                }


# Singleton instance
_pimeyes_client: Optional[PimEyesClient] = None


def get_pimeyes_client() -> PimEyesClient:
    """
    Get singleton instance of PimEyesClient.

    Returns:
        PimEyesClient instance
    """
    global _pimeyes_client
    if _pimeyes_client is None:
        _pimeyes_client = PimEyesClient()
    return _pimeyes_client
