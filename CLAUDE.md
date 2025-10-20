# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

D-AI-TE is an AI-powered dating app extension with three main features:
- **Authenticity Verification (Tick)**: Profile/photo verification using Claude and PimEyes
- **Location Suggestions**: Context-aware venue recommendations using Google Places API
- **Conversation Guidance**: AI-powered conversation prompts

**Architecture**: React/TypeScript frontend (Vite) → FastAPI backend (Claude Agent SDK) → SQLite database → External APIs

## Quick Start Commands

### Backend (daite-agent/)

```bash
# Setup and dependencies (uses uv - 10-100x faster than pip)
make setup              # Install all dependencies with uv
make run               # Run dev server with hot-reload (localhost:8000)

# Testing
make test              # Run all tests with coverage
make test-unit         # Run unit tests only
make test-integration  # Run integration tests only
make test-watch        # Run tests in watch mode
make coverage          # Generate HTML coverage report

# Code quality
make lint              # Run ruff + mypy
make lint-fix          # Run linters and auto-fix issues
make format            # Format code with ruff
make format-check      # Check formatting without modifying
make type-check        # Run mypy type checking

# Dependency management
make lock              # Update uv.lock file
make sync              # Sync environment with uv.lock
make upgrade           # Upgrade all dependencies
make upgrade-pkg PKG=  # Upgrade specific package

# Database
make db-migrate        # Run database migrations (Alembic)
make db-reset          # Reset database

# Docker
make docker-up         # Start all services with Docker Compose
make docker-up-d       # Start services in background
make docker-logs       # View agent logs
make docker-shell      # Open shell in agent container
```

### Frontend (frontend/)

```bash
npm run dev            # Dev server (localhost:42069)
npm run build          # TypeScript compile + Vite build
npm run lint           # ESLint
npm run format         # Prettier
npm run test           # Vitest unit tests
npm run test:e2e       # Playwright E2E tests
npm run type-check     # TypeScript type checking
```

### Full Stack

```bash
# From project root
docker-compose up --build  # Start all services (agent:8000, frontend:42069)
docker-compose down        # Stop all services
```

## Architecture & Code Organization

### Backend Structure (daite-agent/src/)

```
agent.py               # FastAPI app, MCP server, lifespan management
api/                   # API endpoints (FastAPI routers)
  ├── authenticity.py  # POST /api/v1/tools/authenticity/check
  ├── location.py      # POST /api/v1/tools/location/suggest
  ├── conversation.py  # POST /api/v1/tools/conversation/suggest
  └── messages.py      # GET /api/v1/conversations/{id}/messages
models/                # SQLAlchemy models (match database/schema.sql)
services/              # Business logic layer (separated from API)
  ├── authenticity.py  # Photo verification, pattern analysis
  ├── location.py      # Google Places integration, relevance scoring
  └── conversation.py  # Claude conversation analysis, prompt generation
tools/                 # Claude Agent SDK tool definitions
  ├── authenticity.py  # check_authenticity_tool
  ├── location.py      # suggest_locations_tool
  └── conversation.py  # suggest_conversation_tool
db/                    # Database layer (async SQLAlchemy + aiosqlite)
  ├── __init__.py      # init_database(), close_database()
  └── migrations.py    # Schema migrations runner
middleware/            # CORS, security headers, error handling, performance logging
validators.py          # Input validation (Pydantic)
```

**Key patterns:**
- **Claude Agent SDK MCP Server**: All three tools registered in `agent.py:127-130`
- **API → Service → DB**: API routes call service layer, which handles business logic and DB operations
- **Async throughout**: Uses `aiosqlite`, all DB operations are async
- **Rate limiting**: 10 requests/hour per feature (enforced in services)
- **Data retention**: 30-day rolling window, soft deletes in `ai_requests`
- **Dependencies**: Managed via `pyproject.toml` and `uv.lock` (not requirements.txt)

### Frontend Structure (frontend/src/)

```
components/            # React components
  ├── AuthenticityCheck.tsx
  ├── LocationSuggestions.tsx
  ├── ConversationPrompts.tsx
  └── ChatInterface.tsx
hooks/                 # Custom React hooks
  └── useAgentAPI.ts   # API client hook
services/              # API client layer
  └── agentClient.ts   # Fetch wrapper for backend API
types/                 # TypeScript type definitions
  └── agent.ts         # Request/response types matching backend
App.tsx                # Main app component with routing
```

### Database (database/)

- **SQLite** with async support (aiosqlite)
- **Schema**: `schema.sql` defines 8 tables (users, profiles, conversations, messages, ai_requests, authenticity_assessments, activity_suggestions, conversation_prompts)
- **Migrations**: Managed by `db/migrations.py`, auto-run on startup
- **Location**: `./database/daite.db` (Docker: `/app/database/daite.db`)

### Project Automation (.specify/)

The project includes automation scripts for feature development:

```
.specify/scripts/bash/
├── create-new-feature.sh    # Create new feature from specification
├── check-prerequisites.sh   # Verify environment prerequisites
├── setup-plan.sh           # Generate implementation plan
└── update-agent-context.sh # Update agent context
```

These scripts streamline the feature development workflow and ensure consistency across the project.

## Testing Strategy

### Backend Tests (daite-agent/tests/)

```
unit/          # Unit tests for services, models, validators
integration/   # Integration tests for API endpoints
contract/      # Contract tests for Claude Agent SDK tools
```

Run specific test types: `make test-unit`, `make test-integration`, `uv run pytest -m contract`

### Frontend Tests (frontend/tests/)

```
unit/          # Vitest component tests
e2e/           # Playwright end-to-end tests
```

Run E2E tests: `npm run test:e2e` (requires services running)

## Environment Configuration

Copy `.env.example` to `.env` and configure:

**Required API Keys:**
- `ANTHROPIC_API_KEY`: Claude API for conversation analysis
- `PIMEYES_API_KEY`: Photo verification API
- `GOOGLE_PLACES_API_KEY`: Location suggestions

**Configuration:**
- `DATABASE_PATH`: SQLite database location (default: `./database/daite.db`)
- `RATE_LIMIT_PER_HOUR`: Per-feature rate limit (default: 10)
- `DATA_RETENTION_DAYS`: Data retention window (default: 30)
- `VITE_AGENT_API_URL`: Frontend → Backend URL (default: `http://localhost:8000/api/v1`)

## Development Workflow

### Working on Backend Features

1. **Add/modify models**: Update `src/models/` to match `database/schema.sql`
2. **Update database schema**: Modify `database/schema.sql`, then update `db/migrations.py`
3. **Implement service logic**: Add/modify in `src/services/`
4. **Add API endpoints**: Create/update routers in `src/api/`
5. **Add tests**: Write unit tests in `tests/unit/`, integration tests in `tests/integration/`
6. **Run tests**: `make test` (or `make test-unit` for faster iteration)
7. **Check types and formatting**: `make lint && make format`

### Working on Frontend Features

1. **Add types**: Define in `src/types/agent.ts` to match backend schemas
2. **Update API client**: Modify `src/services/agentClient.ts`
3. **Create components**: Add to `src/components/`
4. **Add tests**: Unit tests in `tests/unit/`, E2E tests in `tests/e2e/`
5. **Run tests**: `npm run test` for unit, `npm run test:e2e` for E2E
6. **Type check**: `npm run type-check`

### Running Full Stack Locally

**Option 1: Docker (recommended for quick start)**
```bash
docker-compose up --build
# Agent: http://localhost:8000
# Frontend: http://localhost:42069
```

**Option 2: Local development (recommended for active development)**
```bash
# Terminal 1: Backend
cd daite-agent
make run

# Terminal 2: Frontend
cd frontend
npm run dev
```

## Important Implementation Details

### Claude Agent SDK Integration

The backend implements a **Claude Agent SDK MCP (Model Context Protocol) server** with three tools:
- `check_authenticity_tool`: Analyzes profile authenticity
- `suggest_locations_tool`: Generates context-aware venue suggestions
- `suggest_conversation_tool`: Creates conversation prompts

MCP server initialization: `src/agent.py:127-130`

### Rate Limiting

Enforced at the service layer (not middleware). Each service checks `ai_requests` table for requests in the past hour by user_id + feature_type. Returns `429 Too Many Requests` if limit exceeded.

### Data Privacy (GDPR Compliance)

- **Data minimization**: Only store necessary data for features
- **Soft deletes**: `ai_requests.deleted_at` for retention policy
- **Retention enforcement**: Background job should clean up data older than `DATA_RETENTION_DAYS`
- **No PII logging**: Middleware strips sensitive data from logs

### Testing with Fish Shell

User is running **fish shell**. When suggesting shell commands, use fish syntax if applicable. However, Makefiles and package.json scripts work identically across shells.

### TypeScript & Bun

The project uses standard npm/TypeScript tooling (not Bun) for the frontend. Do not suggest Bun commands unless explicitly requested.

## Common Tasks

### Add a new API endpoint

1. Define Pydantic request/response models in the relevant `src/api/` router file
2. Add route handler function using FastAPI decorators
3. Call corresponding service layer function
4. Add integration test in `tests/integration/`
5. Update API documentation in relevant spec files

### Add a new database table

1. Add table definition to `database/schema.sql`
2. Create SQLAlchemy model in `src/models/`
3. Update `src/db/migrations.py` to include the new table
4. Add indexes for common queries
5. Test migration by deleting `daite.db` and restarting

### Debug API issues

- Check logs: `make docker-logs` (Docker) or console output (local)
- Verify environment variables in `.env`
- Test endpoints: `curl http://localhost:8000/health`
- Check database state: `sqlite3 database/daite.db "SELECT * FROM ai_requests LIMIT 10;"`
- Run with DEBUG=true for verbose logging

### Run a single test file

```bash
# Backend
cd daite-agent
uv run pytest tests/unit/test_authenticity_service.py -v

# Frontend
cd frontend
npm test -- src/components/AuthenticityCheck.test.tsx
```

## Documentation References

- **Quickstart**: `specs/001-daite-ai-extension/quickstart.md`
- **Implementation Plan**: `specs/001-daite-ai-extension/plan.md`
- **Data Model**: `specs/001-daite-ai-extension/data-model.md`
- **Tasks Breakdown**: `specs/001-daite-ai-extension/tasks.md`
- **Manual Testing Guide**: `docs/MANUAL_TESTING_GUIDE.md`

## Package Management

**Backend uses `uv`** (not pip or poetry):
- Add dependency: `make add PKG=package-name`
- Add dev dependency: `make add-dev PKG=package-name`
- Lock dependencies: `make lock`
- Upgrade dependencies: `make upgrade`

**Frontend uses npm** (standard React/Vite tooling).
- We use bun and bunx when we want to work with ts and tsx