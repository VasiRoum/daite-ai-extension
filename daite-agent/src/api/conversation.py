"""Conversation suggestions API endpoints."""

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
from src.models.conversation import Conversation
from src.models.conversation_prompt import ConversationPrompt
from src.models.message import Message
from src.services.claude_query_wrapper import (
    ClaudeAPIError,
    convert_claude_error_to_http,
    query_claude_with_timeout,
)
from src.services.content_moderation import get_content_moderation_service
from src.services.rate_limiter import RateLimiter
from src.validators import InputValidator, ValidationError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/tools/conversation", tags=["Conversation Tool"])


# Request/Response Models
class ConversationSuggestionRequest(BaseModel):
    """Request model for conversation suggestions."""

    conversation_id: str = Field(..., description="ID of conversation to analyze")
    requested_by_user_id: str | None = Field(None, description="ID of requesting user")
    max_suggestions: int = Field(5, ge=3, le=5, description="Maximum suggestions (3-5)")


class ConversationPromptResult(BaseModel):
    """Conversation prompt result."""

    prompt_text: str
    relevance_score: float
    prompt_type: str
    context_explanation: str | None = None
    suggested_for_stage: str


class ConversationSuggestionResponse(BaseModel):
    """Response model for conversation suggestions."""

    request_id: str
    prompts: list[ConversationPromptResult]
    conversation_stage: str
    processing_time_ms: int
    created_at: str


@router.post("/suggest", response_model=ConversationSuggestionResponse)
async def suggest_conversation(
    request: ConversationSuggestionRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ConversationSuggestionResponse:
    """
    Generate conversation continuation suggestions.

    Analyzes conversation history and provides 3-5 contextual prompts based on:
    - Conversation stage (initial, mid, stalled, transition)
    - Chat history and profile context
    - Claude AI-generated natural suggestions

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
        validated_max_suggestions = InputValidator.validate_max_suggestions(
            request.max_suggestions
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

    # Get user ID from request or use default
    user_id = validated_user_id
    conversation_id = validated_conversation_id
    max_suggestions = validated_max_suggestions

    # Check rate limit
    rate_limiter = RateLimiter()
    is_allowed, remaining, reset_at = await rate_limiter.check_rate_limit(
        session, user_id, FeatureType.CONVERSATION
    )

    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "RATE_LIMIT_EXCEEDED",
                "message": "You have exceeded the limit of 10 conversation suggestions per hour",
                "rate_limit": {
                    "limit": 10,
                    "remaining": remaining,
                    "reset_at": reset_at.isoformat() if reset_at else None,
                },
            },
        )

    try:
        # Check for harmful content
        content_moderation = get_content_moderation_service()
        has_harmful, content_flags = await content_moderation.detect_harmful_content(
            session, conversation_id
        )

        if has_harmful:
            processing_time = int(
                (datetime.utcnow() - start_time).total_seconds() * 1000
            )

            # Determine action based on flags
            action = "report"
            if "threats" in content_flags:
                action = "end_conversation"
            elif "hate_speech" in content_flags:
                action = "report"
            elif "scam_attempt" in content_flags:
                action = "report"

            logger.warning(
                f"Harmful content detected in conversation {conversation_id}. Flags: {content_flags}. Action: {action}"
            )

            # Record request with harmful content status
            ai_request = AIRequest(
                id=request_id,
                user_id=user_id,
                conversation_id=conversation_id,
                feature_type=FeatureType.CONVERSATION.value,
                request_data=json.dumps(request.model_dump()),
                processing_time_ms=processing_time,
                result_status=ResultStatus.ERROR.value,
                error_message=f"Harmful content detected: {', '.join(content_flags)}",
                created_at=datetime.utcnow(),
            )
            session.add(ai_request)
            await session.commit()

            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "HARMFUL_CONTENT_DETECTED",
                    "message": "The conversation contains potentially harmful or inappropriate content",
                    "action_required": action,
                    "content_flags": content_flags,
                },
            )

        # Fetch conversation and messages for context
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
        context_parts.append("**CONVERSATION CONTEXT:**")
        context_parts.append(f"Participants: {conversation.user1_id} and {conversation.user2_id}")
        context_parts.append(f"Total messages: {len(messages)}")
        context_parts.append("")
        context_parts.append("**FULL CONVERSATION:**")
        for msg in messages:
            sender = "User A" if msg.sender_id == conversation.user1_id else "User B"
            context_parts.append(f"{sender}: {msg.content}")

        context = "\n".join(context_parts)

        # Build prompt for Claude with agentic reasoning
        claude_prompt = f"""You are an elite dating conversation coach specializing in witty, charming communication.

{context}

**YOUR TASK:**
Analyze this conversation deeply and generate {max_suggestions} contextual conversation suggestions for the requesting user.

**THINK STEP-BY-STEP:**
1. **Deep Analysis**: What's the conversation dynamic? Energy level? Rapport stage?
2. **Strategic Intent**: What move would naturally progress this connection?
3. **Craft with Precision**: Create suggestions that feel authentic, not scripted
4. **Self-Critique**: Would YOU actually say this? Is it too try-hard? Too boring?

**OUTPUT FORMAT (JSON only):**
{{
  "conversation_stage": "initial|mid|stalled|transition",
  "suggestions": [
    {{
      "prompt_text": "Your witty, natural suggestion here",
      "relevance_score": 85,
      "prompt_type": "question|compliment|callback|playful",
      "context_explanation": "Why this works in this context",
      "suggested_for_stage": "Same as conversation_stage"
    }}
  ]
}}

Remember: BORING is worse than slightly forward. GENERIC is worse than taking a small risk.
Output ONLY the JSON, nothing else."""

        # Use Claude Agent SDK query() with extended thinking
        options = ClaudeAgentOptions(
            system_prompt="""You are an elite dating conversation coach with expertise in witty, charming communication.

Your suggestions should:
- Feel authentic and personalized
- Match the conversation's tone and energy
- Avoid clichés and generic responses
- Take calculated risks to stand out
- Build genuine connection, not just fill silence

Think deeply about context, personality, and timing before every suggestion.""",
            model="claude-sonnet-4-5-20250929",  # Extended thinking enabled automatically
            permission_mode="bypassPermissions",
        )

        # Query Claude with timeout and error handling
        try:
            response_text = await query_claude_with_timeout(
                prompt=claude_prompt,
                options=options,
                timeout_seconds=90,  # Extended thinking can take ~20-30s
                operation_name=f"Conversation suggestions for {conversation_id}",
            )
        except ClaudeAPIError as e:
            raise convert_claude_error_to_http(e)

        logger.info(f"Received response: {len(response_text)} characters")

        # Parse JSON response
        try:
            suggestions_data = json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                suggestions_data = json.loads(json_match.group(1))
            else:
                raise ValueError(f"Failed to parse JSON from Claude response: {response_text[:200]}")

        conversation_stage = suggestions_data["conversation_stage"]
        prompts = suggestions_data["suggestions"]

        # Calculate processing time
        processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        # Verify processing time is under 3 seconds
        if processing_time > 3000:
            logger.warning(
                f"Conversation suggestions took {processing_time}ms (over 3s limit)"
            )

        # Create AI request record
        ai_request = AIRequest(
            id=request_id,
            user_id=user_id,
            conversation_id=conversation_id,
            feature_type=FeatureType.CONVERSATION.value,
            request_data=json.dumps(request.model_dump()),
            processing_time_ms=processing_time,
            result_status=ResultStatus.SUCCESS.value,
            created_at=datetime.utcnow(),
        )
        session.add(ai_request)

        # Create conversation prompt records
        prompt_results = []
        for prompt in prompts:
            conversation_prompt = ConversationPrompt(
                id=f"prompt-{uuid.uuid4().hex[:8]}",
                ai_request_id=request_id,
                prompt_text=prompt["prompt_text"],
                relevance_score=prompt["relevance_score"],
                conversation_stage=prompt["suggested_for_stage"],
                context_explanation=prompt.get("context_explanation"),
                created_at=datetime.utcnow(),
            )
            session.add(conversation_prompt)

            prompt_results.append(
                ConversationPromptResult(
                    prompt_text=prompt["prompt_text"],
                    relevance_score=prompt["relevance_score"],
                    prompt_type=prompt.get("prompt_type", "general"),  # Default if not provided
                    context_explanation=prompt.get("context_explanation"),
                    suggested_for_stage=prompt["suggested_for_stage"],
                )
            )

        await session.commit()

        # Build response
        return ConversationSuggestionResponse(
            request_id=request_id,
            prompts=prompt_results,
            conversation_stage=conversation_stage,
            processing_time_ms=processing_time,
            created_at=datetime.utcnow().isoformat(),
        )

    except HTTPException:
        # Re-raise HTTP exceptions
        raise

    except ValueError as e:
        logger.error(f"Conversation not found: {e}")
        processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        # Record failed request
        ai_request = AIRequest(
            id=request_id,
            user_id=user_id,
            conversation_id=conversation_id,
            feature_type=FeatureType.CONVERSATION.value,
            request_data=json.dumps(request.model_dump()),
            processing_time_ms=processing_time,
            result_status=ResultStatus.ERROR.value,
            error_message=str(e),
            created_at=datetime.utcnow(),
        )
        session.add(ai_request)
        await session.commit()

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "CONVERSATION_NOT_FOUND",
                "message": str(e),
            },
        )

    except Exception as e:
        logger.error(f"Conversation suggestion failed: {e}", exc_info=True)
        processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        # Record failed request
        ai_request = AIRequest(
            id=request_id,
            user_id=user_id,
            conversation_id=conversation_id,
            feature_type=FeatureType.CONVERSATION.value,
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
                "error": "CONVERSATION_SUGGESTION_FAILED",
                "message": "Failed to generate conversation suggestions",
            },
        )
