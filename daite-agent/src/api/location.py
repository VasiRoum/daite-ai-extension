"""Location suggestions API endpoint.

Lightweight wrapper that delegates to the suggest_locations MCP tool.
"""

import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from src.tools.location import suggest_locations_tool

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/tools/location", tags=["Location Tool"])


# Request/Response Models
class LocationSuggestionRequest(BaseModel):
    """Request model for location suggestions."""

    conversation_id: str = Field(..., description="ID of conversation to analyze for interests")
    user_lat: float = Field(..., ge=-90, le=90, description="User latitude coordinate")
    user_lon: float = Field(..., ge=-180, le=180, description="User longitude coordinate")
    radius_meters: int = Field(5000, ge=100, le=50000, description="Search radius in meters")
    requested_by_user_id: str | None = Field(None, description="ID of requesting user")


class ActivitySuggestionResult(BaseModel):
    """Activity suggestion result."""

    place_id: str
    name: str
    address: str
    distance_meters: int
    price_level: int | None = None
    rating: float | None = None
    is_open_now: bool
    relevance_score: float
    relevance_explanation: str
    photo_url: str | None = None


class LocationSuggestionResponse(BaseModel):
    """Response model for location suggestions."""

    request_id: str
    suggestions: list[ActivitySuggestionResult]
    processing_time_ms: int
    created_at: str


@router.post("/suggest", response_model=LocationSuggestionResponse)
async def suggest_locations(request: LocationSuggestionRequest) -> LocationSuggestionResponse:
    """
    Generate location-based activity suggestions by delegating to MCP tool.

    This is a lightweight wrapper around the suggest_locations MCP tool.
    """
    try:
        # Call the MCP tool's handler
        # The @tool decorator creates an SdkMcpTool with a handler attribute
        tool_result = await suggest_locations_tool.handler(request.model_dump())

        # Extract response from tool metadata
        if "metadata" in tool_result:
            metadata = tool_result["metadata"]

            # Check for errors
            if "error" in metadata:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail={
                        "error": metadata.get("error"),
                        "message": metadata.get("message", "Location suggestion failed"),
                    },
                )

            # Extract venues from metadata
            if "venues" in metadata:
                suggestions = []
                for venue in metadata["venues"]:
                    suggestions.append(
                        ActivitySuggestionResult(
                            place_id=venue["place_id"],
                            name=venue["name"],
                            address=venue["address"],
                            distance_meters=venue["distance_meters"],
                            price_level=venue.get("price_level"),
                            rating=venue.get("rating"),
                            is_open_now=venue.get("is_open_now", False),
                            relevance_score=venue["relevance_score"],
                            relevance_explanation=venue["relevance_explanation"],
                            photo_url=None,  # OSM doesn't provide photos
                        )
                    )

                return LocationSuggestionResponse(
                    request_id=metadata.get("request_id", "unknown"),
                    suggestions=suggestions,
                    processing_time_ms=metadata.get("processing_time_ms", 0),
                    created_at=metadata.get("created_at", ""),
                )

        # If no metadata or venues, return empty suggestions
        return LocationSuggestionResponse(
            request_id="unknown",
            suggestions=[],
            processing_time_ms=0,
            created_at="",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Location suggestion wrapper failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "LOCATION_SUGGESTION_FAILED",
                "message": str(e),
            },
        )
