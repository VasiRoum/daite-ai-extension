"""Location suggestions API endpoints."""

import json
import logging
import re
import uuid
from datetime import datetime
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db_session
from src.models.activity_suggestion import ActivitySuggestion
from src.models.ai_request import AIRequest, FeatureType, ResultStatus
from src.models.conversation import Conversation
from src.models.message import Message
from src.services.claude_query_wrapper import (
    ClaudeAPIError,
    convert_claude_error_to_http,
    query_claude_with_timeout,
)
from src.services.places_client import get_places_client
from src.services.rate_limiter import RateLimiter
from src.validators import InputValidator, ValidationError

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
async def suggest_locations(
    request: LocationSuggestionRequest,
    session: AsyncSession = Depends(get_db_session),
) -> LocationSuggestionResponse:
    """
    Generate location-based activity suggestions.

    Analyzes conversation for interests and returns 3-5 nearby venue
    recommendations based on:
    - Conversation context and interests
    - User location (latitude/longitude)
    - Google Places API data (ratings, distance, availability)
    - Relevance scoring algorithm

    Returns suggestions ranked by relevance with explanations.
    """
    start_time = datetime.utcnow()

    # Generate request ID
    request_id = f"req-{uuid.uuid4().hex[:8]}"

    # Validate and sanitize inputs
    try:
        validated_conversation_id = InputValidator.validate_conversation_id(
            request.conversation_id
        )
        validated_lat = InputValidator.validate_latitude(request.user_lat)
        validated_lon = InputValidator.validate_longitude(request.user_lon)
        validated_radius = InputValidator.validate_radius(request.radius_meters)

        # Validate user ID if provided
        if request.requested_by_user_id:
            validated_user_id = InputValidator.validate_user_id(
                request.requested_by_user_id
            )
        else:
            validated_user_id = "user-001"

    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "VALIDATION_ERROR", "message": str(e)},
        )

    # Use validated variables
    user_id = validated_user_id
    conversation_id = validated_conversation_id
    user_lat = validated_lat
    user_lon = validated_lon
    radius_meters = validated_radius

    # Check rate limit
    rate_limiter = RateLimiter()
    is_allowed, remaining, reset_at = await rate_limiter.check_rate_limit(
        session, user_id, FeatureType.LOCATION
    )

    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "RATE_LIMIT_EXCEEDED",
                "message": "You have exceeded the limit of 10 location suggestions per hour",
                "rate_limit": {
                    "limit": 10,
                    "remaining": remaining,
                    "reset_at": reset_at.isoformat() if reset_at else None,
                },
            },
        )

    try:
        # Fetch conversation and messages
        conversation = await session.get(Conversation, conversation_id)
        if not conversation:
            raise ValueError(f"Conversation {conversation_id} not found")

        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.sent_at.asc())
        )
        result = await session.execute(stmt)
        messages = list(result.scalars().all())

        # Build context for Claude
        context_parts = []
        context_parts.append("**CONVERSATION:**")
        for msg in messages:
            sender = "User A" if msg.sender_id == conversation.user1_id else "User B"
            context_parts.append(f"{sender}: {msg.content}")

        context = "\n".join(context_parts)

        # Get nearby venues using Google Places
        places_client = get_places_client()
        venues = await places_client.get_nearby_venues(
            user_lat,
            user_lon,
            [],  # No pre-filtering, let Claude analyze
            radius_meters,
        )

        if not venues:
            processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            ai_request = AIRequest(
                id=request_id,
                user_id=user_id,
                conversation_id=conversation_id,
                feature_type=FeatureType.LOCATION.value,
                request_data=json.dumps(request.model_dump()),
                processing_time_ms=processing_time,
                result_status=ResultStatus.SUCCESS.value,
                created_at=datetime.utcnow(),
            )
            session.add(ai_request)
            await session.commit()

            return LocationSuggestionResponse(
                request_id=request_id,
                suggestions=[],
                processing_time_ms=processing_time,
                created_at=datetime.utcnow().isoformat(),
            )

        # Use Claude to analyze conversation and score venues
        venues_json = json.dumps([{
            "name": v["name"],
            "address": v["address"],
            "distance_meters": v["distance_meters"],
            "rating": v.get("rating"),
            "price_level": v.get("price_level"),
            "types": v.get("types", []),
        } for v in venues[:20]], indent=2)  # Limit to 20 to avoid token limits

        claude_prompt = f"""You are a dating venue recommendation expert.

{context}

**AVAILABLE VENUES NEARBY:**
{venues_json}

**YOUR TASK:**
Analyze the conversation and recommend the top 3-5 venues that would be perfect for these two people.

**THINK STEP-BY-STEP:**
1. **Personality Detection**: What's their vibe? Introvert/extrovert? Adventurous/calm?
2. **Explicit Preferences**: What did they mention? (coffee, hiking, art, etc.)
3. **Implicit Preferences**: What can you infer from their conversation style?
4. **Red Flags to Avoid**: Any signs they'd hate certain venues? (sobriety, anxiety, budget concerns)
5. **Synthesize**: Which venues match their personality AND conversation topics?

**OUTPUT FORMAT (JSON only):**
{{
  "top_venues": [
    {{
      "name": "Exact venue name from list",
      "relevance_score": 85,
      "relevance_explanation": "Why this venue is perfect for them (2-3 sentences)"
    }}
  ],
  "preferences": {{
    "atmosphere": "cozy|energetic|quiet|social",
    "reasoning": "Brief summary of what you detected from conversation",
    "avoid": ["things to avoid based on conversation"]
  }}
}}

Output ONLY the JSON, nothing else. Select 3-5 venues maximum."""

        options = ClaudeAgentOptions(
            system_prompt="You are an expert at matching people's personalities and interests to perfect date venues.",
            model="claude-sonnet-4-5-20250929",
            permission_mode="bypassPermissions",
        )

        # Query Claude with timeout and error handling
        try:
            response_text = await query_claude_with_timeout(
                prompt=claude_prompt,
                options=options,
                timeout_seconds=90,
                operation_name=f"Location suggestions for {conversation_id}",
            )
        except ClaudeAPIError as e:
            raise convert_claude_error_to_http(e)

        # Parse JSON response
        try:
            recommendations = json.loads(response_text)
        except json.JSONDecodeError:
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                recommendations = json.loads(json_match.group(1))
            else:
                raise ValueError(f"Failed to parse JSON from Claude: {response_text[:200]}")

        # Match recommended venues back to full venue data and build scored list
        scored_venues = []
        for rec in recommendations["top_venues"]:
            # Find matching venue in original list
            matching_venue = next((v for v in venues if v["name"] == rec["name"]), None)
            if matching_venue:
                scored_venues.append({
                    **matching_venue,
                    "relevance_score": rec["relevance_score"],
                    "relevance_explanation": rec["relevance_explanation"],
            })

        # Sort by relevance score and take top 5
        scored_venues.sort(key=lambda v: v["relevance_score"], reverse=True)
        top_venues = scored_venues[:5]

        # Calculate processing time
        processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        # Verify processing time is under 10 seconds
        if processing_time > 10000:
            logger.warning(f"Location suggestions took {processing_time}ms (over 10s limit)")

        # Create AI request record
        ai_request = AIRequest(
            id=request_id,
            user_id=user_id,
            conversation_id=conversation_id,
            feature_type=FeatureType.LOCATION.value,
            request_data=json.dumps(request.model_dump()),
            processing_time_ms=processing_time,
            result_status=ResultStatus.SUCCESS.value,
            created_at=datetime.utcnow(),
        )
        session.add(ai_request)

        # Create activity suggestion records
        suggestions_results = []
        for venue in top_venues:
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

            # Build photo URL if photo reference exists
            photo_url = None
            if venue.get("photo_reference"):
                places_api_key = places_client.api_key
                photo_url = f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=400&photo_reference={venue['photo_reference']}&key={places_api_key}"

            suggestions_results.append(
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
                    photo_url=photo_url,
                )
            )

        await session.commit()

        # Build response
        return LocationSuggestionResponse(
            request_id=request_id,
            suggestions=suggestions_results,
            processing_time_ms=processing_time,
            created_at=datetime.utcnow().isoformat(),
        )

    except HTTPException:
        # Re-raise HTTP exceptions
        raise

    except Exception as e:
        logger.error(f"Location suggestion failed: {e}", exc_info=True)

        # Record failed request
        processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        ai_request = AIRequest(
            id=request_id,
            user_id=user_id,
            conversation_id=conversation_id,
            feature_type=FeatureType.LOCATION.value,
            request_data=json.dumps(request.model_dump()),
            processing_time_ms=processing_time,
            result_status=ResultStatus.ERROR.value,
            error_message=str(e),
            created_at=datetime.utcnow(),
        )
        session.add(ai_request)
        await session.commit()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "LOCATION_SUGGESTION_FAILED",
                "message": "Failed to generate location suggestions",
            },
        )
