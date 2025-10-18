"""Performance logging middleware for API requests."""

import time
from datetime import datetime, timezone
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from src.services.performance import PerformanceMonitor


class PerformanceLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log performance metrics for all API requests.

    Tracks:
    - Request latency
    - P95 latency per endpoint
    - Slow requests (>1s)
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Log performance metrics for each request."""
        # Start timing
        start_time = time.perf_counter()

        # Get user_id from request if available (could be in headers, query params, etc.)
        user_id = request.headers.get("X-User-ID") or request.query_params.get(
            "user_id"
        )

        try:
            # Process request
            response = await call_next(request)

            # Calculate latency
            end_time = time.perf_counter()
            latency_ms = int((end_time - start_time) * 1000)

            # Log performance
            PerformanceMonitor.log_api_performance(
                endpoint=request.url.path,
                method=request.method,
                latency_ms=latency_ms,
                status_code=response.status_code,
                user_id=user_id,
            )

            # Add performance headers to response
            response.headers["X-Response-Time"] = f"{latency_ms}ms"

            # Calculate and add p95 if available
            p95 = PerformanceMonitor.get_p95_latency(request.url.path)
            if p95 is not None:
                response.headers["X-P95-Latency"] = f"{p95:.1f}ms"

            return response

        except Exception as e:
            # Log error with performance data
            end_time = time.perf_counter()
            latency_ms = int((end_time - start_time) * 1000)

            PerformanceMonitor.log_api_performance(
                endpoint=request.url.path,
                method=request.method,
                latency_ms=latency_ms,
                status_code=500,
                user_id=user_id,
            )

            # Re-raise exception
            raise
