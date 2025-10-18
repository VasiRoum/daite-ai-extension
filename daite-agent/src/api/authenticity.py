"""Authenticity verification API endpoints."""

import json
import logging
import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db_session
from src.models.ai_request import AIRequest, FeatureType, ResultStatus
from src.models.authenticity_assessment import AuthenticityAssessment
from src.models.profile import Profile
from src.services.analysis import get_analysis_service
from src.services.pimeyes_client import get_pimeyes_client
from src.services.rate_limiter import RateLimiter
from src.validators import InputValidator, ValidationError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/tools/authenticity", tags=["Authenticity Tool"])


# Request/Response Models
class AuthenticityCheckRequest(BaseModel):
    """Request model for authenticity check."""

    profile_id: str = Field(..., description="ID of profile to verify")
    conversation_id: str = Field(..., description="ID of conversation context")
    requested_by_user_id: str | None = Field(None, description="ID of requesting user")


class PhotoAnalysisResult(BaseModel):
    """Photo analysis result."""

    matches_found: int
    stock_photo_detected: bool
    pimeyes_confidence: float


class ConversationPatternsResult(BaseModel):
    """Conversation patterns result."""

    automated_responses_detected: bool
    message_count: int
    flags: list[str]


class ProfileConsistencyResult(BaseModel):
    """Profile consistency result."""

    consistency_score: float
    inconsistencies_found: list[str]


class AuthenticityAssessmentResult(BaseModel):
    """Authenticity assessment result."""

    confidence_score: float
    tier_classification: str
    indicators: dict[str, Any]
    explanation: str | None = None


class AuthenticityCheckResponse(BaseModel):
    """Response model for authenticity check."""

    request_id: str
    assessment: AuthenticityAssessmentResult
    processing_time_ms: int
    created_at: str


@router.post("/check", response_model=AuthenticityCheckResponse)
async def check_authenticity(
    request: AuthenticityCheckRequest,
    session: AsyncSession = Depends(get_db_session),
) -> AuthenticityCheckResponse:
    """
    Request authenticity verification for a dating profile.

    Analyzes profile using:
    - Photo verification (PimEyes reverse image search)
    - Conversation pattern analysis
    - Profile consistency checks

    Returns three-tier assessment:
    - < 70%: Insufficient data
    - 70-85%: Some concerns detected
    - > 85%: High confidence concerns
    """
    start_time = datetime.utcnow()

    # Generate request ID
    request_id = f"req-{uuid.uuid4().hex[:8]}"

    # Validate and sanitize inputs
    try:
        validated_profile_id = InputValidator.validate_profile_id(request.profile_id)
        validated_conversation_id = InputValidator.validate_conversation_id(
            request.conversation_id
        )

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
    profile_id = validated_profile_id
    conversation_id = validated_conversation_id

    # Check rate limit
    rate_limiter = RateLimiter()
    is_allowed, remaining, reset_at = await rate_limiter.check_rate_limit(
        session, user_id, FeatureType.AUTHENTICITY
    )

    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "RATE_LIMIT_EXCEEDED",
                "message": "You have exceeded the limit of 10 authenticity checks per hour",
                "rate_limit": {
                    "limit": 10,
                    "remaining": remaining,
                    "reset_at": reset_at.isoformat() if reset_at else None,
                },
            },
        )

    # Fetch profile
    profile = await session.get(Profile, profile_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "PROFILE_NOT_FOUND", "message": "Profile not found"},
        )

    try:
        # 1. Photo analysis using PimEyes
        pimeyes_client = get_pimeyes_client()
        photo_result = await pimeyes_client.reverse_image_search(profile.photo_url)

        photo_analysis = PhotoAnalysisResult(
            matches_found=photo_result["matches_found"],
            stock_photo_detected=photo_result["stock_photo_detected"],
            pimeyes_confidence=photo_result["confidence"],
        )

        # 2. Conversation pattern analysis
        analysis_service = get_analysis_service()
        conversation_patterns = await analysis_service.analyze_conversation_patterns(
            session, conversation_id
        )

        patterns_result = ConversationPatternsResult(**conversation_patterns)

        # 3. Profile consistency check
        profile_consistency = await analysis_service.analyze_profile_consistency(
            session, profile_id, conversation_id
        )

        consistency_result = ProfileConsistencyResult(**profile_consistency)

        # 4. Calculate overall confidence score
        confidence_score = calculate_confidence_score(
            photo_analysis, patterns_result, consistency_result
        )

        # 5. Determine tier classification
        tier_classification = analysis_service.calculate_three_tier_classification(
            confidence_score
        )

        # 6. Generate explanation
        explanation = generate_explanation(
            tier_classification, photo_analysis, patterns_result, consistency_result
        )

        # Calculate processing time
        processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        # Create AI request record
        ai_request = AIRequest(
            id=request_id,
            user_id=user_id,
            conversation_id=conversation_id,
            feature_type=FeatureType.AUTHENTICITY.value,
            request_data=json.dumps(request.model_dump()),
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
            photo_verification_result=json.dumps(photo_analysis.model_dump()),
            conversation_pattern_flags=json.dumps(patterns_result.flags),
            profile_consistency_score=consistency_result.consistency_score,
            created_at=datetime.utcnow(),
        )
        session.add(assessment)

        await session.commit()

        # Build response
        return AuthenticityCheckResponse(
            request_id=request_id,
            assessment=AuthenticityAssessmentResult(
                confidence_score=confidence_score,
                tier_classification=tier_classification,
                indicators={
                    "photo_analysis": photo_analysis.model_dump(),
                    "conversation_patterns": patterns_result.model_dump(),
                    "profile_consistency": consistency_result.model_dump(),
                },
                explanation=explanation,
            ),
            processing_time_ms=processing_time,
            created_at=datetime.utcnow().isoformat(),
        )

    except Exception as e:
        logger.error(f"Authenticity check failed: {e}", exc_info=True)

        # Record failed request
        processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        ai_request = AIRequest(
            id=request_id,
            user_id=user_id,
            conversation_id=conversation_id,
            feature_type=FeatureType.AUTHENTICITY.value,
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
                "error": "AUTHENTICITY_CHECK_FAILED",
                "message": "Failed to complete authenticity check",
            },
        )


def calculate_confidence_score(
    photo: PhotoAnalysisResult,
    patterns: ConversationPatternsResult,
    consistency: ProfileConsistencyResult,
) -> float:
    """
    Calculate overall confidence score from individual indicators.

    Weighting:
    - Photo analysis: 40%
    - Conversation patterns: 30%
    - Profile consistency: 30%

    Args:
        photo: Photo analysis result
        patterns: Conversation patterns result
        consistency: Profile consistency result

    Returns:
        Confidence score (0-100)
    """
    # Photo score (inverted - high confidence means concerns)
    photo_score = min(100, photo.pimeyes_confidence + (photo.matches_found * 10))

    # Patterns score
    patterns_score = 0
    if patterns.automated_responses_detected:
        patterns_score += 50
    patterns_score += len(patterns.flags) * 15
    patterns_score = min(100, patterns_score)

    # Consistency score (inverted - low consistency means concerns)
    consistency_concerns = 100 - consistency.consistency_score

    # Weighted average
    overall_score = (
        photo_score * 0.4 + patterns_score * 0.3 + consistency_concerns * 0.3
    )

    return round(overall_score, 2)


def generate_explanation(
    tier: str,
    photo: PhotoAnalysisResult,
    patterns: ConversationPatternsResult,
    consistency: ProfileConsistencyResult,
) -> str:
    """
    Generate user-friendly explanation of assessment.

    Args:
        tier: Tier classification
        photo: Photo analysis result
        patterns: Conversation patterns result
        consistency: Profile consistency result

    Returns:
        Explanation string
    """
    if tier == "insufficient_data":
        return "Insufficient conversation history to perform full assessment. Continue chatting to gather more data."

    concerns = []

    if photo.stock_photo_detected:
        concerns.append("profile photo appears to be a stock image")

    if photo.matches_found > 5:
        concerns.append(f"photo found on {photo.matches_found} other websites")

    if patterns.automated_responses_detected:
        concerns.append("responses may be automated or scripted")

    if "minimal_bio" in consistency.inconsistencies_found:
        concerns.append("profile has minimal biographical information")

    if len(concerns) == 0:
        return "Profile appears genuine based on available data."

    concerns_text = "; ".join(concerns)
    return f"Some concerns detected: {concerns_text}. Exercise caution and trust your instincts."
