"""Performance monitoring and logging service for D-AI-TE."""

import logging
import time
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """
    Service for monitoring and logging performance metrics.

    Tracks:
    - API endpoint latencies
    - Database query times
    - External API call times
    - Rate limiter performance
    """

    # Performance thresholds
    SLOW_QUERY_MS = 100  # Log queries slower than 100ms
    SLOW_API_MS = 1000  # Log API calls slower than 1s
    SLOW_EXTERNAL_API_MS = 2000  # Log external API calls slower than 2s

    # P95 tracking (simplified in-memory for demo)
    # In production, use proper metrics collection (Prometheus, DataDog, etc.)
    _latency_samples: dict[str, list[float]] = {}
    _max_samples = 1000  # Keep last 1000 samples per endpoint

    @classmethod
    def track_latency(cls, endpoint: str, latency_ms: float) -> None:
        """
        Track latency sample for p95 calculation.

        Args:
            endpoint: Endpoint identifier
            latency_ms: Latency in milliseconds
        """
        if endpoint not in cls._latency_samples:
            cls._latency_samples[endpoint] = []

        samples = cls._latency_samples[endpoint]
        samples.append(latency_ms)

        # Keep only last N samples
        if len(samples) > cls._max_samples:
            samples.pop(0)

    @classmethod
    def get_p95_latency(cls, endpoint: str) -> float | None:
        """
        Calculate p95 latency for an endpoint.

        Args:
            endpoint: Endpoint identifier

        Returns:
            P95 latency in milliseconds, or None if insufficient data
        """
        if endpoint not in cls._latency_samples:
            return None

        samples = cls._latency_samples[endpoint]
        if len(samples) < 10:  # Need at least 10 samples
            return None

        sorted_samples = sorted(samples)
        p95_index = int(len(sorted_samples) * 0.95)
        return sorted_samples[p95_index]

    @classmethod
    def log_api_performance(
        cls,
        endpoint: str,
        method: str,
        latency_ms: int,
        status_code: int,
        user_id: str | None = None,
    ) -> None:
        """
        Log API endpoint performance.

        Args:
            endpoint: API endpoint path
            method: HTTP method
            latency_ms: Request latency in milliseconds
            status_code: HTTP status code
            user_id: Optional user ID
        """
        # Track latency for p95 calculation
        cls.track_latency(endpoint, latency_ms)

        # Calculate p95
        p95 = cls.get_p95_latency(endpoint)
        p95_str = f"{p95:.1f}ms" if p95 is not None else "N/A"

        # Log slow requests
        if latency_ms > cls.SLOW_API_MS:
            logger.warning(
                f"Slow API request: {method} {endpoint} - {latency_ms}ms (p95: {p95_str}) - "
                f"status={status_code} user_id={user_id or 'N/A'}"
            )
        else:
            logger.info(
                f"API request: {method} {endpoint} - {latency_ms}ms (p95: {p95_str}) - "
                f"status={status_code}"
            )

    @classmethod
    def log_database_query(
        cls, query_name: str, latency_ms: float, rows_affected: int = 0
    ) -> None:
        """
        Log database query performance.

        Args:
            query_name: Descriptive name for the query
            latency_ms: Query execution time in milliseconds
            rows_affected: Number of rows returned/affected
        """
        if latency_ms > cls.SLOW_QUERY_MS:
            logger.warning(
                f"Slow database query: {query_name} - {latency_ms:.2f}ms - rows={rows_affected}"
            )
        else:
            logger.debug(
                f"Database query: {query_name} - {latency_ms:.2f}ms - rows={rows_affected}"
            )

    @classmethod
    def log_external_api_call(
        cls, service: str, operation: str, latency_ms: float, success: bool
    ) -> None:
        """
        Log external API call performance.

        Args:
            service: External service name (Claude, Google Places, PimEyes)
            operation: Operation performed
            latency_ms: API call latency in milliseconds
            success: Whether the call succeeded
        """
        status = "success" if success else "failed"

        if latency_ms > cls.SLOW_EXTERNAL_API_MS:
            logger.warning(
                f"Slow external API call: {service}.{operation} - {latency_ms:.2f}ms - {status}"
            )
        else:
            logger.info(
                f"External API call: {service}.{operation} - {latency_ms:.2f}ms - {status}"
            )

    @classmethod
    def log_rate_limiter_check(
        cls, user_id: str, feature_type: str, is_allowed: bool, check_time_ms: float
    ) -> None:
        """
        Log rate limiter performance.

        Args:
            user_id: User being checked
            feature_type: Feature type being rate limited
            is_allowed: Whether request was allowed
            check_time_ms: Time taken for rate limit check
        """
        status = "allowed" if is_allowed else "blocked"

        if check_time_ms > 10:  # Rate limiter should be very fast
            logger.warning(
                f"Slow rate limiter check: user={user_id} feature={feature_type} - "
                f"{check_time_ms:.2f}ms - {status}"
            )
        else:
            logger.debug(
                f"Rate limiter: user={user_id} feature={feature_type} - "
                f"{check_time_ms:.2f}ms - {status}"
            )


def track_performance(
    operation_name: str, operation_type: str = "function"
) -> Callable:
    """
    Decorator to track performance of functions.

    Args:
        operation_name: Name of the operation being tracked
        operation_type: Type (function, query, api_call)

    Returns:
        Decorated function with performance tracking
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.perf_counter()

            try:
                result = await func(*args, **kwargs)
                success = True
                return result
            except Exception as e:
                success = False
                raise
            finally:
                end_time = time.perf_counter()
                latency_ms = (end_time - start_time) * 1000

                # Log based on operation type
                if operation_type == "query":
                    PerformanceMonitor.log_database_query(operation_name, latency_ms)
                elif operation_type == "api_call":
                    service, _, operation = operation_name.partition(".")
                    PerformanceMonitor.log_external_api_call(
                        service, operation or "unknown", latency_ms, success
                    )
                else:
                    logger.debug(f"{operation_name} completed in {latency_ms:.2f}ms")

        @wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.perf_counter()

            try:
                result = func(*args, **kwargs)
                success = True
                return result
            except Exception as e:
                success = False
                raise
            finally:
                end_time = time.perf_counter()
                latency_ms = (end_time - start_time) * 1000

                # Log based on operation type
                if operation_type == "query":
                    PerformanceMonitor.log_database_query(operation_name, latency_ms)
                elif operation_type == "api_call":
                    service, _, operation = operation_name.partition(".")
                    PerformanceMonitor.log_external_api_call(
                        service, operation or "unknown", latency_ms, success
                    )
                else:
                    logger.debug(f"{operation_name} completed in {latency_ms:.2f}ms")

        # Return appropriate wrapper based on whether function is async
        import asyncio

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


# Singleton instance
_performance_monitor: PerformanceMonitor | None = None


def get_performance_monitor() -> PerformanceMonitor:
    """Get singleton PerformanceMonitor instance."""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor()
    return _performance_monitor
