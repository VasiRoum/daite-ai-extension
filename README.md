# D-AI-TE - AI-Powered Dating Assistant

**D-AI-TE** is an intelligent AI extension that integrates directly into dating app chat environments, providing three real-time support tools: **Authenticity Verification (Tick)**, **Local Activity Suggestions (Location)**, and **Conversation Guidance (Chat)**.

## Project Status

✅ **Phase 1: Setup** - COMPLETE (9/9 tasks)
✅ **Phase 2: Foundational** - COMPLETE (21/21 tasks)
  - ✅ Claude Agent SDK integration complete
✅ **Phase 3: User Story 1 (Authenticity)** - COMPLETE (18/18 tasks)
  - ✅ Implementation complete (T035-T048)
  - ✅ Tests complete (T031-T034): Contract, Integration, Unit, E2E
  - ✅ Services running: Agent on :8000, Frontend on :42069
  - ✅ Database initialized with schema and migrations
  - ✅ Claude Agent SDK MCP server with check_authenticity tool
✅ **Phase 4: User Story 2 (Location)** - COMPLETE (20/20 tasks)
  - ✅ Implementation complete (T053-T068)
  - ✅ Tests complete (T049-T052): Contract, Integration, Unit
  - ✅ Google Places API integration with PlacesAsyncClient
  - ✅ Interest extraction and relevance scoring
  - ✅ Location permission handling with just-in-time prompts
✅ **Phase 5: User Story 3 (Conversation)** - COMPLETE (19/19 tasks)
  - ✅ Implementation complete (T073-T087)
  - ✅ Tests complete (T069-T072): Contract, Integration, Unit
  - ✅ Claude API integration for prompt generation
  - ✅ Conversation stage detection (initial/mid/stalled/transition)
  - ✅ Harmful content detection and safety handling
🔄 **Phase 6: Polish** - IN PROGRESS (7/16 tasks)
  - ✅ Performance monitoring, accessibility, security headers, input validation, database indexes, code cleanup, README update
  - ⏳ Documentation (API docs, architecture diagrams, user guide), GDPR endpoints, additional unit tests pending

## Quick Start

### Prerequisites
- **Docker Desktop** 4.20+
- **Git** 2.30+
- **uv** (fast Python package manager) - Install: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **API Keys**:
  - Anthropic Claude API key
  - PimEyes API key
  - Google Places API key

### Docker Setup (Recommended for Quick Start)

```bash
# 1. Clone repository
git clone <repo-url>
cd SPEC_DAITE

# 2. Copy environment template
cp .env.example .env

# 3. Edit .env and add your API keys
nano .env

# 4. Start services with Docker Compose
docker-compose up --build

# 5. Open browser to http://localhost:42069
```

The agent backend runs on `:8000`, frontend on `:42069`, and SQLite database is auto-initialized.

### Local Development with uv (Recommended for Development)

**Why uv?** 10-100x faster than pip, built-in virtual environment management, deterministic installs.

```bash
# 1. Navigate to backend
cd daite-agent

# 2. Install dependencies (creates .venv automatically)
make setup
# OR: uv sync --all-extras

# 3. Copy and configure environment
cp .env.example .env
nano .env  # Add your API keys

# 4. Run development server with hot-reload
make run
# OR: uv run uvicorn src.agent:app --reload --host 0.0.0.0 --port 8000

# 5. Run tests
make test
# OR: uv run pytest

# 6. Format and lint code
make format
make lint
```

**Available Make commands:**
```bash
make help          # Show all available commands
make setup         # Install all dependencies
make run           # Run dev server with hot-reload
make test          # Run tests with coverage
make lint          # Run linters (ruff + mypy)
make format        # Format code with ruff
make docker-up     # Start with Docker Compose
```

## Architecture

```
Frontend (Vite + React + TypeScript)
         ↓ REST API
Backend (FastAPI + Claude Agent SDK)
         ↓
SQLite Database
         ↓
External APIs (PimEyes, Google Places)
```

## Features

### ✅ Fully Implemented
- **Authenticity Verification (Tick)**: Photo verification with PimEyes API, conversation pattern analysis, profile consistency checks, three-tier confidence scoring
- **Location Suggestions**: Context-aware venue recommendations using Google Places API, interest extraction from conversations, relevance scoring, location permission handling
- **Conversation Guidance**: AI-powered conversation prompts using Claude API, conversation stage detection, harmful content filtering, personalization hints
- **Rate Limiting**: 10 requests per feature per hour with graceful error handling
- **Data Retention**: 30-day rolling window with automated cleanup
- **GDPR Compliance**: Privacy-preserving logging, data minimization, soft deletes
- **Performance Monitoring**: P95 latency tracking for 5s/10s/3s targets
- **Security**: CSP headers, input validation (SQL injection/XSS prevention), CORS middleware
- **Accessibility**: WCAG 2.1 Level AA compliance with ARIA labels and keyboard navigation

### 🔄 In Progress
- Comprehensive API documentation
- GDPR data export and deletion endpoints
- Additional unit tests for models and frontend components
- Connection pooling optimization

### ⏳ Planned
- End-to-end quickstart validation
- Architecture diagrams and user guide with screenshots

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, Claude Agent SDK (MCP server), SQLAlchemy, aiosqlite, **uv** (package manager)
- **Frontend**: TypeScript 5.3+, React 18, Vite 5, Custom hooks (useAgentTool, useRateLimit, useFocusTrap)
- **Database**: SQLite with async support (aiosqlite), 8 tables with indexes
- **Testing**: pytest (contract/integration/unit), Vitest, Playwright (E2E)
- **Tooling**: uv (10-100x faster than pip), ruff (linting/formatting), mypy (type checking)
- **External APIs**:
  - Anthropic Claude API (conversation analysis and prompt generation)
  - PimEyes API (photo verification and reverse image search)
  - Google Places API (venue recommendations and location data)

## Project Structure

```
SPEC_DAITE/
├── daite-agent/          # Python backend
│   ├── src/
│   │   ├── agent.py      # FastAPI app
│   │   ├── api/          # API endpoints
│   │   ├── models/       # SQLAlchemy models
│   │   ├── services/     # Business logic
│   │   ├── middleware/   # CORS, error handling
│   │   └── db/           # Database layer
│   └── tests/
├── frontend/             # React frontend
│   ├── src/
│   │   ├── components/   # UI components
│   │   ├── hooks/        # Custom hooks
│   │   ├── services/     # API clients
│   │   └── types/        # TypeScript types
│   └── tests/
├── database/
│   ├── schema.sql        # Database schema
│   └── seed_data.sql     # Demo data
├── specs/                # Feature specifications
└── docs/                 # Documentation

```

## Development

### Running Backend Only
```bash
cd daite-agent
make setup          # Install dependencies with uv (creates .venv automatically)
make run            # Run dev server with hot-reload
# OR: uv run uvicorn src.agent:app --reload --host 0.0.0.0 --port 8000
```

### Running Frontend Only
```bash
cd frontend
npm install
npm run dev
```

### Running Tests
```bash
# Backend tests (with uv)
cd daite-agent
make test              # All tests with coverage
make test-unit         # Unit tests only
make test-integration  # Integration tests only

# Frontend tests
cd frontend
npm test               # Unit tests with Vitest
npm run test:e2e       # E2E tests with Playwright

# Docker-based testing
docker-compose run agent pytest
docker-compose run frontend npm test
```

## Documentation

- [Quickstart Guide](./specs/001-daite-ai-extension/quickstart.md)
- [Implementation Plan](./specs/001-daite-ai-extension/plan.md)
- [Data Model](./specs/001-daite-ai-extension/data-model.md)
- [API Contracts](./specs/001-daite-ai-extension/contracts/)
- [Tasks Breakdown](./specs/001-daite-ai-extension/tasks.md)

## License

MIT
