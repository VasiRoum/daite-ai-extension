"""Conversation guidance tool using Claude Agent SDK."""

import json
import logging
import re
import uuid
from datetime import datetime
from typing import Any

from claude_agent_sdk import tool, ClaudeAgentOptions
from sqlalchemy import select

from src.db import get_db_session
from src.models.ai_request import AIRequest, FeatureType, ResultStatus
from src.models.conversation import Conversation
from src.models.conversation_prompt import ConversationPrompt
from src.models.message import Message
from src.services.claude_query_wrapper import ClaudeAPIError, query_claude_with_timeout
from src.services.content_moderation import get_content_moderation_service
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
                    timeout_seconds=90,
                    operation_name=f"Conversation suggestions for {conversation_id}",
                )
            except ClaudeAPIError as e:
                # For MCP tools, return error in content format
                return {
                    "content": [{"type": "text", "text": f"Error: {e.message}"}],
                    "metadata": {"error": True, "retry": True},
                }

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
                    conversation_stage=prompt["suggested_for_stage"],
                    context_explanation=prompt.get("context_explanation"),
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
