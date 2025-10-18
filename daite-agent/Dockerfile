# syntax=docker/dockerfile:1
FROM python:3.11-slim

# Install uv (Astral's fast Python package manager)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Set working directory
WORKDIR /app

# Configure uv to use system Python and install in project
ENV UV_SYSTEM_PYTHON=1 \
    UV_PROJECT_ENVIRONMENT=/app/.venv

# Copy dependency files first (for better layer caching)
COPY pyproject.toml uv.lock ./

# Install dependencies only (cached unless deps change)
# Use --frozen to ensure exact versions from lockfile
RUN uv sync --frozen --no-dev

# Copy application code
COPY . .

# Create database directory
RUN mkdir -p /database

# Expose port
EXPOSE 8000

# Run with uv (automatically uses virtual environment)
CMD ["uv", "run", "uvicorn", "src.agent:app", "--host", "0.0.0.0", "--port", "8000"]
