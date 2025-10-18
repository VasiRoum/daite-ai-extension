"""Error handling middleware for D-AI-TE with GDPR-compliant logging."""

import logging
from typing import Callable

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


async def error_handling_middleware(request: Request, call_next: Callable) -> Response:
    """
    Global error handling middleware.

    Catches unhandled exceptions and returns standardized error responses.
    Implements GDPR-compliant logging (no sensitive user data in logs).

    Args:
        request: Incoming request
        call_next: Next middleware/handler in chain

    Returns:
        Response object
    """
    try:
        response = await call_next(request)
        return response
    except ValueError as e:
        # Validation errors (400 Bad Request)
        logger.warning(f"Validation error on {request.url.path}: {str(e)}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": "VALIDATION_ERROR",
                "message": str(e),
            },
        )
    except PermissionError as e:
        # Permission errors (403 Forbidden)
        logger.warning(f"Permission denied on {request.url.path}: {str(e)}")
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={
                "error": "PERMISSION_DENIED",
                "message": str(e),
            },
        )
    except FileNotFoundError as e:
        # Not found errors (404)
        logger.warning(f"Resource not found on {request.url.path}: {str(e)}")
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "error": "NOT_FOUND",
                "message": str(e),
            },
        )
    except TimeoutError as e:
        # Timeout errors (504 Gateway Timeout)
        logger.error(f"Timeout on {request.url.path}: {str(e)}")
        return JSONResponse(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            content={
                "error": "TIMEOUT",
                "message": "Request timed out. Please try again.",
            },
        )
    except Exception as e:
        # Unexpected errors (500 Internal Server Error)
        # GDPR-compliant: Log error type but not user data
        logger.error(
            f"Unhandled exception on {request.url.path}: {type(e).__name__}",
            exc_info=True,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred. Please try again later.",
            },
        )
