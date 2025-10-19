"""Authenticity verification API endpoints."""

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
from src.models.ai_request import AIRequest, FeatureType, ResultStatus
from src.models.authenticity_assessment import AuthenticityAssessment
from src.models.conversation import Conversation
from src.models.message import Message
from src.models.profile import Profile
from src.services.claude_query_wrapper import (
    ClaudeAPIError,
    convert_claude_error_to_http,
    query_claude_with_timeout,
)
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

        # 2. Fetch conversation and messages for Claude analysis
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
        context_parts.append("**PROFILE DATA:**")
        context_parts.append(f"Username: {profile.username}")
        context_parts.append(f"Bio: {profile.bio or '(empty)'}")
        context_parts.append(f"Age: {profile.age or '(not specified)'}")
        context_parts.append("")

        context_parts.append("**PHOTO VERIFICATION RESULTS:**")
        context_parts.append(f"Matches found online: {photo_analysis.matches_found}")
        context_parts.append(f"Stock photo detected: {photo_analysis.stock_photo_detected}")
        context_parts.append(f"PimEyes confidence: {photo_analysis.pimeyes_confidence:.1f}%")
        context_parts.append("")

        context_parts.append("**CONVERSATION HISTORY:**")
        context_parts.append(f"Total messages: {len(messages)}")
        context_parts.append("")
        for msg in messages:
            sender = "Profile User" if msg.sender_id == profile.user_id else "Other User"
            context_parts.append(f"{sender}: {msg.content}")

        context = "\n".join(context_parts)

        # Use Claude to perform agentic scam detection analysis
        claude_prompt = f"""You are an expert dating profile fraud detection specialist.

{context}

**YOUR TASK:**
Analyze this dating profile for authenticity concerns using deep pattern recognition.

**THINK STEP-BY-STEP:**
1. **Photo Analysis**: What do the photo verification results tell us? High matches could indicate stolen photos or catfishing.
2. **Conversation Patterns**: Analyze the messages for:
   - Automated/scripted responses
   - Inconsistent personality
   - Excessive flattery or love-bombing
   - Requests for money, gift cards, or personal info
   - Grammar patterns suggesting non-native speaker (potential scammer)
   - Evasiveness about meeting in person
3. **Profile Consistency**: Does the profile data match the conversation style?
4. **Red Flags**: Identify specific concerning behaviors
5. **Overall Assessment**: Synthesize all signals into a confidence score

**OUTPUT FORMAT (JSON only):**
{{
  "confidence_score": 0-100,
  "tier_classification": "insufficient_data|some_concerns|high_confidence_concerns",
  "conversation_patterns": {{
    "automated_responses_detected": true|false,
    "message_count": {len(messages)},
    "flags": ["specific flag 1", "specific flag 2"]
  }},
  "profile_consistency": {{
    "consistency_score": 0-100,
    "inconsistencies_found": ["issue 1", "issue 2"]
  }},
  "red_flags": [
    {{"type": "scam_pattern", "severity": "high|medium|low", "evidence": "specific evidence"}}
  ],
  "explanation": "User-friendly explanation of the assessment",
  "recommendation": "Clear action recommendation"
}}

**TIER GUIDELINES:**
- < 70: insufficient_data (not enough conversation history)
- 70-85: some_concerns (minor red flags detected)
- > 85: high_confidence_concerns (multiple serious red flags)

Output ONLY the JSON, nothing else."""

        # Use Claude Agent SDK query()
        options = ClaudeAgentOptions(
            system_prompt="""You are an expert dating profile fraud detection specialist with years of experience identifying catfishing, romance scams, and fake profiles.

Your analysis should be:
- Evidence-based and specific
- Consider cultural differences and false positives
- Focus on protecting users from harm
- Balanced - don't cry wolf on genuine profiles
- Clear about confidence levels""",
            model="claude-sonnet-4-5-20250929",  # Extended thinking enabled automatically
            permission_mode="bypassPermissions",
        )

        # Query Claude with timeout and error handling
        try:
            response_text = await query_claude_with_timeout(
                prompt=claude_prompt,
                options=options,
                timeout_seconds=90,
                operation_name=f"Authenticity check for profile {profile_id}",
            )
        except ClaudeAPIError as e:
            raise convert_claude_error_to_http(e)

        logger.info(f"Received authenticity assessment: {len(response_text)} characters")

        # Parse JSON response
        try:
            assessment_data = json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                assessment_data = json.loads(json_match.group(1))
            else:
                raise ValueError(f"Failed to parse JSON from Claude response: {response_text[:200]}")

        # Extract results
        confidence_score = assessment_data["confidence_score"]
        tier_classification = assessment_data["tier_classification"]
        patterns_result = ConversationPatternsResult(**assessment_data["conversation_patterns"])
        consistency_result = ProfileConsistencyResult(**assessment_data["profile_consistency"])
        explanation = assessment_data["explanation"]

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
