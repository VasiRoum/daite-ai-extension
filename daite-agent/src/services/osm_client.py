"""OpenStreetMap Overpass API client for venue recommendations."""

import logging
from datetime import datetime, timedelta
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)


class OSMClient:
    """
    OpenStreetMap Overpass API client with caching.

    Provides venue search functionality using OSM data:
    - Nearby search based on location and interests
    - Place details retrieval
    - Caching (venue details: 24h, nearby search: 1h)
    - Interest to OSM amenity/tag mapping

    Uses Overpass API: https://overpass-api.de/
    No API key required - free and open source.
    """

    def __init__(self):
        """Initialize OSM client."""
        self.overpass_url = "https://overpass-api.de/api/interpreter"
        self.nominatim_url = "https://nominatim.openstreetmap.org"
        self.timeout = 8.0  # 8-second timeout for 10s total budget

        # Caching
        self._venue_cache: dict[str, tuple[dict[str, Any], datetime]] = {}
        self._search_cache: dict[str, tuple[list[dict[str, Any]], datetime]] = {}

    async def geocode_location(self, location_name: str, context_area: str = "") -> Optional[dict[str, Any]]:
        """
        Geocode a location name to coordinates using Nominatim.

        Args:
            location_name: Name of location (e.g., "Kifisia", "Syntagma Square")
            context_area: Optional context for disambiguation (e.g., "Athens, Greece")

        Returns:
            Dictionary with lat, lon, display_name, or None if not found
        """
        # Build search query with context
        query = f"{location_name}, {context_area}" if context_area else location_name

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(
                    f"{self.nominatim_url}/search",
                    params={
                        "q": query,
                        "format": "json",
                        "limit": 1,
                    },
                    headers={"User-Agent": "D-AI-TE/1.0"},
                )
                response.raise_for_status()
                results = response.json()

                if results:
                    result = results[0]
                    return {
                        "lat": float(result["lat"]),
                        "lon": float(result["lon"]),
                        "display_name": result["display_name"],
                    }
                else:
                    logger.warning(f"No geocoding results for: {query}")
                    return None

            except Exception as e:
                logger.error(f"Geocoding failed for {query}: {e}", exc_info=True)
                return None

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
            logger.info(f"Returning cached OSM search results for {cache_key}")
            return cached

        # Map interests to OSM amenity types
        amenity_types = self._map_interests_to_amenities(interests)

        # Build Overpass QL query
        query = self._build_overpass_query(lat, lon, radius_meters, amenity_types)

        # Execute search
        venues = await self._execute_overpass_query(query, lat, lon)

        # Filter by open_now if requested
        if open_now:
            venues = [v for v in venues if v.get("is_open_now", False)]

        # Cache results
        self._cache_search(cache_key, venues)

        logger.info(f"Found {len(venues)} venues from OSM for {cache_key}")
        return venues

    async def get_place_details(self, osm_id: str, osm_type: str = "node") -> dict[str, Any]:
        """
        Get detailed information about a specific OSM place.

        Args:
            osm_id: OpenStreetMap element ID
            osm_type: OSM element type (node, way, relation)

        Returns:
            Place details dictionary
        """
        # Check cache first
        cache_key = f"{osm_type}/{osm_id}"
        cached = self._get_cached_venue(cache_key)
        if cached:
            logger.info(f"Returning cached OSM venue details for {cache_key}")
            return cached

        # Build Overpass query for specific element
        query = f"""
        [out:json][timeout:8];
        {osm_type}({osm_id});
        out body;
        >;
        out skel qt;
        """

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    self.overpass_url,
                    data={"data": query},
                    headers={"User-Agent": "D-AI-TE/1.0"},
                )
                response.raise_for_status()
                data = response.json()

                elements = data.get("elements", [])
                if elements:
                    result = self._parse_osm_element(elements[0], 0, 0)
                    self._cache_venue(cache_key, result)
                    return result
                else:
                    logger.warning(f"No OSM element found for {cache_key}")
                    return {}

            except Exception as e:
                logger.error(f"Failed to fetch OSM place details: {e}", exc_info=True)
                return {}

    async def _execute_overpass_query(
        self, query: str, user_lat: float, user_lon: float
    ) -> list[dict[str, Any]]:
        """
        Execute Overpass API query and parse results.

        Args:
            query: Overpass QL query string
            user_lat: User latitude for distance calculation
            user_lon: User longitude for distance calculation

        Returns:
            List of parsed venue dictionaries
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    self.overpass_url,
                    data={"data": query},
                    headers={"User-Agent": "D-AI-TE/1.0"},
                )
                response.raise_for_status()
                data = response.json()

                elements = data.get("elements", [])
                venues = [
                    self._parse_osm_element(element, user_lat, user_lon)
                    for element in elements
                ]

                # Remove duplicates and sort by distance
                unique_venues = {v["place_id"]: v for v in venues if v.get("name")}.values()
                sorted_venues = sorted(unique_venues, key=lambda v: v.get("distance_meters", 999999))

                return list(sorted_venues)[:50]  # Limit to top 50 results

            except Exception as e:
                logger.error(f"Overpass query failed: {e}", exc_info=True)
                return []

    def _build_overpass_query(
        self, lat: float, lon: float, radius: int, amenities: list[str]
    ) -> str:
        """
        Build Overpass QL query for nearby amenities.

        Args:
            lat: Center latitude
            lon: Center longitude
            radius: Search radius in meters
            amenities: List of OSM amenity types

        Returns:
            Overpass QL query string
        """
        # Build amenity filter
        amenity_filters = "|".join(amenities)

        query = f"""
        [out:json][timeout:8];
        (
          node["amenity"~"^({amenity_filters})$"](around:{radius},{lat},{lon});
          way["amenity"~"^({amenity_filters})$"](around:{radius},{lat},{lon});
          relation["amenity"~"^({amenity_filters})$"](around:{radius},{lat},{lon});
        );
        out body;
        >;
        out skel qt;
        """

        return query

    def _parse_osm_element(
        self, element: dict[str, Any], user_lat: float, user_lon: float
    ) -> dict[str, Any]:
        """
        Parse OSM element into venue dictionary.

        Args:
            element: Raw OSM element from Overpass API
            user_lat: User latitude
            user_lon: User longitude

        Returns:
            Parsed venue dictionary
        """
        tags = element.get("tags", {})

        # Get coordinates
        if "lat" in element and "lon" in element:
            venue_lat = element["lat"]
            venue_lon = element["lon"]
        elif "center" in element:
            venue_lat = element["center"]["lat"]
            venue_lon = element["center"]["lon"]
        else:
            venue_lat = user_lat
            venue_lon = user_lon

        # Calculate distance
        distance_meters = self._calculate_distance(user_lat, user_lon, venue_lat, venue_lon)

        # Parse opening hours
        is_open_now = self._parse_opening_hours(tags.get("opening_hours"))

        # Parse rating (OSM uses stars tag or other rating schemes)
        rating = None
        if "stars" in tags:
            try:
                rating = float(tags["stars"])
            except (ValueError, TypeError):
                pass

        # Parse price level (OSM doesn't have standard price_level, use heuristics)
        price_level = None
        if "charge" in tags or "fee" in tags:
            price_level = 2  # Default mid-range
        elif tags.get("amenity") in ["fast_food", "cafe"]:
            price_level = 1  # Budget-friendly
        elif tags.get("amenity") in ["restaurant", "bar"]:
            price_level = 2  # Mid-range

        # Build place_id from OSM type and ID
        osm_type = element.get("type", "node")
        osm_id = element.get("id", "")
        place_id = f"osm:{osm_type}/{osm_id}"

        # Get address
        address_parts = []
        if "addr:housenumber" in tags:
            address_parts.append(tags["addr:housenumber"])
        if "addr:street" in tags:
            address_parts.append(tags["addr:street"])
        if "addr:city" in tags:
            address_parts.append(tags["addr:city"])

        address = ", ".join(address_parts) if address_parts else tags.get("name", "Unknown location")

        return {
            "place_id": place_id,
            "name": tags.get("name", "Unnamed venue"),
            "address": address,
            "distance_meters": distance_meters,
            "rating": rating,
            "price_level": price_level,
            "is_open_now": is_open_now,
            "types": [tags.get("amenity", "unknown")],
            "photo_reference": None,  # OSM doesn't have direct photo URLs
            "osm_id": osm_id,
            "osm_type": osm_type,
            "lat": venue_lat,
            "lon": venue_lon,
            "tags": tags,  # Keep all tags for additional context
        }

    def _parse_opening_hours(self, opening_hours: Optional[str]) -> bool:
        """
        Parse OSM opening_hours tag to check if venue is currently open.

        Args:
            opening_hours: OSM opening_hours tag value

        Returns:
            True if venue is currently open, False otherwise
        """
        if not opening_hours:
            return True  # Assume open if no hours specified

        # Simplified parsing - just check for "24/7"
        if opening_hours == "24/7":
            return True

        # For now, default to True for complex opening hours
        # TODO: Implement full opening_hours parser (complex OSM format)
        return True

    def _map_interests_to_amenities(self, interests: list[str]) -> list[str]:
        """
        Map conversation interests to OSM amenity types.

        Args:
            interests: List of detected interests from conversation

        Returns:
            List of OSM amenity types to search
        """
        interest_mapping = {
            "coffee": ["cafe"],
            "cafe": ["cafe"],
            "music": ["nightclub", "bar", "pub"],
            "concert": ["nightclub", "music_venue"],
            "food": ["restaurant", "fast_food"],
            "dinner": ["restaurant"],
            "lunch": ["restaurant", "cafe"],
            "breakfast": ["cafe", "bakery"],
            "drink": ["bar", "pub", "cafe"],
            "drinks": ["bar", "pub"],
            "active": ["gym", "park"],
            "park": ["park"],
            "outdoor": ["park"],
            "movie": ["cinema"],
            "film": ["cinema"],
            "art": ["arts_centre", "gallery"],
            "museum": ["museum"],
            "game": ["game", "amusement_arcade"],
            "bowl": ["bowling_alley"],
        }

        # Collect amenity types based on interests
        amenity_types = set()
        for interest in interests:
            interest_lower = interest.lower()
            if interest_lower in interest_mapping:
                amenity_types.update(interest_mapping[interest_lower])

        # Default to safe first-date venues if no interests matched
        if not amenity_types:
            amenity_types = {"cafe", "restaurant", "park"}

        return list(amenity_types)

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

    def _get_cached_venue(self, cache_key: str) -> Optional[dict[str, Any]]:
        """Get cached venue details if not expired (24h TTL)."""
        if cache_key in self._venue_cache:
            venue_data, cached_time = self._venue_cache[cache_key]
            if datetime.utcnow() - cached_time < timedelta(hours=24):
                return venue_data
        return None

    def _cache_venue(self, cache_key: str, venue_data: dict[str, Any]) -> None:
        """Cache venue details with 24h TTL."""
        self._venue_cache[cache_key] = (venue_data, datetime.utcnow())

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
_osm_client: Optional[OSMClient] = None


def get_osm_client() -> OSMClient:
    """Get singleton OSM client instance."""
    global _osm_client
    if _osm_client is None:
        _osm_client = OSMClient()
    return _osm_client
