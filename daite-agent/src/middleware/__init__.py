"""Middleware module for D-AI-TE."""

from src.middleware.cors import configure_cors
from src.middleware.error_handler import error_handling_middleware

__all__ = [
    "error_handling_middleware",
    "configure_cors",
]
