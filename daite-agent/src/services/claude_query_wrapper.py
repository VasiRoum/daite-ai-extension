"""Wrapper for Claude Agent SDK query() with timeout and error handling."""

import asyncio
import logging
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, query
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)


class ClaudeAPIError(Exception):
    """Raised when Claude API call fails and user should retry."""

    def __init__(self, message: str, original_error: Exception | None = None):
        self.message = message
        self.original_error = original_error
        super().__init__(self.message)


async def query_claude_with_timeout(
    prompt: str,
    options: ClaudeAgentOptions,
    timeout_seconds: int = 60,
    operation_name: str = "Claude API call",
) -> str:
    """
    Query Claude with timeout and user-friendly error handling.

    Args:
        prompt: The prompt to send to Claude
        options: ClaudeAgentOptions configuration
        timeout_seconds: Timeout in seconds (default: 60s)
        operation_name: Description for logging (e.g., "conversation suggestions")

    Returns:
        Claude's response text

    Raises:
        ClaudeAPIError: When Claude API fails - instructs user to retry
    """
    try:
        # Wrap the query in a timeout
        response_text = await asyncio.wait_for(
            _execute_claude_query(prompt, options, operation_name),
            timeout=timeout_seconds,
        )

        if not response_text or not response_text.strip():
            logger.warning(f"{operation_name}: Claude returned empty response")
            raise ClaudeAPIError(
                "AI service returned no response. Please try again.",
            )

        return response_text

    except asyncio.TimeoutError:
        logger.error(
            f"{operation_name}: Timeout after {timeout_seconds}s",
            exc_info=True,
        )
        raise ClaudeAPIError(
            f"AI service took too long to respond (>{timeout_seconds}s). Please try again.",
        )

    except ClaudeAPIError:
        # Re-raise our custom errors
        raise

    except Exception as e:
        logger.error(
            f"{operation_name}: Unexpected error during Claude query: {e}",
            exc_info=True,
        )
        raise ClaudeAPIError(
            "AI service is temporarily unavailable. Please try again in a moment.",
            original_error=e,
        )


async def _execute_claude_query(
    prompt: str, options: ClaudeAgentOptions, operation_name: str
) -> str:
    """
    Execute the actual Claude query and aggregate response.

    Args:
        prompt: The prompt to send
        options: Claude options
        operation_name: Operation name for logging

    Returns:
        Aggregated response text
    """
    response_text = ""

    logger.info(f"{operation_name}: Querying Claude with extended thinking...")

    async for message in query(prompt=prompt, options=options):
        if hasattr(message, "content") and message.content:
            for block in message.content:
                if hasattr(block, "text"):
                    response_text += block.text

    return response_text


def convert_claude_error_to_http(error: ClaudeAPIError) -> HTTPException:
    """
    Convert ClaudeAPIError to FastAPI HTTPException.

    Args:
        error: The ClaudeAPIError to convert

    Returns:
        HTTPException with appropriate status code and user message
    """
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={
            "error": "AI_SERVICE_ERROR",
            "message": error.message,
            "retry": True,  # Signal to frontend that retry is recommended
        },
    )
