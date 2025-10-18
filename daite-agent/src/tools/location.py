"""Location suggestions tool for Claude Agent SDK."""

import json
import logging
import uuid
from datetime import datetime
from typing import Any

from claude_agent_sdk import tool
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db_session
from src.models.activity_suggestion import ActivitySuggestion
from src.models.ai_request import AIRequest, FeatureType, ResultStatus
from src.services.analysis import get_analysis_service
from src.services.places_client import get_places_client
from src.services.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


@tool(
    "suggest_locations",
    "Generate nearby venue recommendations based on conversation context, interests, and location",
    {"conversation_id": str, "user_lat": float, "user_lon": float, "requested_by_user_id": str},
)
async def suggest_locations_tool(args: dict[str, Any]) -> dict[str, Any]:
    """
    Location suggestions tool implementation.

    Analyzes conversation for interests and suggests 3-5 nearby venues
    based on:
    - Conversation interests (extracted from messages)
    - User location (lat/lon)
    - Google Places API data (ratings, distance, availability)

    Args:
        args: Tool arguments containing conversation_id, user_lat, user_lon, user_id

    Returns:
        Tool response with venue suggestions in content and metadata
    """
    start_time = datetime.utcnow()
    conversation_id = args["conversation_id"]
    user_lat = args["user_lat"]
    user_lon = args["user_lon"]
    user_id = args.get("requested_by_user_id", "user-001")
    radius_meters = args.get("radius_meters", 5000)

    # Generate request ID
    request_id = f"req-{uuid.uuid4().hex[:8]}"

    try:
        # Get database session
        async for session in get_db_session():
            # Check rate limit
            rate_limiter = RateLimiter()
            is_allowed, remaining, reset_at = await rate_limiter.check_rate_limit(
                session, user_id, FeatureType.LOCATION
            )

            if not is_allowed:
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Rate limit exceeded. You have used all 10 location suggestion requests for this hour. Please try again at {reset_at.isoformat() if reset_at else 'later'}.",
                        }
                    ],
                    "metadata": {
                        "error": "RATE_LIMIT_EXCEEDED",
                        "rate_limit": {
                            "limit": 10,
                            "remaining": remaining,
                            "reset_at": reset_at.isoformat() if reset_at else None,
                        },
                    },
                }

            try:
                # Extract interests from conversation
                analysis_service = get_analysis_service()
                interests = await analysis_service.extract_interests_from_conversation(
                    session, conversation_id
                )

                # Get nearby venues using Google Places
                places_client = get_places_client()
                venues = await places_client.get_nearby_venues(
                    user_lat, user_lon, interests, radius_meters
                )

                if not venues:
                    return {
                        "content": [
                            {
                                "type": "text",
                                "text": "No venues found in your area. Try expanding the search radius or checking your location permissions.",
                            }
                        ],
                        "metadata": {
                            "error": "NO_VENUES_FOUND",
                            "interests": interests,
                        },
                    }

                # Calculate relevance scores and rank venues
                scored_venues = []
                for venue in venues:
                    relevance_score, explanation = analysis_service.calculate_venue_relevance(
                        venue, interests, venue["distance_meters"]
                    )
                    scored_venues.append({
                        **venue,
                        "relevance_score": relevance_score,
                        "relevance_explanation": explanation,
                    })

                # Sort by relevance score and take top 5
                scored_venues.sort(key=lambda v: v["relevance_score"], reverse=True)
                top_venues = scored_venues[:5]

                # Calculate processing time
                processing_time = int(
                    (datetime.utcnow() - start_time).total_seconds() * 1000
                )

                # Create AI request record
                ai_request = AIRequest(
                    id=request_id,
                    user_id=user_id,
                    conversation_id=conversation_id,
                    feature_type=FeatureType.LOCATION.value,
                    request_data=json.dumps(args),
                    processing_time_ms=processing_time,
                    result_status=ResultStatus.SUCCESS.value,
                    created_at=datetime.utcnow(),
                )
                session.add(ai_request)

                # Create activity suggestion records
                for idx, venue in enumerate(top_venues):
                    suggestion = ActivitySuggestion(
                        id=f"suggest-{uuid.uuid4().hex[:8]}",
                        ai_request_id=request_id,
                        place_id=venue["place_id"],
                        name=venue["name"],
                        address=venue["address"],
                        distance_meters=venue["distance_meters"],
                        price_level=venue.get("price_level"),
                        rating=venue.get("rating"),
                        is_open_now=venue.get("is_open_now", False),
                        relevance_score=venue["relevance_score"],
                        relevance_explanation=venue["relevance_explanation"],
                        place_data=json.dumps(venue),
                        created_at=datetime.utcnow(),
                    )
                    session.add(suggestion)

                await session.commit()

                # Build response content
                content_text = f"""**Location Suggestions Ready**

Found {len(top_venues)} venues based on your conversation!

"""
                for idx, venue in enumerate(top_venues, 1):
                    distance_km = venue["distance_meters"] / 1000
                    rating_str = f"{venue['rating']}/5.0" if venue.get("rating") else "No rating"
                    price_str = "$" * venue["price_level"] if venue.get("price_level") else "N/A"
                    open_str = "Open now" if venue.get("is_open_now") else "Closed"

                    content_text += f"""**{idx}. {venue['name']}**
- {venue['address']}
- Distance: {distance_km:.1f} km
- Rating: {rating_str}
- Price: {price_str}
- Status: {open_str}
- Why: {venue['relevance_explanation']}

"""

                return {
                    "content": [{"type": "text", "text": content_text}],
                    "metadata": {
                        "request_id": request_id,
                        "suggestions_count": len(top_venues),
                        "processing_time_ms": processing_time,
                        "interests_detected": interests,
                        "venues": top_venues,
                    },
                }

            except Exception as e:
                logger.error(f"Location suggestion failed: {e}", exc_info=True)

                # Record failed request
                processing_time = int(
                    (datetime.utcnow() - start_time).total_seconds() * 1000
                )
                ai_request = AIRequest(
                    id=request_id,
                    user_id=user_id,
                    conversation_id=conversation_id,
                    feature_type=FeatureType.LOCATION.value,
                    request_data=json.dumps(args),
                    processing_time_ms=processing_time,
                    result_status=ResultStatus.ERROR.value,
                    error_message=str(e),
                    created_at=datetime.utcnow(),
                )
                session.add(ai_request)
                await session.commit()

                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Failed to generate location suggestions: {str(e)}",
                        }
                    ],
                    "metadata": {
                        "error": "LOCATION_SUGGESTION_FAILED",
                        "message": str(e),
                        "processing_time_ms": processing_time,
                    },
                }

    except Exception as e:
        logger.error(f"Tool execution failed: {e}", exc_info=True)
        return {
            "content": [
                {"type": "text", "text": f"Tool execution failed: {str(e)}"}
            ],
            "metadata": {"error": "TOOL_EXECUTION_FAILED", "message": str(e)},
        }
