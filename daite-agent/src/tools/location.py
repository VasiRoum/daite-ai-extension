"""Location suggestions tool for Claude Agent SDK."""

import json
import logging
import re
import uuid
from datetime import datetime
from typing import Any

from claude_agent_sdk import tool, ClaudeAgentOptions
from sqlalchemy import select

from src.db import get_db_session
from src.models.activity_suggestion import ActivitySuggestion
from src.models.ai_request import AIRequest, FeatureType, ResultStatus
from src.models.conversation import Conversation
from src.models.message import Message
from src.services.claude_query_wrapper import ClaudeAPIError, query_claude_with_timeout
from src.services.osm_client import get_osm_client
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
                # Fetch conversation and messages
                conversation = await session.get(Conversation, conversation_id)
                if not conversation:
                    return {
                        "content": [
                            {
                                "type": "text",
                                "text": f"Conversation {conversation_id} not found in the system.",
                            }
                        ],
                        "metadata": {"error": "CONVERSATION_NOT_FOUND"},
                    }

                stmt = (
                    select(Message)
                    .where(Message.conversation_id == conversation_id)
                    .order_by(Message.sent_at.asc())
                )
                result = await session.execute(stmt)
                messages = list(result.scalars().all())

                # Build context for Claude - prioritize latest messages
                context_parts = []
                context_parts.append("**CONVERSATION (most recent first):**")

                # Reverse to show latest messages first (important for location extraction)
                for msg in reversed(messages[-10:]):  # Last 10 messages for context
                    sender = "User A" if msg.sender_id == conversation.user1_id else "User B"
                    context_parts.append(f"{sender}: {msg.content}")

                context = "\n".join(context_parts)

                # Get OSM client instance (needed for geocoding)
                osm_client = get_osm_client()

                # Step 1: Extract location mention from latest messages using Claude
                location_extraction_prompt = f"""You are a location extraction specialist.

{context}

**YOUR TASK:**
Analyze the conversation (shown most recent first) and extract the specific location mentioned for the date.

**LOOK FOR:**
- Explicit location mentions (e.g., "Kifisia", "Syntagma Square", "Kolonaki")
- Neighborhood names, street names, or area references
- The MOST RECENT location mention takes highest priority

**OUTPUT FORMAT (JSON only):**
{{
  "location_mentioned": true/false,
  "location_name": "Exact location name from conversation" or null,
  "context_area": "Athens, Greece" (or relevant city/country for disambiguation)
}}

If NO specific location is mentioned, return {{"location_mentioned": false, "location_name": null, "context_area": null}}.

Output ONLY the JSON, nothing else."""

                # Query Claude for location extraction
                location_options = ClaudeAgentOptions(
                    system_prompt="You are a precise location extraction specialist. Extract only explicitly mentioned locations from conversations.",
                    model="claude-sonnet-4-5-20250929",
                    permission_mode="bypassPermissions",
                )

                try:
                    location_response = await query_claude_with_timeout(
                        prompt=location_extraction_prompt,
                        options=location_options,
                        timeout_seconds=30,
                        operation_name="Location extraction",
                    )

                    # Parse location extraction
                    try:
                        location_data = json.loads(location_response)
                    except json.JSONDecodeError:
                        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', location_response, re.DOTALL)
                        if json_match:
                            location_data = json.loads(json_match.group(1))
                        else:
                            location_data = {"location_mentioned": False, "location_name": None}

                    # If specific location mentioned, geocode it and update coordinates
                    if location_data.get("location_mentioned") and location_data.get("location_name"):
                        location_name = location_data["location_name"]
                        context_area = location_data.get("context_area", "Athens, Greece")

                        logger.info(f"Location mentioned: {location_name} (context: {context_area})")

                        geocoded = await osm_client.geocode_location(location_name, context_area)
                        if geocoded:
                            user_lat = geocoded["lat"]
                            user_lon = geocoded["lon"]
                            radius_meters = 300  # Start with 300m for specific location mentions
                            logger.info(f"Geocoded {location_name} to ({user_lat}, {user_lon}), using {radius_meters}m radius")
                        else:
                            logger.warning(f"Failed to geocode {location_name}, using original coordinates")

                except ClaudeAPIError as e:
                    logger.warning(f"Location extraction failed: {e.message}, proceeding with original coordinates")
                    pass

                # Get nearby venues using OpenStreetMap with automatic radius expansion
                # (osm_client already initialized above for geocoding)

                # Try progressively larger radii: 300m → 500m → 1km → 2km → 5km
                search_radii = [300, 500, 1000, 2000, 5000] if radius_meters == 300 else [radius_meters]
                venues = []

                for search_radius in search_radii:
                    venues = await osm_client.get_nearby_venues(
                        user_lat,
                        user_lon,
                        [],  # No pre-filtering, let Claude analyze
                        search_radius,
                    )

                    if venues:
                        logger.info(f"Found {len(venues)} venues at {search_radius}m radius")
                        break
                    else:
                        logger.info(f"No venues found at {search_radius}m, expanding search...")

                if not venues:
                    processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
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
                    await session.commit()

                    return {
                        "content": [
                            {
                                "type": "text",
                                "text": "No venues found in your area. Try expanding the search radius or checking your location permissions.",
                            }
                        ],
                        "metadata": {
                            "error": "NO_VENUES_FOUND",
                            "processing_time_ms": processing_time,
                        },
                    }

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
                    return {
                        "content": [{"type": "text", "text": f"Error: {e.message}"}],
                        "metadata": {"error": True, "retry": True},
                    }

                # Parse JSON response
                try:
                    recommendations = json.loads(response_text)
                except json.JSONDecodeError:
                    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
                    if json_match:
                        recommendations = json.loads(json_match.group(1))
                    else:
                        raise ValueError(f"Failed to parse JSON from Claude: {response_text[:200]}")

                # Match recommended venues back to full venue data
                scored_venues = []
                for rec in recommendations["top_venues"]:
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
                venue_preferences = recommendations["preferences"]

                if not top_venues:
                    return {
                        "content": [
                            {
                                "type": "text",
                                "text": "No suitable venues found. Try expanding the search radius.",
                            }
                        ],
                        "metadata": {
                            "error": "NO_VENUES_FOUND",
                            "agentic_preferences": venue_preferences,
                        },
                    }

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

                # Build response content with AGENTIC INSIGHTS
                content_text = f"""**🎯 Personalized Location Suggestions**

{venue_preferences.get('reasoning', 'Based on your conversation, here are personalized venue suggestions!')}

**Recommended Atmosphere:** {venue_preferences.get('atmosphere', 'Comfortable and conversation-friendly')}

Found {len(top_venues)} perfectly matched venues:

"""
                for idx, venue in enumerate(top_venues, 1):
                    distance_km = venue["distance_meters"] / 1000
                    rating_str = f"⭐ {venue['rating']}/5.0" if venue.get("rating") else "No rating yet"
                    price_str = "$" * venue["price_level"] if venue.get("price_level") else "N/A"
                    open_str = "✅ Open now" if venue.get("is_open_now") else "❌ Closed"

                    content_text += f"""**{idx}. {venue['name']}** (Score: {venue['relevance_score']:.0f}/100)
📍 {venue['address']} • {distance_km:.1f} km away
{rating_str} • {price_str} • {open_str}
💡 **Why this works:** {venue['relevance_explanation']}

"""

                # Add avoid notes if any
                avoid_list = venue_preferences.get('avoid', [])
                if avoid_list:
                    content_text += f"\n⚠️ **Avoiding:** {', '.join(avoid_list)}\n"

                return {
                    "content": [{"type": "text", "text": content_text}],
                    "metadata": {
                        "request_id": request_id,
                        "suggestions_count": len(top_venues),
                        "processing_time_ms": processing_time,
                        "agentic_preferences": venue_preferences,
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
