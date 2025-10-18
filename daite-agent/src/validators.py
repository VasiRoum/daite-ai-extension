"""Input validation utilities for D-AI-TE API endpoints."""

import html
import re
from typing import Any


class ValidationError(ValueError):
    """Custom exception for validation errors."""

    pass


class InputValidator:
    """Input validation utilities for API endpoints."""

    # Latitude range: -90 to 90
    MIN_LATITUDE = -90.0
    MAX_LATITUDE = 90.0

    # Longitude range: -180 to 180
    MIN_LONGITUDE = -180.0
    MAX_LONGITUDE = 180.0

    # Radius range: 100m to 50km
    MIN_RADIUS_METERS = 100
    MAX_RADIUS_METERS = 50000

    # Max suggestions range
    MIN_SUGGESTIONS = 3
    MAX_SUGGESTIONS = 5

    # Max conversation content length (prevent DoS)
    MAX_CONTENT_LENGTH = 10000

    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r"(\bOR\b.*?=.*?)",  # OR 1=1
        r"(\bAND\b.*?=.*?)",  # AND 1=1
        r"(;.*?(DROP|DELETE|UPDATE|INSERT|CREATE|ALTER|EXEC|EXECUTE))",  # SQL commands
        r"(--)",  # SQL comments
        r"(/\*.*?\*/)",  # SQL block comments
        r"(\bUNION\b.*?\bSELECT\b)",  # UNION SELECT
        r"(\bSELECT\b.*?\bFROM\b)",  # SELECT FROM
        r"('.*?OR.*?'.*?=.*?')",  # String-based OR injection
    ]

    # XSS patterns
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",  # Script tags
        r"javascript:",  # Javascript protocol
        r"on\w+\s*=",  # Event handlers (onclick, onerror, etc.)
        r"<iframe[^>]*>",  # Iframe tags
        r"<object[^>]*>",  # Object tags
        r"<embed[^>]*>",  # Embed tags
    ]

    @classmethod
    def validate_latitude(cls, lat: float) -> float:
        """
        Validate latitude is within valid range.

        Args:
            lat: Latitude value to validate

        Returns:
            Validated latitude

        Raises:
            ValidationError: If latitude is out of range
        """
        if not isinstance(lat, (int, float)):
            raise ValidationError(f"Latitude must be a number, got {type(lat).__name__}")

        if not cls.MIN_LATITUDE <= lat <= cls.MAX_LATITUDE:
            raise ValidationError(
                f"Latitude must be between {cls.MIN_LATITUDE} and {cls.MAX_LATITUDE}, got {lat}"
            )

        return float(lat)

    @classmethod
    def validate_longitude(cls, lon: float) -> float:
        """
        Validate longitude is within valid range.

        Args:
            lon: Longitude value to validate

        Returns:
            Validated longitude

        Raises:
            ValidationError: If longitude is out of range
        """
        if not isinstance(lon, (int, float)):
            raise ValidationError(
                f"Longitude must be a number, got {type(lon).__name__}"
            )

        if not cls.MIN_LONGITUDE <= lon <= cls.MAX_LONGITUDE:
            raise ValidationError(
                f"Longitude must be between {cls.MIN_LONGITUDE} and {cls.MAX_LONGITUDE}, got {lon}"
            )

        return float(lon)

    @classmethod
    def validate_radius(cls, radius: int) -> int:
        """
        Validate radius is within acceptable range.

        Args:
            radius: Radius in meters

        Returns:
            Validated radius

        Raises:
            ValidationError: If radius is out of range
        """
        if not isinstance(radius, (int, float)):
            raise ValidationError(f"Radius must be a number, got {type(radius).__name__}")

        radius = int(radius)

        if not cls.MIN_RADIUS_METERS <= radius <= cls.MAX_RADIUS_METERS:
            raise ValidationError(
                f"Radius must be between {cls.MIN_RADIUS_METERS} and {cls.MAX_RADIUS_METERS} meters, got {radius}"
            )

        return radius

    @classmethod
    def validate_max_suggestions(cls, max_suggestions: int) -> int:
        """
        Validate max_suggestions is within acceptable range.

        Args:
            max_suggestions: Maximum number of suggestions to return

        Returns:
            Validated max_suggestions

        Raises:
            ValidationError: If max_suggestions is out of range
        """
        if not isinstance(max_suggestions, int):
            raise ValidationError(
                f"max_suggestions must be an integer, got {type(max_suggestions).__name__}"
            )

        if not cls.MIN_SUGGESTIONS <= max_suggestions <= cls.MAX_SUGGESTIONS:
            raise ValidationError(
                f"max_suggestions must be between {cls.MIN_SUGGESTIONS} and {cls.MAX_SUGGESTIONS}, got {max_suggestions}"
            )

        return max_suggestions

    @classmethod
    def sanitize_text_content(cls, content: str) -> str:
        """
        Sanitize text content to prevent XSS and injection attacks.

        Args:
            content: Text content to sanitize

        Returns:
            Sanitized content

        Raises:
            ValidationError: If content is too long or contains malicious patterns
        """
        if not isinstance(content, str):
            raise ValidationError(f"Content must be a string, got {type(content).__name__}")

        # Check length
        if len(content) > cls.MAX_CONTENT_LENGTH:
            raise ValidationError(
                f"Content exceeds maximum length of {cls.MAX_CONTENT_LENGTH} characters"
            )

        # Check for XSS patterns
        for pattern in cls.XSS_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                raise ValidationError(
                    f"Content contains potentially malicious pattern: {pattern}"
                )

        # HTML escape the content
        sanitized = html.escape(content)

        return sanitized

    @classmethod
    def validate_id_format(cls, id_value: str, id_type: str = "ID") -> str:
        """
        Validate ID format to prevent SQL injection.

        Args:
            id_value: ID value to validate
            id_type: Type of ID (for error messages)

        Returns:
            Validated ID

        Raises:
            ValidationError: If ID contains malicious patterns
        """
        if not isinstance(id_value, str):
            raise ValidationError(f"{id_type} must be a string, got {type(id_value).__name__}")

        # Check for SQL injection patterns
        for pattern in cls.SQL_INJECTION_PATTERNS:
            if re.search(pattern, id_value, re.IGNORECASE):
                raise ValidationError(
                    f"{id_type} contains potentially malicious SQL pattern"
                )

        # Basic format validation: alphanumeric, hyphens, underscores only
        if not re.match(r"^[a-zA-Z0-9_-]+$", id_value):
            raise ValidationError(
                f"{id_type} must contain only alphanumeric characters, hyphens, and underscores"
            )

        # Length validation (prevent DoS)
        if len(id_value) > 255:
            raise ValidationError(f"{id_type} exceeds maximum length of 255 characters")

        return id_value

    @classmethod
    def validate_conversation_id(cls, conversation_id: str) -> str:
        """Validate conversation ID format."""
        return cls.validate_id_format(conversation_id, "Conversation ID")

    @classmethod
    def validate_profile_id(cls, profile_id: str) -> str:
        """Validate profile ID format."""
        return cls.validate_id_format(profile_id, "Profile ID")

    @classmethod
    def validate_user_id(cls, user_id: str) -> str:
        """Validate user ID format."""
        return cls.validate_id_format(user_id, "User ID")

    @classmethod
    def validate_request_params(cls, params: dict[str, Any]) -> dict[str, Any]:
        """
        Validate and sanitize all request parameters.

        This is a convenience method that validates common parameter types.

        Args:
            params: Dictionary of request parameters

        Returns:
            Dictionary of validated parameters

        Raises:
            ValidationError: If any parameter is invalid
        """
        validated = {}

        # Validate IDs
        if "conversation_id" in params:
            validated["conversation_id"] = cls.validate_conversation_id(
                params["conversation_id"]
            )

        if "profile_id" in params:
            validated["profile_id"] = cls.validate_profile_id(params["profile_id"])

        if "user_id" in params:
            validated["user_id"] = cls.validate_user_id(params["user_id"])

        if "requested_by_user_id" in params and params["requested_by_user_id"]:
            validated["requested_by_user_id"] = cls.validate_user_id(
                params["requested_by_user_id"]
            )

        # Validate coordinates
        if "user_lat" in params:
            validated["user_lat"] = cls.validate_latitude(params["user_lat"])

        if "user_lon" in params:
            validated["user_lon"] = cls.validate_longitude(params["user_lon"])

        if "latitude" in params:
            validated["latitude"] = cls.validate_latitude(params["latitude"])

        if "longitude" in params:
            validated["longitude"] = cls.validate_longitude(params["longitude"])

        # Validate radius
        if "radius_meters" in params:
            validated["radius_meters"] = cls.validate_radius(params["radius_meters"])

        # Validate max_suggestions
        if "max_suggestions" in params:
            validated["max_suggestions"] = cls.validate_max_suggestions(
                params["max_suggestions"]
            )

        # Copy through any other params that don't need validation
        for key, value in params.items():
            if key not in validated:
                validated[key] = value

        return validated
