"""Main FastAPI application and Claude Agent SDK server for D-AI-TE."""

import logging
import os
from contextlib import asynccontextmanager

from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file
# Look for .env in parent directory (project root)
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

from claude_agent_sdk import create_sdk_mcp_server
from fastapi import FastAPI

from src.db import close_database, engine, init_database
from src.db.migrations import run_migrations
from src.middleware import configure_cors, error_handling_middleware
from src.middleware.performance import PerformanceLoggingMiddleware
from src.middleware.security import SecurityHeadersMiddleware
from src.tools import check_authenticity_tool, suggest_locations_tool
from src.tools.conversation import suggest_conversation_tool

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for FastAPI application.

    Handles startup and shutdown events.
    """
    # Startup
    logger.info("Starting D-AI-TE Agent...")

    # Initialize database
    await init_database()
    logger.info("✓ Database initialized")

    # Run migrations
    await run_migrations(engine)
    logger.info("✓ Migrations applied")

    yield

    # Shutdown
    logger.info("Shutting down D-AI-TE Agent...")

    await close_database()
    logger.info("✓ Database connections closed")


# Create FastAPI application
app = FastAPI(
    title="D-AI-TE Agent API",
    description="AI-powered dating app extension with authenticity verification, location suggestions, and conversation guidance",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
configure_cors(app)

# Add security headers middleware
app.add_middleware(SecurityHeadersMiddleware)

# Add performance logging middleware
app.add_middleware(PerformanceLoggingMiddleware)

# Add error handling middleware
app.middleware("http")(error_handling_middleware)


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "1.0.0"}


# Include API routers
from src.api.agent import router as agent_router
from src.api.authenticity import router as authenticity_router
from src.api.conversation import router as conversation_router
from src.api.conversations import router as conversations_router
from src.api.location import router as location_router
from src.api.messages import router as messages_router

app.include_router(agent_router)
app.include_router(authenticity_router)
app.include_router(conversation_router)
app.include_router(location_router)
app.include_router(conversations_router)
app.include_router(messages_router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "D-AI-TE Agent API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "agent_chat": "/api/v1/agent/chat",
            "conversations": "/api/v1/conversations",
            "messages": "/api/v1/messages",
        },
        "sdk": {
            "mcp_server": "available",
            "tools": ["check_authenticity", "suggest_locations", "suggest_conversation"],
        },
    }


# =============================================================================
# Claude Agent SDK MCP Server
# =============================================================================

# Create MCP server with all available tools
mcp_server = create_sdk_mcp_server(
    tools=[check_authenticity_tool, suggest_locations_tool, suggest_conversation_tool],
    name="daite-agent",
)

logger.info("✓ Claude Agent SDK MCP server initialized with tools: check_authenticity, suggest_locations, suggest_conversation")


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("AGENT_HOST", "0.0.0.0")
    port = int(os.getenv("AGENT_PORT", "8000"))

    uvicorn.run(
        "src.agent:app",
        host=host,
        port=port,
        reload=os.getenv("DEBUG", "false").lower() == "true",
    )
