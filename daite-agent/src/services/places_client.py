"""Google Places API client for venue recommendations."""

import logging
import os
from datetime import datetime, timedelta
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)


class PlacesClient:
    """
    Google Places API client with caching.

    Provides venue search functionality with:
    - Nearby search based on location and interests
    - Place details retrieval
    - Caching (venue details: 24h, nearby search: 1h)
    - Interest to place type mapping
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Places client.

        Args:
            api_key: Google Places API key (defaults to env var)
        """
        self.api_key = api_key or os.getenv("GOOGLE_PLACES_API_KEY")
        self.base_url = "https://maps.googleapis.com/maps/api/place"
        self.timeout = 8.0  # 8-second timeout for 10s total budget

        # Caching
        self._venue_cache: dict[str, tuple[dict[str, Any], datetime]] = {}
        self._search_cache: dict[str, tuple[list[dict[str, Any]], datetime]] = {}

    async def get_nearby_venues(
        self,
        lat: float,
        lon: float,
        interests: list[str],
        radius_meters: int = 5000,
        open_now: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Search for nearby venues based on location and interests.

        Args:
            lat: Latitude coordinate
            lon: Longitude coordinate
            interests: List of conversation interests
            radius_meters: Search radius (default 5000m / 5km)
            open_now: Only return venues currently open (default True)

        Returns:
            List of venue dictionaries with place details
        """
        # Check cache first
        cache_key = f"{lat}:{lon}:{radius_meters}:{sorted(interests)}"
        cached = self._get_cached_search(cache_key)
        if cached:
            logger.info(f"Returning cached search results for {cache_key}")
            return cached

        # Map interests to Google Places types
        place_types = self._map_interests_to_types(interests)

        # Perform searches for each place type
        all_venues = []
        for place_type in place_types:
            venues = await self._nearby_search(
                lat, lon, radius_meters, place_type, open_now
            )
            all_venues.extend(venues)

        # Deduplicate by place_id
        unique_venues = {v["place_id"]: v for v in all_venues}.values()
        venues_list = list(unique_venues)

        # Cache results
        self._cache_search(cache_key, venues_list)

        logger.info(f"Found {len(venues_list)} unique venues for {cache_key}")
        return venues_list

    async def get_place_details(self, place_id: str) -> dict[str, Any]:
        """
        Get detailed information about a specific place.

        Args:
            place_id: Google Places place identifier

        Returns:
            Place details dictionary
        """
        # Check cache first
        cached = self._get_cached_venue(place_id)
        if cached:
            logger.info(f"Returning cached venue details for {place_id}")
            return cached

        # Fetch from API
        params = {
            "place_id": place_id,
            "fields": "name,formatted_address,geometry,rating,price_level,opening_hours,photos,types",
            "key": self.api_key,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/details/json", params=params
                )
                response.raise_for_status()
                data = response.json()

                if data.get("status") == "OK":
                    result = data.get("result", {})
                    self._cache_venue(place_id, result)
                    return result
                else:
                    logger.error(f"Places API error: {data.get('status')}")
                    return {}

            except Exception as e:
                logger.error(f"Failed to fetch place details: {e}", exc_info=True)
                return {}

    async def _nearby_search(
        self,
        lat: float,
        lon: float,
        radius: int,
        place_type: str,
        open_now: bool,
    ) -> list[dict[str, Any]]:
        """
        Perform nearby search for a specific place type.

        Args:
            lat: Latitude
            lon: Longitude
            radius: Search radius in meters
            place_type: Google Places type (e.g., "cafe", "restaurant")
            open_now: Only return currently open venues

        Returns:
            List of place results
        """
        params = {
            "location": f"{lat},{lon}",
            "radius": radius,
            "type": place_type,
            "key": self.api_key,
        }

        if open_now:
            params["opennow"] = "true"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/nearbysearch/json", params=params
                )
                response.raise_for_status()
                data = response.json()

                if data.get("status") == "OK":
                    results = data.get("results", [])
                    # Enrich with distance calculation
                    enriched = [
                        self._enrich_venue_data(venue, lat, lon) for venue in results
                    ]
                    return enriched[:10]  # Limit to top 10 per type
                else:
                    logger.warning(
                        f"Nearby search returned status: {data.get('status')}"
                    )
                    return []

            except Exception as e:
                logger.error(f"Nearby search failed: {e}", exc_info=True)
                return []

    def _enrich_venue_data(
        self, venue: dict[str, Any], user_lat: float, user_lon: float
    ) -> dict[str, Any]:
        """
        Enrich venue data with calculated distance.

        Args:
            venue: Raw venue data from Places API
            user_lat: User latitude
            user_lon: User longitude

        Returns:
            Enriched venue dictionary
        """
        # Calculate distance using Haversine formula
        venue_lat = venue.get("geometry", {}).get("location", {}).get("lat", 0)
        venue_lon = venue.get("geometry", {}).get("location", {}).get("lng", 0)

        distance_meters = self._calculate_distance(
            user_lat, user_lon, venue_lat, venue_lon
        )

        return {
            "place_id": venue.get("place_id", ""),
            "name": venue.get("name", ""),
            "address": venue.get("vicinity", ""),
            "distance_meters": distance_meters,
            "rating": venue.get("rating"),
            "price_level": venue.get("price_level"),
            "is_open_now": venue.get("opening_hours", {}).get("open_now", False),
            "types": venue.get("types", []),
            "photo_reference": venue.get("photos", [{}])[0].get("photo_reference")
            if venue.get("photos")
            else None,
        }

    def _map_interests_to_types(self, interests: list[str]) -> list[str]:
        """
        Map conversation interests to Google Places types.

        Args:
            interests: List of detected interests from conversation

        Returns:
            List of Google Places types to search
        """
        interest_mapping = {
            "coffee": ["cafe"],
            "cafe": ["cafe"],
            "music": ["night_club", "bar"],
            "concert": ["night_club"],
            "food": ["restaurant"],
            "dinner": ["restaurant"],
            "lunch": ["restaurant"],
            "breakfast": ["cafe", "bakery"],
            "drink": ["bar", "cafe"],
            "drinks": ["bar"],
            "active": ["gym", "park"],
            "park": ["park"],
            "outdoor": ["park"],
            "movie": ["movie_theater"],
            "film": ["movie_theater"],
            "art": ["art_gallery", "museum"],
            "museum": ["museum"],
            "game": ["bowling_alley", "amusement_park"],
            "bowl": ["bowling_alley"],
        }

        # Collect place types based on interests
        place_types = set()
        for interest in interests:
            interest_lower = interest.lower()
            if interest_lower in interest_mapping:
                place_types.update(interest_mapping[interest_lower])

        # Default to safe first-date venues if no interests matched
        if not place_types:
            place_types = {"cafe", "restaurant", "park"}

        return list(place_types)

    def _calculate_distance(
        self, lat1: float, lon1: float, lat2: float, lon2: float
    ) -> int:
        """
        Calculate distance between two coordinates using Haversine formula.

        Args:
            lat1: Starting latitude
            lon1: Starting longitude
            lat2: Ending latitude
            lon2: Ending longitude

        Returns:
            Distance in meters
        """
        from math import asin, cos, radians, sin, sqrt

        # Earth radius in meters
        R = 6371000

        # Convert to radians
        lat1_rad = radians(lat1)
        lat2_rad = radians(lat2)
        delta_lat = radians(lat2 - lat1)
        delta_lon = radians(lon2 - lon1)

        # Haversine formula
        a = (
            sin(delta_lat / 2) ** 2
            + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
        )
        c = 2 * asin(sqrt(a))

        return int(R * c)

    def _get_cached_venue(self, place_id: str) -> Optional[dict[str, Any]]:
        """Get cached venue details if not expired (24h TTL)."""
        if place_id in self._venue_cache:
            venue_data, cached_time = self._venue_cache[place_id]
            if datetime.utcnow() - cached_time < timedelta(hours=24):
                return venue_data
        return None

    def _cache_venue(self, place_id: str, venue_data: dict[str, Any]) -> None:
        """Cache venue details with 24h TTL."""
        self._venue_cache[place_id] = (venue_data, datetime.utcnow())

    def _get_cached_search(self, cache_key: str) -> Optional[list[dict[str, Any]]]:
        """Get cached search results if not expired (1h TTL)."""
        if cache_key in self._search_cache:
            results, cached_time = self._search_cache[cache_key]
            if datetime.utcnow() - cached_time < timedelta(hours=1):
                return results
        return None

    def _cache_search(self, cache_key: str, results: list[dict[str, Any]]) -> None:
        """Cache search results with 1h TTL."""
        self._search_cache[cache_key] = (results, datetime.utcnow())


# Singleton instance
_places_client: Optional[PlacesClient] = None


def get_places_client() -> PlacesClient:
    """Get singleton Places client instance."""
    global _places_client
    if _places_client is None:
        _places_client = PlacesClient()
    return _places_client
