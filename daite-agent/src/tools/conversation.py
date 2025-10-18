"""Conversation guidance tool using Claude Agent SDK."""

import json
import logging
import uuid
from datetime import datetime
from typing import Any

from claude_agent_sdk import tool
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db_session
from src.models.ai_request import AIRequest, FeatureType, ResultStatus
from src.models.conversation_prompt import ConversationPrompt
from src.services.analysis import get_analysis_service
from src.services.prompt_generator import get_prompt_generator
from src.services.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


@tool(
    "suggest_conversation",
    "Generate contextual conversation continuation suggestions based on chat history and stage",
    {
        "conversation_id": str,
        "requested_by_user_id": str,
        "max_suggestions": int,
    },
)
async def suggest_conversation_tool(args: dict[str, Any]) -> dict[str, Any]:
    """
    Generate 3-5 conversation prompts using Claude API.

    Args:
        args: Dictionary with:
            - conversation_id: ID of conversation to analyze
            - requested_by_user_id: ID of requesting user
            - max_suggestions: Maximum suggestions (3-5, default 5)

    Returns:
        Dictionary with:
            - request_id: Unique request identifier
            - prompts: List of conversation suggestions
            - conversation_stage: Detected stage
            - processing_time_ms: Processing time
            - created_at: Timestamp
            - error: Error information if harmful content detected

    Raises:
        ValueError: Invalid input parameters
        HTTPException: Rate limit exceeded or harmful content
    """
    start_time = datetime.utcnow()

    # Extract and validate parameters
    conversation_id = args.get("conversation_id")
    user_id = args.get("requested_by_user_id", "user-001")
    max_suggestions = args.get("max_suggestions", 5)

    if not conversation_id:
        raise ValueError("conversation_id is required")

    if not isinstance(max_suggestions, int) or max_suggestions < 3 or max_suggestions > 5:
        max_suggestions = 5

    # Generate request ID
    request_id = f"req-{uuid.uuid4().hex[:8]}"

    # Get database session
    async for session in get_db_session():
        try:
            # Check rate limit
            rate_limiter = RateLimiter()
            is_allowed, remaining, reset_at = await rate_limiter.check_rate_limit(
                session, user_id, FeatureType.CONVERSATION
            )

            if not is_allowed:
                processing_time = int(
                    (datetime.utcnow() - start_time).total_seconds() * 1000
                )
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(
                                {
                                    "error": "RATE_LIMIT_EXCEEDED",
                                    "message": "You have exceeded the limit of 10 conversation suggestions per hour",
                                    "rate_limit": {
                                        "limit": 10,
                                        "remaining": remaining,
                                        "reset_at": reset_at.isoformat() if reset_at else None,
                                    },
                                    "processing_time_ms": processing_time,
                                }
                            ),
                        }
                    ],
                    "isError": True,
                }

            # Check for harmful content
            analysis_service = get_analysis_service()
            has_harmful, content_flags = await analysis_service.detect_harmful_content(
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
                    request_data=json.dumps(args),
                    processing_time_ms=processing_time,
                    result_status=ResultStatus.ERROR.value,
                    error_message=f"Harmful content detected: {', '.join(content_flags)}",
                    created_at=datetime.utcnow(),
                )
                session.add(ai_request)
                await session.commit()

                return {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(
                                {
                                    "error": "HARMFUL_CONTENT_DETECTED",
                                    "message": "The conversation contains potentially harmful or inappropriate content",
                                    "action_required": action,
                                    "content_flags": content_flags,
                                    "processing_time_ms": processing_time,
                                }
                            ),
                        }
                    ],
                    "isError": True,
                }

            # Detect conversation stage
            conversation_stage = await analysis_service.detect_conversation_stage(
                session, conversation_id
            )

            # Generate conversation prompts
            prompt_generator = get_prompt_generator()
            prompts = await prompt_generator.generate_conversation_prompts(
                session, conversation_id, conversation_stage, max_suggestions
            )

            # Calculate processing time
            processing_time = int(
                (datetime.utcnow() - start_time).total_seconds() * 1000
            )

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
                request_data=json.dumps(args),
                processing_time_ms=processing_time,
                result_status=ResultStatus.SUCCESS.value,
                created_at=datetime.utcnow(),
            )
            session.add(ai_request)

            # Create conversation prompt records
            for prompt in prompts:
                conversation_prompt = ConversationPrompt(
                    id=f"prompt-{uuid.uuid4().hex[:8]}",
                    ai_request_id=request_id,
                    prompt_text=prompt["prompt_text"],
                    relevance_score=prompt["relevance_score"],
                    prompt_type=prompt["prompt_type"],
                    context_explanation=prompt.get("context_explanation"),
                    suggested_for_stage=prompt["suggested_for_stage"],
                    created_at=datetime.utcnow(),
                )
                session.add(conversation_prompt)

            await session.commit()

            # Build response
            response_data = {
                "request_id": request_id,
                "prompts": prompts,
                "conversation_stage": conversation_stage,
                "processing_time_ms": processing_time,
                "created_at": datetime.utcnow().isoformat(),
            }

            return {
                "content": [
                    {"type": "text", "text": json.dumps(response_data, indent=2)}
                ]
            }

        except ValueError as e:
            processing_time = int(
                (datetime.utcnow() - start_time).total_seconds() * 1000
            )

            # Record failed request
            ai_request = AIRequest(
                id=request_id,
                user_id=user_id,
                conversation_id=conversation_id,
                feature_type=FeatureType.CONVERSATION.value,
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
                        "text": json.dumps(
                            {
                                "error": "CONVERSATION_NOT_FOUND",
                                "message": str(e),
                                "processing_time_ms": processing_time,
                            }
                        ),
                    }
                ],
                "isError": True,
            }

        except Exception as e:
            logger.error(f"Conversation suggestion failed: {e}", exc_info=True)
            processing_time = int(
                (datetime.utcnow() - start_time).total_seconds() * 1000
            )

            # Record failed request
            ai_request = AIRequest(
                id=request_id,
                user_id=user_id,
                conversation_id=conversation_id,
                feature_type=FeatureType.CONVERSATION.value,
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
                        "text": json.dumps(
                            {
                                "error": "CONVERSATION_SUGGESTION_FAILED",
                                "message": "Failed to generate conversation suggestions",
                                "processing_time_ms": processing_time,
                            }
                        ),
                    }
                ],
                "isError": True,
            }
