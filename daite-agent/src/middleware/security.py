"""Security middleware for adding security headers to responses."""

from datetime import datetime, timezone
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all responses.

    Implements best practices for web application security:
    - Content-Security-Policy (CSP)
    - HTTP Strict Transport Security (HSTS)
    - X-Frame-Options
    - X-Content-Type-Options
    - X-XSS-Protection
    - Referrer-Policy
    - Permissions-Policy
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add security headers to response."""
        response = await call_next(request)

        # Content Security Policy - Prevent XSS and data injection attacks
        # Allow content only from same origin, with exceptions for necessary external resources
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "  # Allow inline scripts for React
            "style-src 'self' 'unsafe-inline'; "  # Allow inline styles
            "img-src 'self' data: https:; "  # Allow images from self, data URIs, and HTTPS
            "font-src 'self'; "
            "connect-src 'self' https://api.anthropic.com https://maps.googleapis.com; "  # Allow API calls
            "frame-ancestors 'none'; "  # Prevent clickjacking
            "base-uri 'self'; "
            "form-action 'self'"
        )

        # HTTP Strict Transport Security - Force HTTPS
        # max-age=31536000 (1 year), includeSubDomains, preload
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )

        # X-Frame-Options - Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # X-Content-Type-Options - Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # X-XSS-Protection - Enable browser XSS protection
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Referrer-Policy - Control referrer information
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Permissions-Policy - Disable unnecessary browser features
        response.headers["Permissions-Policy"] = (
            "geolocation=(self), "  # Only allow geolocation from same origin
            "microphone=(), "  # Disable microphone
            "camera=(), "  # Disable camera
            "payment=(), "  # Disable payment API
            "usb=(), "  # Disable USB
            "magnetometer=(), "  # Disable magnetometer
            "gyroscope=(), "  # Disable gyroscope
            "accelerometer=()"  # Disable accelerometer
        )

        # Cache-Control - Prevent caching of sensitive data
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = (
                "no-store, no-cache, must-revalidate, private"
            )
            response.headers["Pragma"] = "no-cache"

        return response
