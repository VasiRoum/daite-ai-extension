"""Authenticity verification tool for Claude Agent SDK."""

import json
import logging
import uuid
from datetime import datetime
from typing import Any

from claude_agent_sdk import tool
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db_session
from src.models.ai_request import AIRequest, FeatureType, ResultStatus
from src.models.authenticity_assessment import AuthenticityAssessment
from src.models.profile import Profile
from src.services.analysis import get_analysis_service
from src.services.pimeyes_client import get_pimeyes_client
from src.services.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


@tool(
    "check_authenticity",
    "Verify dating profile authenticity using photo analysis, conversation patterns, and profile consistency checks",
    {"profile_id": str, "conversation_id": str, "requested_by_user_id": str},
)
async def check_authenticity_tool(args: dict[str, Any]) -> dict[str, Any]:
    """
    Authenticity verification tool implementation.

    Analyzes profile using:
    - Photo verification (PimEyes reverse image search)
    - Conversation pattern analysis
    - Profile consistency checks

    Returns three-tier assessment:
    - < 70%: Insufficient data
    - 70-85%: Some concerns detected
    - > 85%: High confidence concerns

    Args:
        args: Tool arguments containing profile_id, conversation_id, and optional user_id

    Returns:
        Tool response with assessment results in content and metadata
    """
    start_time = datetime.utcnow()
    profile_id = args["profile_id"]
    conversation_id = args["conversation_id"]
    user_id = args.get("requested_by_user_id", "user-001")  # Default for demo

    # Generate request ID
    request_id = f"req-{uuid.uuid4().hex[:8]}"

    try:
        # Get database session
        async for session in get_db_session():
            # Check rate limit
            rate_limiter = RateLimiter()
            is_allowed, remaining, reset_at = await rate_limiter.check_rate_limit(
                session, user_id, FeatureType.AUTHENTICITY
            )

            if not is_allowed:
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Rate limit exceeded. You have used all 10 authenticity checks for this hour. Please try again at {reset_at.isoformat() if reset_at else 'later'}.",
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

            # Fetch profile
            profile = await session.get(Profile, profile_id)
            if not profile:
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Profile {profile_id} not found in the system.",
                        }
                    ],
                    "metadata": {"error": "PROFILE_NOT_FOUND"},
                }

            try:
                # 1. Photo analysis using PimEyes
                pimeyes_client = get_pimeyes_client()
                photo_result = await pimeyes_client.reverse_image_search(
                    profile.photo_url
                )

                # 2. Conversation pattern analysis
                analysis_service = get_analysis_service()
                conversation_patterns = (
                    await analysis_service.analyze_conversation_patterns(
                        session, conversation_id
                    )
                )

                # 3. Profile consistency check
                profile_consistency = (
                    await analysis_service.analyze_profile_consistency(
                        session, profile_id, conversation_id
                    )
                )

                # 4. Calculate overall confidence score
                confidence_score = _calculate_confidence_score(
                    photo_result, conversation_patterns, profile_consistency
                )

                # 5. Determine tier classification
                tier_classification = (
                    analysis_service.calculate_three_tier_classification(
                        confidence_score
                    )
                )

                # 6. Generate explanation
                explanation = _generate_explanation(
                    tier_classification,
                    photo_result,
                    conversation_patterns,
                    profile_consistency,
                )

                # Calculate processing time
                processing_time = int(
                    (datetime.utcnow() - start_time).total_seconds() * 1000
                )

                # Create AI request record
                ai_request = AIRequest(
                    id=request_id,
                    user_id=user_id,
                    conversation_id=conversation_id,
                    feature_type=FeatureType.AUTHENTICITY.value,
                    request_data=json.dumps(args),
                    processing_time_ms=processing_time,
                    result_status=ResultStatus.SUCCESS.value,
                    created_at=datetime.utcnow(),
                )
                session.add(ai_request)

                # Create authenticity assessment record
                assessment = AuthenticityAssessment(
                    id=f"assess-{uuid.uuid4().hex[:8]}",
                    ai_request_id=request_id,
                    profile_id=profile_id,
                    confidence_score=confidence_score,
                    tier_classification=tier_classification,
                    photo_verification_result=json.dumps(photo_result),
                    conversation_pattern_flags=json.dumps(
                        conversation_patterns.get("flags", [])
                    ),
                    profile_consistency_score=profile_consistency[
                        "consistency_score"
                    ],
                    created_at=datetime.utcnow(),
                )
                session.add(assessment)

                await session.commit()

                # Format tier for display
                tier_display = tier_classification.replace("_", " ").title()

                # Build response content
                content_text = f"""**Authenticity Assessment Complete**

**Confidence Score**: {confidence_score:.1f}/100
**Tier**: {tier_display}

{explanation}

**Analysis Breakdown:**
- Photo Verification: {photo_result['matches_found']} matches found, Stock photo: {'Yes' if photo_result['stock_photo_detected'] else 'No'}
- Conversation Patterns: {'Automated responses detected' if conversation_patterns['automated_responses_detected'] else 'Natural conversation flow'} ({conversation_patterns['message_count']} messages analyzed)
- Profile Consistency: {profile_consistency['consistency_score']:.1f}% consistent
"""

                return {
                    "content": [{"type": "text", "text": content_text}],
                    "metadata": {
                        "request_id": request_id,
                        "confidence_score": confidence_score,
                        "tier_classification": tier_classification,
                        "processing_time_ms": processing_time,
                        "indicators": {
                            "photo_analysis": photo_result,
                            "conversation_patterns": conversation_patterns,
                            "profile_consistency": profile_consistency,
                        },
                    },
                }

            except Exception as e:
                logger.error(f"Authenticity check failed: {e}", exc_info=True)

                # Record failed request
                processing_time = int(
                    (datetime.utcnow() - start_time).total_seconds() * 1000
                )
                ai_request = AIRequest(
                    id=request_id,
                    user_id=user_id,
                    conversation_id=conversation_id,
                    feature_type=FeatureType.AUTHENTICITY.value,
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
                            "text": f"Failed to complete authenticity check: {str(e)}",
                        }
                    ],
                    "metadata": {
                        "error": "AUTHENTICITY_CHECK_FAILED",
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


def _calculate_confidence_score(
    photo_result: dict[str, Any],
    conversation_patterns: dict[str, Any],
    profile_consistency: dict[str, Any],
) -> float:
    """
    Calculate overall confidence score from individual indicators.

    Weighting:
    - Photo analysis: 40%
    - Conversation patterns: 30%
    - Profile consistency: 30%
    """
    # Photo score (inverted - high confidence means concerns)
    photo_score = min(
        100, photo_result["confidence"] + (photo_result["matches_found"] * 10)
    )

    # Patterns score
    patterns_score = 0
    if conversation_patterns.get("automated_responses_detected", False):
        patterns_score += 50
    patterns_score += len(conversation_patterns.get("flags", [])) * 15
    patterns_score = min(100, patterns_score)

    # Consistency score (inverted - low consistency means concerns)
    consistency_concerns = 100 - profile_consistency["consistency_score"]

    # Weighted average
    overall_score = (
        photo_score * 0.4 + patterns_score * 0.3 + consistency_concerns * 0.3
    )

    return round(overall_score, 2)


def _generate_explanation(
    tier: str,
    photo_result: dict[str, Any],
    conversation_patterns: dict[str, Any],
    profile_consistency: dict[str, Any],
) -> str:
    """Generate user-friendly explanation of assessment."""
    if tier == "insufficient_data":
        return "Insufficient conversation history to perform full assessment. Continue chatting to gather more data."

    concerns = []

    if photo_result.get("stock_photo_detected", False):
        concerns.append("profile photo appears to be a stock image")

    if photo_result.get("matches_found", 0) > 5:
        concerns.append(
            f"photo found on {photo_result['matches_found']} other websites"
        )

    if conversation_patterns.get("automated_responses_detected", False):
        concerns.append("responses may be automated or scripted")

    if "minimal_bio" in profile_consistency.get("inconsistencies_found", []):
        concerns.append("profile has minimal biographical information")

    if len(concerns) == 0:
        return "Profile appears genuine based on available data."

    concerns_text = "; ".join(concerns)
    return f"Some concerns detected: {concerns_text}. Exercise caution and trust your instincts."
