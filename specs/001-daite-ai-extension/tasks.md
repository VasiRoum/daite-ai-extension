# Tasks: D-AI-TE AI Extension

**Input**: Design documents from `/specs/001-daite-ai-extension/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Tests are included per TDD workflow specified in constitution.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

---

## 📊 Current Status (Updated: 2025-10-19)

✅ **Phase 1: Setup** - COMPLETE (9/9 tasks)
✅ **Phase 2: Foundational** - COMPLETE (21/21 tasks)
  - ✅ Claude Agent SDK integration complete
✅ **Phase 3: User Story 1 (Authenticity)** - COMPLETE (18/18 tasks)
  - ✅ Implementation complete (T035-T048)
  - ✅ Tests complete (T031-T034)
  - ✅ Services running: Agent on :8000, Frontend on :42069
  - ✅ Database initialized with schema and migrations
  - ✅ Claude Agent SDK MCP server with check_authenticity tool
✅ **Phase 4: User Story 2 (Location)** - COMPLETE (20/20 tasks)
  - ✅ Implementation complete (T053-T068)
  - ✅ Tests complete (T049-T052)
  - ✅ Google Places API integration with PlacesAsyncClient
  - ✅ Interest extraction and relevance scoring
  - ✅ Location permission handling with just-in-time prompts
✅ **Phase 5: User Story 3 (Conversation)** - COMPLETE (19/19 tasks)
  - ✅ Implementation complete (T073-T087)
  - ✅ Tests complete (T069-T072)
  - ✅ Claude API integration for prompt generation
  - ✅ Conversation stage detection (initial/mid/stalled/transition)
  - ✅ Harmful content detection and safety handling
⏳ **Phase 6: Polish** - IN PROGRESS (7/17 tasks)
  - ✅ T091: Performance monitoring with p95 latency tracking
  - ✅ T094: Accessibility features (WCAG 2.1 Level AA)
  - ✅ T097: Security headers middleware
  - ✅ T098: Input validation (SQL injection/XSS prevention)
  - ✅ T099: Database indexes for performance
  - ✅ T102: Code cleanup and refactoring
  - ✅ T103: README update with current project state
  - ⏳ T088-T090: Documentation (pending)
  - ⏳ T092-T093: GDPR endpoints (pending)
  - ⏳ T095-T096: Unit tests (pending)
  - ⏳ T100-T101: Connection pooling and validation (pending)
  - ⏳ T104: Remove hardcoded test data and implement authentication (pending)

## Format: `[ID] [P?] [Story] Description`
- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions
- **Backend**: `daite-agent/src/`, `daite-agent/tests/`
- **Frontend**: `frontend/src/`, `frontend/tests/`
- **Database**: `database/`
- **Docs**: `docs/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure per plan.md and quickstart.md

- [X] T001 Create project directory structure (daite-agent/, frontend/, database/, docs/) per plan.md:140-200
- [X] T002 Initialize Python project in daite-agent/ with pyproject.toml (Python 3.10+, claude-agent-sdk 0.1.1 per research.md:16-20)
- [X] T003 [P] Initialize Node.js project in frontend/ with package.json (Vite 5.x, React 18.x, TypeScript 5.3+ per plan.md:14-22)
- [X] T004 [P] Create .env.example with required API keys (ANTHROPIC_API_KEY, PIMEYES_API_KEY, GOOGLE_PLACES_API_KEY per quickstart.md:56-80)
- [X] T005 [P] Create docker-compose.yml for agent and frontend services per quickstart.md:38-43 and research.md:338-364
- [X] T006 [P] Configure ESLint and Prettier for frontend in frontend/.eslintrc.json and frontend/.prettierrc
- [X] T007 [P] Configure Black, isort, and mypy for backend in daite-agent/pyproject.toml per constitution.md Code Quality Standards
- [X] T008 [P] Create .gitignore for Python, Node.js, and environment files
- [X] T009 [P] Create database/schema.sql with all 8 tables per data-model.md (users, profiles, conversations, messages, ai_requests, authenticity_assessments, activity_suggestions, conversation_prompts)

**Checkpoint**: Project structure complete, dependencies installable via `npm install` and `pip install -e .`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T010 Setup SQLite database connection with aiosqlite in daite-agent/src/db/sqlite_client.py per research.md:180-212 (async engine, expire_on_commit=False)
- [X] T011 Implement database migration runner in daite-agent/src/db/migrations/__init__.py per research.md:224-237
- [X] T012 [P] Create User SQLAlchemy model in daite-agent/src/models/user.py per data-model.md:39-71
- [X] T013 [P] Create Profile SQLAlchemy model in daite-agent/src/models/profile.py per data-model.md:74-110
- [X] T014 [P] Create Conversation SQLAlchemy model in daite-agent/src/models/conversation.py per data-model.md:113-144
- [X] T015 [P] Create Message SQLAlchemy model in daite-agent/src/models/message.py per data-model.md:147-179
- [X] T016 [P] Create AI Request SQLAlchemy model in daite-agent/src/models/ai_request.py per data-model.md:185-226
- [X] T017 Implement rate limiter service in daite-agent/src/services/rate_limiter.py (10 requests per feature per hour per spec.md:100)
- [X] T018 Implement data retention cleanup service in daite-agent/src/services/cleanup.py (30-day rolling window per spec.md:96)
- [X] T019 Setup FastAPI application in daite-agent/src/agent.py with startup/shutdown events per research.md:198-207
- [X] T020 Create Claude Agent SDK server with create_sdk_mcp_server in daite-agent/src/agent.py per research.md:67-73
- [X] T021 [P] Implement error handling middleware in daite-agent/src/middleware/error_handler.py with GDPR-compliant logging
- [X] T022 [P] Implement CORS middleware in daite-agent/src/middleware/cors.py for frontend communication
- [X] T023 [P] Create base React app structure in frontend/src/App.tsx with routing setup
- [X] T024 [P] Create ChatInterface container component in frontend/src/components/ChatInterface.tsx per plan.md:172
- [X] T025 [P] Create AIPromptButton component in frontend/src/components/AIPromptButton.tsx with three tool selection (Tick/Location/Chat) per plan.md:173
- [X] T026 [P] Create agent API client service in frontend/src/services/agentClient.ts with base URL from env (VITE_AGENT_API_URL)
- [X] T027 [P] Create useAgentTool custom hook in frontend/src/hooks/useAgentTool.ts for calling agent tools per plan.md:182
- [X] T028 [P] Create useRateLimit custom hook in frontend/src/hooks/useRateLimit.ts for tracking request limits per plan.md:183
- [X] T029 [P] Create TypeScript type definitions in frontend/src/types/index.ts from contracts/*.yaml schemas
- [X] T030 Create sample seed data in database/seed_data.sql with 10 demo profiles per quickstart.md:96-105

**Checkpoint**: Foundation ready - database accessible, agent framework configured, frontend shell running, user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Authenticity Verification (Priority: P1) 🎯 MVP

**Goal**: Enable users to verify profile authenticity using photo analysis, conversation patterns, and profile consistency checks within 5 seconds

**Independent Test**: Initiate authenticity checks on demo profiles (verified, suspicious, fake) and validate clear, actionable feedback with three-tier confidence system appears within 5 seconds per spec.md:25

### Tests for User Story 1 ⚠️

**NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T031 [P] [US1] Contract test for POST /tools/authenticity/check in daite-agent/tests/contract/test_authenticity_contract.py validating contracts/authenticity-api.yaml schema
- [X] T032 [P] [US1] Integration test for authenticity verification workflow in daite-agent/tests/integration/test_authenticity_workflow.py covering all 4 acceptance scenarios from spec.md:27-33
- [X] T033 [P] [US1] Unit test for PimEyes client in daite-agent/tests/unit/services/test_pimeyes_client.py with mocked API responses
- [X] T034 [P] [US1] E2E test for authenticity check UI flow in frontend/tests/e2e/authenticity-check.spec.ts using Playwright

### Implementation for User Story 1

- [X] T035 [P] [US1] Create Authenticity Assessment SQLAlchemy model in daite-agent/src/models/authenticity_assessment.py per data-model.md:229-266
- [X] T036 [US1] Implement PimEyes HTTP client in daite-agent/src/services/pimeyes_client.py using httpx.AsyncClient per research.md:262-298 (no official SDK, direct REST API)
- [X] T037 [US1] Implement conversation pattern analysis service in daite-agent/src/services/analysis.py (detect automated responses, inconsistencies)
- [X] T038 [US1] Implement profile consistency checker in daite-agent/src/services/analysis.py (validate bio vs messages, photo metadata)
- [X] T039 [US1] Implement three-tier confidence scoring logic in daite-agent/src/services/analysis.py (<70% insufficient, 70-85% some concerns, >85% high concerns per spec.md:89)
- [X] T040 [US1] Implement authenticity tool using @tool decorator in daite-agent/src/tools/authenticity.py per research.md:42-74 calling PimEyes + analysis services
- [X] T041 [US1] Implement POST /tools/authenticity/check endpoint per contracts/authenticity-api.yaml:14-58 with 5-second timeout
- [X] T042 [US1] Add authenticity tool to agent server in daite-agent/src/agent.py with create_sdk_mcp_server per research.md:70
- [X] T043 [US1] Add logging and error handling for PimEyes API failures (rate limits, timeouts, network errors) with graceful degradation per spec.md:99
- [X] T044 [US1] Implement photo hash caching in daite-agent/src/services/pimeyes_client.py (1-hour TTL per data-model.md:82)
- [X] T045 [P] [US1] Create AuthenticityResults component in frontend/src/components/AuthenticityResults.tsx displaying confidence score, tier, and flags per plan.md:174
- [X] T046 [US1] Integrate AuthenticityResults with AIPromptButton in frontend/src/components/ChatInterface.tsx showing modal with results
- [X] T047 [US1] Add optimistic UI loading state (spinner, "Analyzing...") to AIPromptButton during 5-second check
- [X] T048 [US1] Add error handling UI for rate limit (429), service unavailable (503), and network errors with retry button

**Checkpoint**: At this point, User Story 1 should be fully functional - users can check authenticity and receive three-tier assessments within 5 seconds. Run tests T031-T034 to validate.

---

## Phase 4: User Story 2 - Local Activity Suggestions (Priority: P2)

**Goal**: Generate 3-5 contextual venue recommendations based on conversation interests, location, and current time within 10 seconds

**Independent Test**: Request location suggestions from conversations with varying interests, verify relevant recommendations with distance/cost/hours appear within 10 seconds per spec.md:42

### Tests for User Story 2 ⚠️

- [X] T049 [P] [US2] Contract test for POST /tools/location/suggest in daite-agent/tests/contract/test_location_contract.py validating contracts/location-api.yaml schema
- [X] T050 [P] [US2] Integration test for location suggestions workflow in daite-agent/tests/integration/test_location_workflow.py covering all 4 acceptance scenarios from spec.md:44-50
- [X] T051 [P] [US2] Unit test for Google Places client in daite-agent/tests/unit/services/test_places_client.py with mocked PlacesAsyncClient
- [X] T052 [P] [US2] E2E test for location permission prompt and suggestions in frontend/tests/e2e/location-suggestions.spec.ts using Playwright

### Implementation for User Story 2

- [X] T053 [P] [US2] Create Activity Suggestion SQLAlchemy model in daite-agent/src/models/activity_suggestion.py per data-model.md:269-307
- [X] T054 [US2] Implement Google Places client in daite-agent/src/services/places_client.py using PlacesAsyncClient per research.md:346-386
- [X] T055 [US2] Implement interest extraction from conversation in daite-agent/src/services/analysis.py (parse messages for "coffee", "music", "food", etc.)
- [X] T056 [US2] Implement interest → place type mapping in daite-agent/src/services/places_client.py per research.md:388-393
- [X] T057 [US2] Implement relevance scoring algorithm in daite-agent/src/services/places_client.py (rank by conversation match + rating + distance)
- [X] T058 [US2] Implement location tool using @tool decorator in daite-agent/src/tools/location.py per research.md:42-74 calling Places API + analysis
- [X] T059 [US2] Implement POST /tools/location/suggest endpoint per contracts/location-api.yaml:14-58 with 10-second timeout and location permission check
- [X] T060 [US2] Add location tool to agent server in daite-agent/src/agent.py
- [X] T061 [US2] Add logging and error handling for Google Places API failures with fallback to cached results
- [X] T062 [US2] Implement venue caching by place_id (24-hour TTL) and nearby search caching (1-hour TTL) per research.md:395-398
- [X] T063 [P] [US2] Create LocationSuggestions component in frontend/src/components/LocationSuggestions.tsx displaying 3-5 venues with distance/price/rating per plan.md:175
- [X] T064 [US2] Implement browser geolocation API wrapper in frontend/src/services/location.ts with permission handling
- [X] T065 [US2] Add location permission prompt UI when user taps Location button (just-in-time request per spec.md:103)
- [X] T066 [US2] Integrate LocationSuggestions with AIPromptButton showing modal with map markers (optional) and shareable venue cards
- [X] T067 [US2] Add loading state ("Finding nearby spots...") during 10-second search
- [X] T068 [US2] Add error handling UI for permission denied (403), no results, and API failures

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently - users can check authenticity AND get location suggestions. Run tests T049-T052 to validate US2.

---

## Phase 5: User Story 3 - Conversation Guidance (Priority: P3)

**Goal**: Provide 3-5 contextual conversation prompts based on chat stage and history within 3 seconds

**Independent Test**: Request guidance at different conversation stages (new, mid, stalled) and verify stage-appropriate suggestions appear within 3 seconds per spec.md:59

### Tests for User Story 3 ⚠️

- [X] T069 [P] [US3] Contract test for POST /tools/conversation/suggest in daite-agent/tests/contract/test_conversation_contract.py validating contracts/conversation-api.yaml schema
- [X] T070 [P] [US3] Integration test for conversation guidance workflow in daite-agent/tests/integration/test_conversation_workflow.py covering all 4 acceptance scenarios from spec.md:61-67
- [X] T071 [P] [US3] Unit test for conversation stage detection in daite-agent/tests/unit/services/test_analysis.py
- [X] T072 [P] [US3] E2E test for harmful content detection in frontend/tests/e2e/conversation-guidance.spec.ts using Playwright

### Implementation for User Story 3

- [X] T073 [P] [US3] Create Conversation Prompt SQLAlchemy model in daite-agent/src/models/conversation_prompt.py per data-model.md:310-341
- [X] T074 [US3] Implement conversation stage detection in daite-agent/src/services/analysis.py (classify: initial/mid/stalled/transition per data-model.md:318)
- [X] T075 [US3] Implement harmful content detection in daite-agent/src/services/content_moderation.py (flag harassment, explicit content per contracts/conversation-api.yaml:168-195)
- [X] T076 [US3] Implement Claude-based prompt generation in daite-agent/src/services/prompt_generator.py using Anthropic API with conversation context
- [X] T077 [US3] Implement relevance scoring for prompts in daite-agent/src/services/prompt_generator.py (0-100 score per data-model.md:319)
- [X] T078 [US3] Implement conversation tool using @tool decorator in daite-agent/src/tools/conversation.py per research.md:42-74
- [X] T079 [US3] Implement POST /tools/conversation/suggest endpoint per contracts/conversation-api.yaml:14-58 with 3-second timeout
- [X] T080 [US3] Add conversation tool to agent server in daite-agent/src/agent.py
- [X] T081 [US3] Add harmful content response handling (422 status) with user safety recommendations per contracts/conversation-api.yaml:40-46
- [X] T082 [US3] Add logging for harmful content detection (GDPR-compliant, privacy-preserving)
- [X] T083 [P] [US3] Create ConversationPrompts component in frontend/src/components/ConversationPrompts.tsx displaying 3-5 suggestions with copy-to-clipboard per plan.md:176
- [X] T084 [US3] Integrate ConversationPrompts with AIPromptButton showing modal with prompt cards
- [X] T085 [US3] Add loading state ("Analyzing conversation...") during 3-second generation
- [X] T086 [US3] Add error handling UI for harmful content (422) showing safety alert and report button
- [X] T087 [US3] Implement prompt personalization hints (e.g., "Customize this before sending")

**Checkpoint**: All user stories should now be independently functional. Run tests T069-T072 to validate US3. Test all three features together for integration.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T088 [P] Add comprehensive API documentation in docs/api.md covering all three tools with example requests/responses
- [ ] T089 [P] Create architecture diagram in docs/architecture.md per plan.md:199 showing agent → services → external APIs flow
- [ ] T090 [P] Add user guide in docs/user-guide.md with screenshots demonstrating all three AI features
- [X] T091 Implement performance monitoring with logging for p95 latencies (5s/10s/3s targets per spec.md:120-124) - Created PerformanceMonitor service with p95 tracking, performance logging middleware, external API call tracking
- [ ] T092 Implement GDPR data export endpoint in daite-agent/src/api/gdpr.py allowing users to download their AI request history
- [ ] T093 Implement GDPR data deletion endpoint in daite-agent/src/api/gdpr.py (right to be forgotten)
- [X] T094 Add accessibility features to frontend components (ARIA labels, keyboard navigation, screen reader support for WCAG 2.1 Level AA per plan.md:94) - Added ARIA roles, labels, live regions, and hidden decorative elements
- [ ] T095 [P] Add unit tests for all SQLAlchemy models in daite-agent/tests/unit/models/ (test validation rules, relationships)
- [ ] T096 [P] Add frontend component unit tests with Vitest in frontend/tests/unit/components/ (test loading states, error states, user interactions)
- [X] T097 Implement security headers middleware in daite-agent/src/middleware/security.py (CSP, HSTS, X-Frame-Options) - Created SecurityHeadersMiddleware with comprehensive headers
- [X] T098 Add input validation for all API endpoints (sanitize conversation content, validate coordinates, check SQL injection) - Created InputValidator with SQL injection/XSS prevention, integrated into all API endpoints
- [X] T099 Optimize database queries with indexes per data-model.md (add indexes on foreign keys, timestamps, rate limiting queries) - Added indexes on created_at columns, foreign keys, and composite indexes
- [ ] T100 Add connection pooling for httpx clients (PimEyes, Google Places) for performance
- [ ] T101 Run quickstart.md validation end-to-end (docker-compose up, test all features, verify all commands work)
- [X] T102 Code cleanup and refactoring pass (remove TODOs, fix linting errors, ensure <500 lines per file) - Extracted ContentModerationService, reduced analysis.py from 544 to 430 lines, no TODO comments
- [X] T103 Update README.md with project overview, current implementation status, and complete feature descriptions
- [ ] T104 Remove hardcoded test data and implement dynamic user authentication - Replace hardcoded `requested_by_user_id: 'user-001'` in frontend/src/components/AIPromptButton.tsx (lines 53, 72, 92) with authenticated user context; implement UserContext provider or authentication system to make all user IDs dynamic based on real logged-in users; ensure no mock data remains in production code paths

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup (Phase 1) completion - BLOCKS all user stories
- **User Stories (Phases 3-5)**: All depend on Foundational (Phase 2) completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3)
- **Polish (Phase 6)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Independent of US1 (uses different services/models)
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Independent of US1/US2 (shares analysis.py service)

### Within Each User Story

- Tests (T031-T034, T049-T052, T069-T072) MUST be written and FAIL before implementation
- Models before services (T035 before T036, T053 before T054, T073 before T074)
- Services before tools (T036-T039 before T040, T054-T057 before T058, T074-T077 before T078)
- Tools before endpoints (T040 before T041, T058 before T059, T078 before T079)
- Backend complete before frontend integration (T041 before T045, T059 before T063, T079 before T083)
- Story complete before moving to next priority

### Parallel Opportunities

**Setup Phase (Phase 1)**:
- T002, T003, T004, T005, T006, T007, T008, T009 can all run in parallel

**Foundational Phase (Phase 2)**:
- T012, T013, T014, T015, T016 (all models) can run in parallel
- T021, T022, T023, T024, T025, T026, T027, T028, T029 (middleware and frontend shell) can run in parallel after T019-T020

**User Story 1 (Phase 3)**:
- T031, T032, T033, T034 (all tests) can run in parallel
- T045 (frontend component) can run in parallel with T043-T044 (backend caching)

**User Story 2 (Phase 4)**:
- T049, T050, T051, T052 (all tests) can run in parallel
- T063 (frontend component) can run in parallel with T061-T062 (backend caching)

**User Story 3 (Phase 5)**:
- T069, T070, T071, T072 (all tests) can run in parallel
- T083 (frontend component) can run in parallel with T081-T082 (backend safety)

**Polish Phase (Phase 6)**:
- T088, T089, T090, T095, T096 (all documentation and unit tests) can run in parallel

**Cross-Story Parallelization**:
- After Foundational phase complete, Developer A can work on US1 (T031-T048) while Developer B works on US2 (T049-T068) and Developer C works on US3 (T069-T087) simultaneously

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task T031: "Contract test for POST /tools/authenticity/check in daite-agent/tests/contract/test_authenticity_contract.py"
Task T032: "Integration test for authenticity verification workflow in daite-agent/tests/integration/test_authenticity_workflow.py"
Task T033: "Unit test for PimEyes client in daite-agent/tests/unit/services/test_pimeyes_client.py"
Task T034: "E2E test for authenticity check UI flow in frontend/tests/e2e/authenticity-check.spec.ts"

# Launch frontend component in parallel with backend caching:
Task T043: "Add logging and error handling for PimEyes API failures"
Task T044: "Implement photo hash caching in daite-agent/src/services/pimeyes_client.py"
Task T045: "Create AuthenticityResults component in frontend/src/components/AuthenticityResults.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T009)
2. Complete Phase 2: Foundational (T010-T030) - CRITICAL checkpoint
3. Complete Phase 3: User Story 1 (T031-T048)
4. **STOP and VALIDATE**: Run tests T031-T034, test with demo profiles
5. Deploy/demo authenticity verification feature if ready

**Estimated Total Tasks for MVP**: 48 tasks (Setup + Foundational + US1)

### Incremental Delivery

1. Complete Setup + Foundational (T001-T030) → Foundation ready
2. Add User Story 1 (T031-T048) → Test independently → Deploy/Demo (MVP with authenticity checks!)
3. Add User Story 2 (T049-T068) → Test independently → Deploy/Demo (adds location suggestions)
4. Add User Story 3 (T069-T087) → Test independently → Deploy/Demo (adds conversation guidance)
5. Add Polish (T088-T103) → Final production-ready release

Each story adds value without breaking previous stories.

### Parallel Team Strategy

With 3 developers after Foundational phase complete:

1. **Team completes Setup + Foundational together** (T001-T030)
2. **Once Foundational is done**:
   - **Developer A**: User Story 1 (T031-T048) - Authenticity verification
   - **Developer B**: User Story 2 (T049-T068) - Location suggestions
   - **Developer C**: User Story 3 (T069-T087) - Conversation guidance
3. Stories complete and integrate independently

**Total Task Count**: 104 tasks
- **Phase 1 (Setup)**: 9 tasks
- **Phase 2 (Foundational)**: 21 tasks (BLOCKS all stories)
- **Phase 3 (US1 - P1)**: 18 tasks (MVP)
- **Phase 4 (US2 - P2)**: 20 tasks
- **Phase 5 (US3 - P3)**: 19 tasks
- **Phase 6 (Polish)**: 17 tasks

**Parallel Opportunities**: 35+ tasks can run in parallel within their phases

**Independent Test Criteria**:
- **US1**: Test with demo profiles (verified/suspicious/fake), validate 3-tier assessments within 5s
- **US2**: Test with various conversation interests, validate 3-5 relevant venues within 10s
- **US3**: Test at different stages (new/mid/stalled), validate 3-5 contextual prompts within 3s

**Suggested MVP Scope**: Phases 1-3 (T001-T048) = Authenticity Verification only

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability (US1/US2/US3)
- Each user story is independently completable and testable
- Verify tests fail (Red) before implementing (Green) per TDD workflow in constitution.md
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Research references: See research.md for technology decisions (Decision 1-7)
- Data model references: See data-model.md for entity schemas (§1-8)
- API contract references: See contracts/*.yaml for endpoint specifications
- Setup guide: See quickstart.md for Docker setup and testing commands
