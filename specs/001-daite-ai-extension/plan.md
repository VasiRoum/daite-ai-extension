# Implementation Plan: D-AI-TE AI Extension

**Branch**: `001-daite-ai-extension` | **Date**: 2025-10-18 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-daite-ai-extension/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

D-AI-TE is an AI-powered extension for dating apps that provides three real-time support tools within chat interfaces: Authenticity Verification (Tick), Local Activity Suggestions (Location), and Conversation Guidance (Chat). The MVP will be built as a demo using the Claude Agent SDK with a Vite-based frontend to showcase AI capabilities operating inside a simulated dating chat environment. SQLite will handle data persistence for conversation history, user profiles, and AI request logs. This implementation serves as a proof-of-concept demonstrating D-AI-TE's core intelligence features before integration into production dating apps.

## Technical Context

**Language/Version**: TypeScript 5.3+ (frontend), Python 3.10+ (Claude Agent SDK backend - updated requirement)
**Primary Dependencies**:
- `claude-agent-sdk` 0.1.1 (PyPI) for AI agent implementation
- Anthropic Claude API for conversation analysis and content generation
- Vite 5.x for frontend build tooling
- React 18.x for UI components
- `aiosqlite` for async SQLite operations (`sqlite+aiosqlite:///` connection string)
- `httpx` async client for PimEyes REST API (no official Python SDK available)
- `google-maps-places` with `PlacesAsyncClient` for location suggestions

**Storage**: SQLite (local file-based database for demo; tables for users, conversations, profiles, ai_requests, authenticity_assessments, activity_suggestions)
**Testing**: Vitest for frontend unit tests, pytest for Python agent tests, Playwright for E2E testing
**Target Platform**: Web browser (Chrome/Firefox/Safari latest 2 versions), local development server
**Project Type**: Web application (frontend + backend agent)
**Performance Goals**:
- Authenticity verification: < 5 seconds p95
- Location suggestions: < 10 seconds p95
- Conversation guidance: < 3 seconds p95
- Frontend TTI: < 3 seconds
- Support 100 concurrent demo users

**Constraints**:
- API response times: < 200ms p95 (excluding external API calls to PimEyes/Places)
- SQLite query performance: < 100ms per query
- Memory footprint: < 512MB for agent process
- English language only for MVP
- Rate limiting: 10 requests per feature per hour per user
- Data retention: 30-day rolling window

**Scale/Scope**:
- Demo environment for 10-50 concurrent test users
- ~10 simulated dating profiles for testing
- Support for 100+ conversation message threads
- 3 distinct AI agent tools
- Single-page application with ~5-8 UI components

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Pre-Implementation Gates

✅ **Feature spec exists with prioritized, independently testable user stories**
- 3 user stories prioritized (P1: Authenticity, P2: Location, P3: Conversation)
- Each story has independent test criteria and acceptance scenarios

✅ **Acceptance scenarios are clear and user-approved**
- 4 acceptance scenarios per user story with Given-When-Then format
- Edge cases documented with resolution strategies

✅ **Success criteria are measurable and technology-agnostic**
- 13 measurable success criteria defined
- Performance targets specified (response times, uptime, user satisfaction)

✅ **Performance requirements are defined**
- API latency budgets: 3-10 seconds depending on feature
- Concurrent user support: 10,000 (production target), 100 (demo)
- Rate limiting and data retention policies specified

### Constitution Compliance Analysis

**I. Code Quality Standards**
- ✅ TypeScript strict mode will be enforced
- ✅ Python type hints with mypy validation
- ✅ ESLint/Prettier for frontend, Black/isort for backend
- ✅ File size limits enforceable via linting rules
- ⚠️ **POTENTIAL VIOLATION**: Claude Agent SDK may generate boilerplate exceeding 500-line limit
  - **Justification Required**: Auto-generated SDK scaffolding
  - **Mitigation**: Keep custom logic in separate focused modules

**II. Testing Discipline**
- ✅ TDD approach for all three AI agent tools
- ✅ Contract tests for agent API endpoints
- ✅ Integration tests for user journeys (3 stories)
- ✅ 80% coverage target achievable
- ✅ Edge cases from spec will have corresponding tests

**III. User Experience Consistency**
- ✅ Consistent interaction model (single AI button → 3 tools)
- ✅ Error messages defined (rate limiting, language support, permission denial)
- ✅ Response time SLAs specified per feature
- ✅ Accessibility: WCAG 2.1 Level AA (keyboard navigation, screen reader support)

**IV. Performance Requirements**
- ✅ Performance budgets defined for each AI feature
- ✅ Database query limit: < 100ms
- ✅ Frontend TTI: < 3 seconds
- ⚠️ **POTENTIAL CONCERN**: External API dependencies (PimEyes, Google Places) may exceed budgets
  - **Mitigation**: Implement caching, timeout handling, graceful degradation

**V. Simplicity & Maintainability**
- ✅ Using proven technologies (React, Vite, SQLite, Claude SDK)
- ✅ Minimal abstraction layers
- ⚠️ **COMPLEXITY JUSTIFICATION REQUIRED**: Two-tier architecture (frontend + backend agent)
  - **Why Needed**: Claude Agent SDK requires Python runtime; frontend requires browser environment
  - **Simpler Alternative Rejected**: Single JavaScript stack with direct Claude API calls
  - **Reason**: Agent SDK provides structured tool calling, conversation management, and state handling that would require significant custom implementation in pure JS

### Gates Summary

**Status**: ✅ PASSED with documented complexity justifications

**Violations Requiring Tracking**:
1. Potential auto-generated code exceeding line limits (SDK scaffolding)
2. Two-tier architecture complexity (frontend + agent backend)
3. External API latency risks (PimEyes, Google Places)

All violations have documented justifications in Complexity Tracking section below.

## Project Structure

### Documentation (this feature)

```
specs/001-daite-ai-extension/
├── plan.md              # This file
├── research.md          # Technology decisions and best practices
├── data-model.md        # Entity schemas and relationships
├── quickstart.md        # Development setup guide
├── contracts/           # API contract specifications
│   ├── authenticity-api.yaml
│   ├── location-api.yaml
│   └── conversation-api.yaml
└── tasks.md             # Implementation task breakdown (via /speckit.tasks)
```

### Source Code (repository root)

```
daite-agent/                    # Claude Agent SDK Python application
├── src/
│   ├── agent.py               # Main agent entry point
│   ├── tools/                 # Agent tool implementations
│   │   ├── authenticity.py    # Tick verification tool
│   │   ├── location.py        # Location suggestions tool
│   │   └── conversation.py    # Chat guidance tool
│   ├── services/              # Business logic
│   │   ├── pimeyes_client.py  # PimEyes API integration
│   │   ├── places_client.py   # Google Places API integration
│   │   └── analysis.py        # Conversation analysis
│   ├── models/                # Data models
│   │   ├── user.py
│   │   ├── conversation.py
│   │   ├── profile.py
│   │   └── assessment.py
│   └── db/                    # Database layer
│       ├── sqlite_client.py
│       └── migrations/
├── tests/
│   ├── unit/                  # Unit tests for tools and services
│   ├── integration/           # Integration tests for agent workflows
│   └── contract/              # API contract tests
├── requirements.txt
└── pyproject.toml

frontend/                       # Vite + React application
├── src/
│   ├── components/
│   │   ├── ChatInterface.tsx        # Main chat UI
│   │   ├── AIPromptButton.tsx       # AI feature trigger
│   │   ├── AuthenticityResults.tsx  # Tick results display
│   │   ├── LocationSuggestions.tsx  # Location results display
│   │   ├── ConversationPrompts.tsx  # Chat guidance display
│   │   └── ProfileCard.tsx          # User profile display
│   ├── services/
│   │   ├── agentClient.ts           # Claude Agent SDK API client
│   │   └── mockData.ts              # Demo/test data
│   ├── hooks/
│   │   ├── useAgentTool.ts          # Hook for agent tool calls
│   │   └── useRateLimit.ts          # Rate limiting logic
│   ├── types/
│   │   └── index.ts                 # TypeScript type definitions
│   ├── App.tsx
│   └── main.tsx
├── tests/
│   ├── unit/                        # Component unit tests
│   └── e2e/                         # Playwright E2E tests
├── package.json
├── vite.config.ts
└── tsconfig.json

database/
└── schema.sql                 # SQLite schema definition

docs/
└── architecture.md            # System architecture diagram
```

**Structure Decision**: Web application with separate frontend and backend agent

- **Frontend (Vite + React)**: Single-page application simulating a dating chat interface with the AI prompt button and result displays
- **Backend (Claude Agent SDK)**: Python-based agent implementing the three AI tools with structured conversation handling
- **Database (SQLite)**: Lightweight file-based storage for demo data persistence
- **Rationale**: This structure allows rapid iteration on UI/UX while leveraging Claude Agent SDK's robust conversation management and tool-calling framework

## Complexity Tracking

*Violations requiring justification per Constitution Principle V*

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two-tier architecture (frontend + backend agent) | Claude Agent SDK requires Python runtime environment; browser-based frontend requires separate JavaScript environment | Pure JavaScript implementation with direct Claude API calls would require building custom: (1) conversation state management, (2) structured tool calling framework, (3) agent orchestration logic - all of which Claude SDK provides battle-tested implementations for |
| Auto-generated SDK scaffolding exceeding 500 lines | Claude Agent SDK generates boilerplate agent setup code and configuration | Hand-rolling agent infrastructure would duplicate SDK functionality and increase maintenance burden; violation limited to generated files only, custom logic kept in focused < 500 line modules |
| External API dependencies (PimEyes, Google Places) | PimEyes required for photo verification (spec requirement); Google Places required for real-time venue data with hours/availability | Building custom photo verification or venue databases is out of scope for MVP demo; mitigated with caching, timeouts, and graceful degradation |
| Three separate test suites (frontend/backend/E2E) | Each layer requires appropriate testing strategy: Vitest for React components, pytest for Python agent logic, Playwright for user journeys | Unified test framework cannot span TypeScript + Python + browser environments; separation follows standard practices for full-stack applications |
