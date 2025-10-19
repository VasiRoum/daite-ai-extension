"""CORS middleware configuration for D-AI-TE."""

from fastapi.middleware.cors import CORSMiddleware


def configure_cors(app) -> None:
    """
    Configure CORS middleware for FastAPI application.

    Allows frontend (running on localhost:42069) to communicate with agent backend.

    Args:
        app: FastAPI application instance
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:42069",  # Vite dev server
            "http://127.0.0.1:42069",  # Alternative localhost
            "http://localhost:5174",  # Vite dev server (alternative port)
            "http://127.0.0.1:5174",  # Alternative localhost
            "http://localhost:3000",  # Alternative React dev port
        ],
        allow_credentials=True,
        allow_methods=["*"],  # Allow all HTTP methods
        allow_headers=["*"],  # Allow all headers
    )
