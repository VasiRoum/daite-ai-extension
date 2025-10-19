"""Conversation suggestions API endpoint.

Lightweight wrapper that delegates to the suggest_conversation MCP tool.
"""

import json
import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from src.tools.conversation import suggest_conversation_tool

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
    context_explanation: str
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
) -> ConversationSuggestionResponse:
    """
    Generate conversation suggestions by delegating to MCP tool.

    This is a lightweight wrapper around the suggest_conversation MCP tool.
    """
    try:
        # Call the MCP tool's handler
        # The @tool decorator creates an SdkMcpTool with a handler attribute
        tool_result = await suggest_conversation_tool.handler(request.model_dump())

        # MCP tool returns {"content": [...], "isError": bool, "metadata": {...}}
        if tool_result.get("isError"):
            # Extract error from content
            error_content = tool_result.get("content", [{}])[0]
            error_text = error_content.get("text", "{}")
            error_data = json.loads(error_text)

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "error": error_data.get("error", "CONVERSATION_SUGGESTION_FAILED"),
                    "message": error_data.get("message", "Failed to generate conversation suggestions"),
                },
            )

        # Extract response from content
        if "content" in tool_result:
            content = tool_result["content"]
            if content and len(content) > 0:
                # Parse JSON from content text
                response_text = content[0].get("text", "{}")
                response_data = json.loads(response_text)

                # Convert to response model
                prompts = []
                for prompt in response_data.get("prompts", []):
                    prompts.append(
                        ConversationPromptResult(
                            prompt_text=prompt["prompt_text"],
                            relevance_score=prompt["relevance_score"],
                            prompt_type=prompt.get("prompt_type", "question"),
                            context_explanation=prompt.get("context_explanation", ""),
                            suggested_for_stage=prompt["suggested_for_stage"],
                        )
                    )

                return ConversationSuggestionResponse(
                    request_id=response_data.get("request_id", "unknown"),
                    prompts=prompts,
                    conversation_stage=response_data.get("conversation_stage", "initial"),
                    processing_time_ms=response_data.get("processing_time_ms", 0),
                    created_at=response_data.get("created_at", ""),
                )

        # If no content, return empty response
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "NO_RESPONSE",
                "message": "Tool returned empty response",
            },
        )

    except HTTPException:
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse tool response: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INVALID_RESPONSE",
                "message": "Failed to parse tool response",
            },
        )
    except Exception as e:
        logger.error(f"Conversation suggestion wrapper failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "CONVERSATION_SUGGESTION_FAILED",
                "message": str(e),
            },
        )
