"""Authenticity verification API endpoint.

Lightweight wrapper that delegates to the check_authenticity MCP tool.
"""

import json
import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from src.tools.authenticity import check_authenticity_tool

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/tools/authenticity", tags=["Authenticity Tool"])


# Request/Response Models
class AuthenticityCheckRequest(BaseModel):
    """Request model for authenticity verification."""

    profile_id: str = Field(..., description="ID of profile to verify")
    conversation_id: str = Field(..., description="ID of conversation for pattern analysis")
    requested_by_user_id: str | None = Field(None, description="ID of requesting user")


class ConversationPatterns(BaseModel):
    """Conversation pattern analysis results."""

    automated_responses_detected: bool
    message_count: int
    flags: list[str]


class ProfileConsistency(BaseModel):
    """Profile consistency check results."""

    consistency_score: float
    inconsistencies_found: list[str]


class RedFlag(BaseModel):
    """Individual red flag detected."""

    type: str
    severity: str
    evidence: str


class AuthenticityAssessment(BaseModel):
    """Detailed authenticity assessment."""

    confidence_score: float
    tier_classification: str
    conversation_patterns: ConversationPatterns
    profile_consistency: ProfileConsistency
    red_flags: list[RedFlag]
    explanation: str
    recommendation: str
    evidence_summary: str


class AuthenticityCheckResponse(BaseModel):
    """Response model for authenticity verification."""

    request_id: str
    confidence_score: float
    tier_classification: str
    assessment: AuthenticityAssessment
    processing_time_ms: int
    created_at: str


@router.post("/check", response_model=AuthenticityCheckResponse)
async def check_authenticity(
    request: AuthenticityCheckRequest,
) -> AuthenticityCheckResponse:
    """
    Verify profile authenticity by delegating to MCP tool.

    This is a lightweight wrapper around the check_authenticity MCP tool.

    The tool performs:
    - Photo verification using PimEyes reverse image search
    - Conversation pattern analysis for scam detection
    - Profile consistency checks

    Returns three-tier assessment:
    - insufficient_data: < 70% confidence (not enough data)
    - some_concerns: 70-85% confidence (minor red flags)
    - high_confidence_concerns: > 85% confidence (serious red flags)
    """
    try:
        # Call the MCP tool's handler
        # The @tool decorator creates an SdkMcpTool with a handler attribute
        tool_result = await check_authenticity_tool.handler(request.model_dump())

        # Check for errors in metadata
        metadata = tool_result.get("metadata", {})
        if "error" in metadata:
            error_code = metadata.get("error", "AUTHENTICITY_CHECK_FAILED")

            # Handle rate limit errors specially
            if error_code == "RATE_LIMIT_EXCEEDED":
                rate_limit_info = metadata.get("rate_limit", {})
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "error": error_code,
                        "message": "Rate limit exceeded for authenticity checks",
                        "rate_limit": rate_limit_info,
                    },
                )

            # Handle NOT_FOUND errors with 404
            if error_code in ("PROFILE_NOT_FOUND", "CONVERSATION_NOT_FOUND"):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={
                        "error": error_code,
                        "message": metadata.get("message", "Resource not found"),
                    },
                )

            # Handle other errors as internal server errors
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "error": error_code,
                    "message": metadata.get("message", "Authenticity check failed"),
                },
            )

        # Extract response from metadata (authenticity tool puts full data in metadata)
        if metadata:
            assessment_data = metadata.get("assessment", {})

            # Convert to response model
            assessment = AuthenticityAssessment(
                confidence_score=assessment_data.get("confidence_score", 0.0),
                tier_classification=assessment_data.get("tier_classification", "insufficient_data"),
                conversation_patterns=ConversationPatterns(
                    automated_responses_detected=assessment_data.get("conversation_patterns", {}).get(
                        "automated_responses_detected", False
                    ),
                    message_count=assessment_data.get("conversation_patterns", {}).get("message_count", 0),
                    flags=assessment_data.get("conversation_patterns", {}).get("flags", []),
                ),
                profile_consistency=ProfileConsistency(
                    consistency_score=assessment_data.get("profile_consistency", {}).get(
                        "consistency_score", 0.0
                    ),
                    inconsistencies_found=assessment_data.get("profile_consistency", {}).get(
                        "inconsistencies_found", []
                    ),
                ),
                red_flags=[
                    RedFlag(
                        type=flag.get("type", "unknown"),
                        severity=flag.get("severity", "low"),
                        evidence=flag.get("evidence", "No details"),
                    )
                    for flag in assessment_data.get("red_flags", [])
                ],
                explanation=assessment_data.get("explanation", "Assessment complete"),
                recommendation=assessment_data.get("recommendation", "Review profile carefully"),
                evidence_summary=assessment_data.get("evidence_summary", ""),
            )

            return AuthenticityCheckResponse(
                request_id=metadata.get("request_id", "unknown"),
                confidence_score=metadata.get("confidence_score", 0.0),
                tier_classification=metadata.get("tier_classification", "insufficient_data"),
                assessment=assessment,
                processing_time_ms=metadata.get("processing_time_ms", 0),
                created_at=metadata.get("created_at", ""),
            )

        # If no metadata, return error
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
        logger.error(f"Authenticity check wrapper failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "AUTHENTICITY_CHECK_FAILED",
                "message": str(e),
            },
        )
