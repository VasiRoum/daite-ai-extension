# D-AI-TE - AI-Powered Dating Assistant

**D-AI-TE** is an intelligent AI extension that integrates directly into dating app chat environments, providing three real-time support tools: **Authenticity Verification (Tick)**, **Local Activity Suggestions (Location)**, and **Conversation Guidance (Chat)**.

## Project Status

✅ **Phase 1: Setup** - COMPLETE (9/9 tasks)
✅ **Phase 2: Foundational** - COMPLETE (21/21 tasks)
  - ✅ Claude Agent SDK integration complete
✅ **Phase 3: User Story 1 (Authenticity)** - COMPLETE (18/18 tasks)
  - ✅ Implementation complete (T035-T048)
  - ✅ Tests complete (T031-T034): Contract, Integration, Unit, E2E
  - ✅ Services running: Agent on :8000, Frontend on :5173
  - ✅ Database initialized with schema and migrations
  - ✅ Claude Agent SDK MCP server with check_authenticity tool
⏳ **Phase 4: User Story 2 (Location)** - NOT STARTED (0/20 tasks)
⏳ **Phase 5: User Story 3 (Conversation)** - NOT STARTED (0/19 tasks)
⏳ **Phase 6: Polish** - NOT STARTED (0/16 tasks)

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

# 5. Open browser to http://localhost:5173
```

The agent backend runs on `:8000`, frontend on `:5173`, and SQLite database is auto-initialized.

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

### ✅ Implemented (MVP)
- **Authenticity Verification (Tick)**: Photo verification, conversation pattern analysis, profile consistency checks
- **Rate Limiting**: 10 requests per feature per hour
- **Data Retention**: 30-day rolling window
- **GDPR Compliance**: Privacy-preserving logging, data minimization

### 🚧 In Progress
- Unit tests for authenticity verification
- E2E tests with Playwright

### ⏳ Planned
- **Location Suggestions**: Context-aware venue recommendations
- **Conversation Guidance**: AI-powered conversation prompts

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, Claude Agent SDK, SQLAlchemy, aiosqlite, **uv** (package manager)
- **Frontend**: TypeScript 5.3+, React 18, Vite 5
- **Database**: SQLite with async support
- **Testing**: pytest, Vitest, Playwright
- **Tooling**: uv (10-100x faster than pip), ruff (linting/formatting), mypy (type checking)
- **External APIs**: PimEyes (photo verification), Google Places (location data)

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
python -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
uvicorn src.agent:app --reload
```

### Running Frontend Only
```bash
cd frontend
npm install
npm run dev
```

### Running Tests
```bash
# Backend tests
docker-compose run agent pytest

# Frontend tests
docker-compose run frontend npm test

# E2E tests
docker-compose up -d
docker-compose run frontend npx playwright test
```

## Documentation

- [Quickstart Guide](./specs/001-daite-ai-extension/quickstart.md)
- [Implementation Plan](./specs/001-daite-ai-extension/plan.md)
- [Data Model](./specs/001-daite-ai-extension/data-model.md)
- [API Contracts](./specs/001-daite-ai-extension/contracts/)
- [Tasks Breakdown](./specs/001-daite-ai-extension/tasks.md)

## License

MIT
