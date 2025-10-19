"""Agent conversation API endpoint.

Allows frontend to interact with D-AI-TE agent via Claude Agent SDK.
"""

import json
import logging
import uuid
from datetime import datetime

from claude_agent_sdk import ClaudeAgentOptions, query
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_db_session
from src.models.ai_request import AIRequest, FeatureType, ResultStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/agent", tags=["Agent"])


# Request/Response Models
class AgentRequest(BaseModel):
    """Request model for agent interaction."""

    conversation_id: str = Field(..., description="ID of conversation context")
    user_message: str = Field(..., description="User's message to the agent")
    user_id: str | None = Field(None, description="ID of requesting user")
    available_tools: list[str] | None = Field(
        None,
        description="Tools agent can use (authenticity, location, conversation). If None, all tools available.",
    )


class AgentResponse(BaseModel):
    """Response model for agent interaction."""

    request_id: str
    agent_message: str
    tools_used: list[str]
    processing_time_ms: int
    created_at: str


@router.post("/chat", response_model=AgentResponse)
async def chat_with_agent(
    request: AgentRequest,
    session: AsyncSession = Depends(get_db_session),
) -> AgentResponse:
    """
    Chat with D-AI-TE agent.

    The agent has access to three tools:
    - check_authenticity: Verify profile authenticity
    - suggest_locations: Generate location suggestions
    - suggest_conversation: Get conversation guidance

    The agent will automatically decide which tools to use based on
    the conversation context and user's message.

    Example prompts:
    - "Is this profile real?" → Uses check_authenticity
    - "Where should we go for our date?" → Uses suggest_locations
    - "What should I say next?" → Uses suggest_conversation
    """
    start_time = datetime.utcnow()
    request_id = f"req-{uuid.uuid4().hex[:8]}"
    user_id = request.user_id or "user-001"

    logger.info(
        f"Agent request {request_id}: conversation={request.conversation_id}, "
        f"message='{request.user_message[:50]}...'"
    )

    try:
        # Build context-aware prompt for Claude
        prompt = f"""You are D-AI-TE, an AI assistant for dating app users.

**CONVERSATION ID**: {request.conversation_id}
**USER MESSAGE**: {request.user_message}

**YOUR CAPABILITIES**:
You have access to three specialized tools:

1. **check_authenticity** - Verify if a dating profile is authentic
   - Analyzes photos, conversation patterns, profile consistency
   - Use when users ask about profile authenticity or safety

2. **suggest_locations** - Suggest date venues based on conversation
   - Analyzes interests from conversation history
   - Finds nearby venues matching user preferences
   - Use when users ask "where should we go?" or discuss date locations

3. **suggest_conversation** - Generate conversation prompts
   - Helps users with what to say next
   - Creates engaging conversation starters
   - Use when users ask for conversation help

**INSTRUCTIONS**:
- Analyze the user's message and conversation context
- Decide which tool(s) would be most helpful
- Use the tools to gather information
- Provide a friendly, helpful response based on tool results
- If no tools are needed, just respond conversationally

Please help the user with their request."""

        # Configure agent options with MCP server
        from src.agent import mcp_server

        allowed_tools = request.available_tools or [
            "check_authenticity",
            "suggest_locations",
            "suggest_conversation",
        ]

        options = ClaudeAgentOptions(
            model="claude-sonnet-4-5-20250929",
            mcp_servers={"daite-agent": mcp_server},
            allowed_tools=allowed_tools,
            permission_mode="bypassPermissions",
        )

        # Query the agent (returns AsyncIterator[Message])
        logger.info(f"Querying agent with tools: {allowed_tools}")

        # Collect all messages from the agent
        agent_messages = []
        tools_used = []

        async for message in query(prompt=prompt, options=options):
            agent_messages.append(message)

            # Track tool uses if present in message
            if hasattr(message, "tool_uses") and message.tool_uses:
                for tool_use in message.tool_uses:
                    if hasattr(tool_use, "name"):
                        tools_used.append(tool_use.name)

        # Extract text content from the final message
        if agent_messages:
            final_message = agent_messages[-1]

            # Try to extract result field (for ResultMessage)
            if hasattr(final_message, "result"):
                agent_message = str(final_message.result)
            elif hasattr(final_message, "content"):
                # Content could be string or list of content blocks
                if isinstance(final_message.content, str):
                    agent_message = final_message.content
                elif isinstance(final_message.content, list):
                    # Extract text from content blocks
                    text_parts = []
                    for block in final_message.content:
                        if hasattr(block, "text"):
                            text_parts.append(block.text)
                        elif isinstance(block, dict) and "text" in block:
                            text_parts.append(block["text"])
                    agent_message = "\n".join(text_parts)
                else:
                    agent_message = str(final_message.content)
            else:
                agent_message = str(final_message)
        else:
            agent_message = ""

        logger.info(f"Agent response: {len(agent_message)} chars, tools_used={tools_used}")

        # Calculate processing time (ensure it's at least 1ms to satisfy DB constraint)
        processing_time = max(1, int((datetime.utcnow() - start_time).total_seconds() * 1000))

        # Record request in database
        ai_request = AIRequest(
            id=request_id,
            user_id=user_id,
            conversation_id=request.conversation_id,
            feature_type=FeatureType.CONVERSATION.value,  # Generic agent conversation
            request_data=json.dumps(request.model_dump()),
            processing_time_ms=processing_time,
            result_status=ResultStatus.SUCCESS.value,
            created_at=datetime.utcnow(),
        )
        session.add(ai_request)
        await session.commit()

        return AgentResponse(
            request_id=request_id,
            agent_message=agent_message,
            tools_used=tools_used,
            processing_time_ms=processing_time,
            created_at=datetime.utcnow().isoformat(),
        )

    except Exception as e:
        logger.error(f"Agent chat failed: {e}", exc_info=True)

        # Record failed request (ensure processing time is at least 1ms)
        processing_time = max(1, int((datetime.utcnow() - start_time).total_seconds() * 1000))
        ai_request = AIRequest(
            id=request_id,
            user_id=user_id,
            conversation_id=request.conversation_id,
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
                "error": "AGENT_CHAT_FAILED",
                "message": "Failed to get agent response",
            },
        )
