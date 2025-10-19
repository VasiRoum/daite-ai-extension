"""Authenticity verification tool for Claude Agent SDK."""

import json
import logging
import re
import uuid
from datetime import datetime
from typing import Any

from claude_agent_sdk import tool, ClaudeAgentOptions
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from src.db import get_db_session
from src.models.ai_request import AIRequest, FeatureType, ResultStatus
from src.models.authenticity_assessment import AuthenticityAssessment
from src.models.conversation import Conversation
from src.models.message import Message
from src.models.profile import Profile
from src.services.claude_query_wrapper import ClaudeAPIError, query_claude_with_timeout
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

            # Fetch profile with user relationship eagerly loaded
            stmt = select(Profile).where(Profile.id == profile_id).options(joinedload(Profile.user))
            result = await session.execute(stmt)
            profile = result.scalar_one_or_none()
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
                photo_result = await pimeyes_client.reverse_image_search(profile.photo_url)

                # 2. Fetch conversation and messages for Claude analysis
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

                # Build context for Claude
                context_parts = []
                context_parts.append("**PROFILE DATA:**")
                context_parts.append(f"Username: {profile.user.username}")
                context_parts.append(f"Bio: {profile.bio or '(empty)'}")
                context_parts.append(f"Age: {profile.age or '(not specified)'}")
                context_parts.append("")

                context_parts.append("**PHOTO VERIFICATION RESULTS:**")
                context_parts.append(f"Matches found online: {photo_result['matches_found']}")
                context_parts.append(f"Stock photo detected: {photo_result['stock_photo_detected']}")
                context_parts.append(f"PimEyes confidence: {photo_result['confidence']:.1f}%")
                context_parts.append("")

                context_parts.append("**CONVERSATION HISTORY:**")
                context_parts.append(f"Total messages: {len(messages)}")
                context_parts.append("")
                for msg in messages:
                    sender = "Profile User" if msg.sender_id == profile.user_id else "Other User"
                    context_parts.append(f"{sender}: {msg.content}")

                context = "\n".join(context_parts)

                # Use Claude Agent SDK query() for agentic scam detection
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
  "recommendation": "Clear action recommendation",
  "evidence_summary": "Brief summary of key evidence"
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
                    return {
                        "content": [{"type": "text", "text": f"Error: {e.message}"}],
                        "metadata": {"error": True, "retry": True},
                    }

                logger.info(f"Received authenticity assessment: {len(response_text)} characters")

                # Parse JSON response
                try:
                    assessment = json.loads(response_text)
                except json.JSONDecodeError:
                    # Try to extract JSON from markdown code blocks
                    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
                    if json_match:
                        assessment = json.loads(json_match.group(1))
                    else:
                        raise ValueError(f"Failed to parse JSON from Claude response: {response_text[:200]}")

                confidence_score = assessment["confidence_score"]
                tier_classification = assessment["tier_classification"]
                explanation = assessment.get("recommendation", "Assessment complete")
                evidence_summary = assessment.get("evidence_summary", "")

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
                conversation_patterns = assessment.get("conversation_patterns", {})
                profile_consistency_data = assessment.get("profile_consistency", {})

                db_assessment = AuthenticityAssessment(
                    id=f"assess-{uuid.uuid4().hex[:8]}",
                    ai_request_id=request_id,
                    profile_id=profile_id,
                    confidence_score=confidence_score,
                    tier_classification=tier_classification,
                    photo_verification_result=json.dumps(photo_result),
                    conversation_pattern_flags=json.dumps(
                        conversation_patterns.get("flags", [])
                    ),
                    profile_consistency_score=profile_consistency_data.get(
                        "consistency_score", 0.0
                    ),
                    created_at=datetime.utcnow(),
                )
                session.add(db_assessment)

                await session.commit()

                # Format tier for display
                tier_display = tier_classification.replace("_", " ").title()

                # Build red flags list
                red_flags_text = ""
                if assessment.get("red_flags"):
                    red_flags_text = "\n**🚩 Red Flags Detected:**\n"
                    for flag in assessment["red_flags"]:
                        severity_emoji = "⚠️" if flag.get("severity") == "medium" else "🔴"
                        red_flags_text += f"{severity_emoji} {flag.get('type', 'unknown')}: {flag.get('evidence', 'No details')}\n"

                content_text = f"""**🔍 Authenticity Assessment Complete**

**Confidence Score**: {confidence_score:.1f}/100
**Tier**: {tier_display}

**Assessment**: {explanation}

{red_flags_text}

**Profile Consistency**: {assessment.get('profile_consistency', {}).get('consistency_score', 0):.1f}/100

**Evidence**: {evidence_summary}
"""

                return {
                    "content": [{"type": "text", "text": content_text}],
                    "metadata": {
                        "request_id": request_id,
                        "confidence_score": confidence_score,
                        "tier_classification": tier_classification,
                        "processing_time_ms": processing_time,
                        "assessment": assessment,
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
