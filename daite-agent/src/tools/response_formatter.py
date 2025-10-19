"""Standardized response formatters for MCP tools (SDK-compliant).

This module provides consistent response formatting for all D-AI-TE MCP tools,
ensuring SDK compliance and predictable frontend parsing.

All formatters follow the Claude Agent SDK response conventions:
- Success responses: {"content": [...], "metadata": {...}}
- Error responses: {"content": [...], "isError": True, "metadata": {...}}
"""

import json
from datetime import datetime
from typing import Any


def format_success_response(
    text: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Format successful tool response.

    Args:
        text: Response text (plain text or JSON-serialized data)
        metadata: Optional metadata to include in response

    Returns:
        SDK-compliant success response dictionary

    Example:
        >>> format_success_response(
        ...     "Profile looks authentic",
        ...     {"confidence_score": 0.85}
        ... )
        {
            "content": [{"type": "text", "text": "Profile looks authentic"}],
            "metadata": {"confidence_score": 0.85}
        }
    """
    return {
        "content": [{"type": "text", "text": text}],
        "metadata": metadata or {},
    }


def format_error_response(
    error_code: str,
    message: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Format error tool response (SDK-compliant).

    Args:
        error_code: Machine-readable error code (e.g., "RATE_LIMIT_EXCEEDED")
        message: User-friendly error message
        metadata: Optional additional error context

    Returns:
        SDK-compliant error response dictionary with isError=True

    Example:
        >>> format_error_response(
        ...     "PROFILE_NOT_FOUND",
        ...     "The requested profile does not exist"
        ... )
        {
            "content": [{
                "type": "text",
                "text": '{"error": "PROFILE_NOT_FOUND", "message": "..."}'
            }],
            "isError": True,
            "metadata": {"error": "PROFILE_NOT_FOUND", "message": "..."}
        }
    """
    error_data = {
        "error": error_code,
        "message": message,
        **(metadata or {}),
    }
    return {
        "content": [{"type": "text", "text": json.dumps(error_data)}],
        "isError": True,
        "metadata": error_data,
    }


def format_rate_limit_error(
    remaining: int,
    reset_at: datetime | None,
) -> dict[str, Any]:
    """
    Format rate limit exceeded error response.

    Args:
        remaining: Number of requests remaining (should be 0)
        reset_at: When the rate limit resets (datetime)

    Returns:
        SDK-compliant rate limit error response

    Example:
        >>> format_rate_limit_error(0, datetime(2025, 10, 19, 14, 0, 0))
        {
            "content": [{
                "type": "text",
                "text": '{"error": "RATE_LIMIT_EXCEEDED", ...}'
            }],
            "isError": True,
            "metadata": {
                "error": "RATE_LIMIT_EXCEEDED",
                "message": "You have exceeded the rate limit...",
                "rate_limit": {"limit": 10, "remaining": 0, "reset_at": "..."}
            }
        }
    """
    return format_error_response(
        error_code="RATE_LIMIT_EXCEEDED",
        message="You have exceeded the rate limit. Please try again later.",
        metadata={
            "rate_limit": {
                "limit": 10,
                "remaining": remaining,
                "reset_at": reset_at.isoformat() if reset_at else None,
            }
        },
    )


def format_not_found_error(
    resource_type: str,
    resource_id: str,
) -> dict[str, Any]:
    """
    Format resource not found error response.

    Args:
        resource_type: Type of resource (e.g., "Profile", "Conversation")
        resource_id: ID of the missing resource

    Returns:
        SDK-compliant not found error response

    Example:
        >>> format_not_found_error("Profile", "profile-123")
        {
            "content": [{
                "type": "text",
                "text": '{"error": "PROFILE_NOT_FOUND", ...}'
            }],
            "isError": True,
            "metadata": {
                "error": "PROFILE_NOT_FOUND",
                "message": "Profile profile-123 not found",
                "resource_type": "Profile",
                "resource_id": "profile-123"
            }
        }
    """
    error_code = f"{resource_type.upper()}_NOT_FOUND"
    return format_error_response(
        error_code=error_code,
        message=f"{resource_type} {resource_id} not found",
        metadata={
            "resource_type": resource_type,
            "resource_id": resource_id,
        },
    )


def format_validation_error(
    field: str,
    message: str,
) -> dict[str, Any]:
    """
    Format input validation error response.

    Args:
        field: Name of the field that failed validation
        message: Validation error message

    Returns:
        SDK-compliant validation error response

    Example:
        >>> format_validation_error("profile_id", "Profile ID must not be empty")
        {
            "content": [{
                "type": "text",
                "text": '{"error": "VALIDATION_ERROR", ...}'
            }],
            "isError": True,
            "metadata": {
                "error": "VALIDATION_ERROR",
                "message": "Profile ID must not be empty",
                "field": "profile_id"
            }
        }
    """
    return format_error_response(
        error_code="VALIDATION_ERROR",
        message=message,
        metadata={"field": field},
    )


def format_internal_error(
    message: str = "An unexpected error occurred. Our team has been notified.",
) -> dict[str, Any]:
    """
    Format internal server error response.

    Args:
        message: User-friendly error message (default provided)

    Returns:
        SDK-compliant internal error response

    Example:
        >>> format_internal_error()
        {
            "content": [{
                "type": "text",
                "text": '{"error": "INTERNAL_ERROR", ...}'
            }],
            "isError": True,
            "metadata": {
                "error": "INTERNAL_ERROR",
                "message": "An unexpected error occurred..."
            }
        }
    """
    return format_error_response(
        error_code="INTERNAL_ERROR",
        message=message,
    )
