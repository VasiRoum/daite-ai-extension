# Research: D-AI-TE AI Extension Technology Stack

**Created**: 2025-10-18
**Purpose**: Document technology decisions, best practices, and alternatives considered for D-AI-TE implementation

## Overview

This document captures research findings for implementing D-AI-TE using Claude Agent SDK with a Vite frontend and SQLite persistence. All decisions prioritize rapid prototyping for demo purposes while maintaining production-ready code quality.

---

## Decision 1: Claude Agent SDK for AI Implementation

**Decision**: Use Anthropic's Claude Agent SDK (Python) as the foundation for implementing the three AI tools

**Version Specifics**:
- **Package**: `claude-agent-sdk` (PyPI)
- **Version**: 0.1.1 (latest as of October 2025)
- **Python Requirement**: 3.10+ (updated from initial 3.11+ specification)
- **Installation**: `pip install claude-agent-sdk`

**Rationale**:
- **Structured Tool Calling**: SDK provides battle-tested framework for defining and orchestrating multiple agent tools (Tick, Location, Chat)
- **Conversation Management**: Built-in conversation state handling, message history, and context windowing eliminates custom implementation
- **Type Safety**: Pydantic-based tool schemas ensure type-safe inputs/outputs
- **Async Support**: Native async/await for handling concurrent requests and external API calls
- **Observability**: Built-in logging, tracing, and debugging capabilities

**Alternatives Considered**:
1. **Direct Claude API + Custom Orchestration**
   - Rejected: Would require building conversation management, tool routing, and state handling from scratch
   - Time estimate: 3-5 additional weeks of development

2. **LangChain Python**
   - Rejected: Heavier framework with more abstractions than needed for 3 focused tools
   - Concern: Additional dependency complexity without clear benefit over Agent SDK

3. **JavaScript Claude SDK**
   - Rejected: Less mature than Python SDK; would require running Node.js backend anyway
   - Python ecosystem has superior libraries for data analysis (pandas) and AI integrations

**Implementation Pattern** (SDK 0.1.1):
```python
from claude_agent_sdk import tool
from typing import Any

@tool("authenticity_check", "Verify profile authenticity", {"profile_id": str, "conversation_id": str})
async def check_authenticity(args: dict[str, Any]) -> dict[str, Any]:
    """Authenticity verification tool implementation."""
    profile_id = args["profile_id"]
    conversation_id = args["conversation_id"]

    # Tool implementation logic
    assessment = await perform_authenticity_check(profile_id, conversation_id)

    return {
        "content": [{
            "type": "text",
            "text": f"Assessment complete: {assessment.tier_classification}"
        }],
        "metadata": {
            "confidence_score": assessment.confidence_score,
            "processing_time_ms": assessment.processing_time_ms
        }
    }

# Combine multiple tools into agent server
from claude_agent_sdk import create_sdk_mcp_server

server = create_sdk_mcp_server(
    tools=[check_authenticity, suggest_locations, suggest_conversation],
    name="daite-agent"
)
```

**Best Practices**:
- Use `@tool` decorator for defining tools with clear name, description, and schema
- Define Pydantic models for tool input/output validation
- Implement tool-specific error handling and timeout logic
- Cache expensive operations (PimEyes lookups, Places API calls) with TTL
- Use `create_sdk_mcp_server` to combine multiple tools into single agent
- Leverage async streaming for real-time response updates

**References**:
- Claude Agent SDK Documentation: https://docs.anthropic.com/agent-sdk
- PyPI Package: https://pypi.org/project/claude-agent-sdk/
- Example multi-tool agent: https://github.com/anthropics/agent-sdk-examples/tree/main/multi-tool-demo

---

## Decision 2: Vite + React for Frontend

**Decision**: Use Vite 5.x with React 18.x for the dating chat interface demo

**Rationale**:
- **Lightning-Fast HMR**: Sub-100ms hot module replacement for rapid UI iteration
- **Modern Build Tooling**: Native ESM, optimized production builds, code splitting out of the box
- **TypeScript Native**: First-class TypeScript support without additional configuration
- **Minimal Config**: Zero-config setup for React + TypeScript projects
- **React Ecosystem**: Mature component libraries, hooks ecosystem, testing tools

**Alternatives Considered**:
1. **Next.js**
   - Rejected: SSR/SSG capabilities unnecessary for local demo; adds deployment complexity
   - Vite provides faster dev server for this use case

2. **Svelte + SvelteKit**
   - Rejected: Smaller ecosystem, team less familiar with Svelte patterns
   - React's larger talent pool and component library options preferred

3. **Vue 3 + Vite**
   - Rejected: React preferred for this project; Vue equally valid choice technically

**Best Practices**:
- Use React Router for potential multi-page navigation (chat view, profile view, settings)
- Implement custom hooks (useAgentTool, useRateLimit) for business logic reuse
- Use Zustand or Jotai for lightweight state management (avoid Redux overhead)
- Implement optimistic UI updates for AI tool calls with loading states
- Use React Query for agent API call caching and retry logic

**Component Architecture**:
```
<ChatInterface>           # Container component
  <ProfileCard />         # User profile display
  <MessageList />         # Conversation history
  <AIPromptButton />      # Trigger for AI tools
  <ToolResultsModal>      # Modal for displaying results
    <AuthenticityResults />
    <LocationSuggestions />
    <ConversationPrompts />
  </ToolResultsModal>
</ChatInterface>
```

**References**:
- Vite React TypeScript Template: https://vitejs.dev/guide/#scaffolding-your-first-vite-project
- React Best Practices 2024: https://react.dev/learn/thinking-in-react

---

## Decision 3: SQLite for Data Persistence

**Decision**: Use SQLite3 with async support via aiosqlite for demo environment

**Version Specifics**:
- **Package**: `aiosqlite` (PyPI) for async SQLite operations
- **SQLAlchemy**: Use `sqlite+aiosqlite:///` connection string
- **Connection String**: `sqlite+aiosqlite:///./database/daite.db`
- **Configuration**: Set `Session.expire_on_commit = False` for async sessions

**Rationale**:
- **Zero Configuration**: Single file database, no separate server process required
- **Sufficient Performance**: Handles 100+ concurrent reads/writes easily for demo scale
- **ACID Compliance**: Full transactional support for data integrity
- **Embedded**: Ships with Python standard library and Node.js via better-sqlite3
- **Easy Migrations**: Simple schema versioning with SQL scripts
- **30-Day Retention**: Built-in datetime functions for rolling window cleanup
- **Async Compatible**: aiosqlite provides async interface for FastAPI integration

**Alternatives Considered**:
1. **PostgreSQL**
   - Rejected: Overkill for demo; requires separate database server setup
   - Migration path available if production deployment needs it

2. **In-Memory Only (No Persistence)**
   - Rejected: Need to persist conversation history across agent restarts for demo continuity

3. **MongoDB/Document DB**
   - Rejected: Relational structure fits entities better; SQL more familiar to team

**Schema Design Highlights**:
- `users` table: User profiles with location, preferences
- `conversations` table: Conversation threads between users
- `messages` table: Individual messages with timestamps
- `ai_requests` table: Log of all AI feature requests with metadata
- `authenticity_assessments` table: Cached verification results
- `activity_suggestions` table: Cached location recommendations
- Indexes on foreign keys and timestamp columns for query performance

**Async Implementation Pattern** (with FastAPI):
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# Create async engine
engine = create_async_engine(
    "sqlite+aiosqlite:///./database/daite.db",
    echo=True  # Set to False in production
)

# Create async session factory
async_session = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False  # Important for async sessions
)

# FastAPI startup/shutdown events
@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.on_event("shutdown")
async def shutdown():
    await engine.dispose()

# Dependency injection for database sessions
async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session
```

**Best Practices**:
- Use WAL (Write-Ahead Logging) mode for better concurrency
- Use `create_async_engine` with `sqlite+aiosqlite:///` connection string
- Set `expire_on_commit=False` for async sessions to prevent lazy loading issues
- Add created_at/updated_at timestamps to all tables
- Use ON DELETE CASCADE for referential integrity
- Implement soft deletes for 30-day retention (deleted_at column)
- Regular VACUUM operations to reclaim space from deleted records
- Use FastAPI startup/shutdown events for connection lifecycle management

**Migration Strategy**:
```python
# database/migrations/001_initial_schema.sql
CREATE TABLE users (...);
CREATE TABLE conversations (...);
CREATE TABLE messages (...);
-- etc.

# Run migrations on agent startup
async def run_migrations():
    async with engine.begin() as conn:
        for migration_file in sorted(glob.glob("database/migrations/*.sql")):
            await conn.execute(text(open(migration_file).read()))
```

**References**:
- SQLite Best Practices: https://www.sqlite.org/bestprac.html
- Python aiosqlite for async: https://github.com/omnilib/aiosqlite
- SQLAlchemy Async Engine: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html

---

## Decision 4: PimEyes API Integration

**Decision**: Integrate PimEyes REST API (direct HTTP client) for photo verification in Authenticity Check tool

**Version Specifics**:
- **Package**: No official Python SDK available
- **Implementation**: Direct REST API integration using `httpx` async client
- **Alternative Packages**: Only Selenium-based scrapers available (not recommended for production)
- **Rate Limits**: 10 searches per IP address (confirm with PimEyes documentation)

**Rationale**:
- **Spec Requirement**: Explicitly specified during clarification (Q5)
- **Proven Technology**: Industry-standard reverse image search for face recognition
- **Rich Metadata**: Provides confidence scores, match locations, visual similarity metrics
- **API Availability**: REST API available, requires direct HTTP integration

**Implementation Approach** (httpx client):
```python
import httpx
from typing import Dict, Any

class PimEyesClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.pimeyes.com/v1"  # Verify actual endpoint
        self.client = httpx.AsyncClient(
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(3.0)  # 3-second timeout
        )

    async def reverse_image_search(
        self,
        photo_url: str,
        photo_hash: str
    ) -> Dict[str, Any]:
        """Perform reverse image search on profile photo."""
        # Check cache first by photo_hash
        cached_result = await self.get_cached_result(photo_hash)
        if cached_result:
            return cached_result

        # Call PimEyes API
        response = await self.client.post(
            f"{self.base_url}/search",
            json={"image_url": photo_url}
        )
        response.raise_for_status()

        result = response.json()
        # Cache result for 1 hour
        await self.cache_result(photo_hash, result, ttl=3600)
        return result
```

- Wrap PimEyes REST API in a service class (`pimeyes_client.py`)
- Use `httpx.AsyncClient` for async HTTP requests
- Cache results by profile photo hash to avoid redundant API calls
- Implement timeout (3 seconds) to stay within 5-second total latency budget
- Handle API errors gracefully (rate limits, network failures, invalid images)
- Return structured response mapping to three-tier confidence system:
  - < 70%: "Insufficient data"
  - 70-85%: "Some concerns detected"
  - > 85%: "High confidence concerns"

**Cost Considerations**:
- PimEyes API pricing: ~$0.10-0.50 per search (verify current pricing)
- Implement aggressive caching (1-hour TTL per profile photo)
- Rate limiting (10/hour) naturally constrains API costs for demo

**Fallback Strategy**:
If PimEyes unavailable:
- Check local cache first
- If no cache, return "Service temporarily unavailable" with retry option
- Log failure for monitoring

**References**:
- PimEyes API Documentation: https://pimeyes.com/en/api
- httpx Async Client: https://www.python-httpx.org/async/
- Note: No official Python SDK; only Selenium-based scrapers exist (not recommended)

---

## Decision 5: Google Places API for Location Suggestions

**Decision**: Use Google Places API (New) for venue recommendations in Location tool

**Version Specifics**:
- **Package**: `google-maps-places` (official Google client library)
- **Client Class**: `PlacesAsyncClient` for async operations
- **Authentication**: Application Default Credentials (ADC) or API key
- **Installation**: `pip install google-maps-places`

**Rationale**:
- **Comprehensive Data**: Hours, ratings, photos, price level, user reviews
- **Nearby Search**: Radius-based search with ranking by prominence or distance
- **Real-Time Info**: Current operational status, wait times (via Popular Times)
- **Well-Documented**: Mature API with extensive Python client libraries
- **Cost-Effective**: $5 per 1000 requests; demo usage ~100-500 requests/month
- **Async Support**: Official `PlacesAsyncClient` for async/await integration

**Implementation Approach** (google-maps-places):
```python
# services/places_client.py
from google.maps.places import PlacesAsyncClient
from typing import List

class PlacesClient:
    def __init__(self, api_key: str):
        self.client = PlacesAsyncClient(api_key=api_key)

    async def get_nearby_venues(
        self,
        lat: float,
        lon: float,
        interests: List[str],
        radius_meters: int = 5000
    ) -> List[VenueSuggestion]:
        # Map interests to place types
        place_types = self._map_interests_to_types(interests)

        # Call Places API Nearby Search
        request = {
            "location": {"latitude": lat, "longitude": lon},
            "radius": radius_meters,
            "types": place_types,
            "open_now": True  # Only suggest currently open venues
        }

        response = await self.client.search_nearby(request)

        # Enrich with operational details
        enriched = [
            self._enrich_venue(venue)
            for venue in response.places[:10]  # Limit to top 10
        ]

        # Rank by conversation relevance + rating
        ranked = self._rank_by_relevance(enriched, interests)

        return ranked[:5]  # Return top 5
```

**Interest → Place Type Mapping**:
- "coffee" → `["cafe", "coffee_shop"]`
- "music" → `["night_club", "bar", "music_venue"]`
- "food" → `["restaurant", "bakery"]`
- "active" → `["park", "gym", "bowling_alley"]`
- Default (no interests) → `["cafe", "restaurant", "park"]` (safe first-date venues)

**Caching Strategy**:
- Cache venue details by place_id for 24 hours
- Cache nearby search results by (lat, lon, radius, interests) for 1 hour
- Invalidate cache for "open_now" after venue closes

**References**:
- Google Places API (New): https://developers.google.com/maps/documentation/places/web-service/overview
- google-maps-places Library: https://pypi.org/project/google-maps-places/
- PlacesAsyncClient Documentation: https://googleapis.github.io/python-maps-places/

---

## Decision 6: Testing Strategy

**Decision**: Multi-layered testing approach with Vitest, pytest, and Playwright

**Rationale**:
- **Unit Tests (Vitest)**: Fast feedback for React component logic and hooks
- **Unit Tests (pytest)**: Test agent tools, services, and database layer in isolation
- **Integration Tests (pytest)**: Test full agent workflows (tool invocation → external API → database → response)
- **Contract Tests (pytest)**: Verify agent API adheres to OpenAPI spec
- **E2E Tests (Playwright)**: Validate user journeys from browser through agent to database

**Test Coverage Targets**:
- Frontend components: 80% statement coverage
- Agent tools: 90% statement coverage (critical path)
- Services (PimEyes, Places): 100% coverage with mocked APIs
- Database layer: 85% coverage

**Test Organization**:
```
daite-agent/tests/
├── unit/
│   ├── test_authenticity_tool.py
│   ├── test_location_tool.py
│   ├── test_conversation_tool.py
│   └── services/
│       ├── test_pimeyes_client.py
│       └── test_places_client.py
├── integration/
│   ├── test_authenticity_workflow.py
│   ├── test_location_workflow.py
│   └── test_conversation_workflow.py
└── contract/
    └── test_agent_api_contract.py

frontend/tests/
├── unit/
│   ├── components/
│   │   ├── AIPromptButton.test.tsx
│   │   ├── AuthenticityResults.test.tsx
│   │   └── LocationSuggestions.test.tsx
│   └── hooks/
│       ├── useAgentTool.test.ts
│       └── useRateLimit.test.ts
└── e2e/
    ├── authenticity-check.spec.ts
    ├── location-suggestions.spec.ts
    └── conversation-guidance.spec.ts
```

**Mocking Strategy**:
- Mock external APIs (PimEyes, Google Places) in all tests except integration layer
- Use pytest fixtures for database setup/teardown with in-memory SQLite
- Use MSW (Mock Service Worker) for frontend API mocking in Vitest tests
- Use Playwright's network interception for E2E test isolation

**TDD Workflow**:
1. Write failing test based on acceptance scenario
2. Get user approval of test (or skip for internal implementation)
3. Implement minimal code to pass
4. Refactor with green tests
5. Repeat for next scenario

**References**:
- Vitest Documentation: https://vitest.dev/
- Pytest Best Practices: https://docs.pytest.org/en/stable/goodpractices.html
- Playwright for React: https://playwright.dev/docs/test-components

---

## Decision 7: Development Environment Setup

**Decision**: Docker Compose for unified development environment

**Rationale**:
- **Consistency**: Same environment across all developer machines
- **Isolation**: No Python/Node version conflicts with system installations
- **Service Orchestration**: Single command to spin up agent + frontend + database

**docker-compose.yml Structure**:
```yaml
version: '3.8'
services:
  agent:
    build: ./daite-agent
    ports:
      - "8000:8000"  # Agent API port
    environment:
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - PIMEYES_API_KEY=${PIMEYES_API_KEY}
      - GOOGLE_PLACES_API_KEY=${GOOGLE_PLACES_API_KEY}
    volumes:
      - ./daite-agent:/app
      - ./database:/database
    command: python -m uvicorn agent:app --reload --host 0.0.0.0

  frontend:
    build: ./frontend
    ports:
      - "42069:42069"  # Vite dev server
    volumes:
      - ./frontend:/app
      - /app/node_modules  # Prevent node_modules sync
    environment:
      - VITE_AGENT_API_URL=http://agent:8000
    command: npm run dev -- --host 0.0.0.0
```

**Environment Variables** (`.env.example`):
```bash
ANTHROPIC_API_KEY=your_key_here
PIMEYES_API_KEY=your_key_here
GOOGLE_PLACES_API_KEY=your_key_here
DATABASE_PATH=./database/daite.db
RATE_LIMIT_PER_HOUR=10
DATA_RETENTION_DAYS=30
```

**References**:
- Docker Compose Best Practices: https://docs.docker.com/compose/compose-file/

---

## Summary of Key Decisions

| Area                    | Technology                   | Version/Package                               | Rationale                                                             |
| ----------------------- | ---------------------------- | --------------------------------------------- | --------------------------------------------------------------------- |
| AI Agent Framework      | Claude Agent SDK (Python)    | `claude-agent-sdk` 0.1.1, Python 3.10+        | Structured tool calling, conversation management, type safety         |
| Frontend                | Vite + React + TypeScript    | Vite 5.x, React 18.x, TypeScript 5.3+         | Fast HMR, modern tooling, mature ecosystem                            |
| Database                | SQLite with async            | `aiosqlite`, `sqlite+aiosqlite:///`           | Zero-config, async support, sufficient for demo scale                 |
| Photo Verification      | PimEyes API (REST)           | `httpx` async client (no official SDK)        | Spec requirement, industry-standard, requires direct HTTP integration |
| Location Data           | Google Places API            | `google-maps-places` with `PlacesAsyncClient` | Comprehensive venue data, real-time info, official async client       |
| Testing                 | Vitest + pytest + Playwright | -                                             | Multi-layered coverage for frontend, backend, E2E                     |
| Development Environment | Docker Compose               | -                                             | Consistency, isolation, easy orchestration                            |

**Key Research Findings**:
- **Python Version Updated**: Changed from 3.11+ to 3.10+ (Claude Agent SDK requirement)
- **PimEyes SDK Unavailable**: No official Python SDK; must use direct REST API with httpx
- **Async Database Pattern**: Use `expire_on_commit=False` for async SQLAlchemy sessions
- **Google Places Client**: Use official `PlacesAsyncClient` from `google-maps-places` package

**Next Steps**: Proceed to Phase 1 (data-model.md, contracts/, quickstart.md)
