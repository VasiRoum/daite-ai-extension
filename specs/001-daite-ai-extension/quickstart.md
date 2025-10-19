# Quickstart Guide: D-AI-TE AI Extension

**Last Updated**: 2025-10-18
**Est. Setup Time**: 20-30 minutes

## Prerequisites

Before starting, ensure you have the following installed:

- **Docker Desktop** 4.20+ ([Download](https://www.docker.com/products/docker-desktop))
- **Git** 2.30+ (`git --version`)
- **Code Editor** (VS Code recommended)

**API Keys Required** (obtain before setup):
- Anthropic Claude API key ([Get key](https://console.anthropic.com/))
- PimEyes API key ([Get key](https://pimeyes.com/en/api))
- Google Places API key ([Get key](https://developers.google.com/maps/documentation/places/web-service/get-api-key))

---

## Quick Start (5 minutes)

```bash
# 1. Clone the repository
git clone <repo-url>
cd SPEC_DAITE

# 2. Checkout the feature branch
git checkout 001-daite-ai-extension

# 3. Copy environment template
cp .env.example .env

# 4. Edit .env and add your API keys
# (Use your favorite editor)
nano .env

# 5. Start all services with Docker Compose
docker-compose up --build

# 6. Open browser to http://localhost:42069
# You should see the D-AI-TE chat interface!
```

**That's it!** The agent backend runs on `:8000`, frontend on `:42069`, and SQLite database is auto-initialized.

---

## Detailed Setup

### Step 1: Environment Configuration

Create `.env` file in project root:

```bash
# Required API Keys
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxxxxxxx
PIMEYES_API_KEY=pim_xxxxxxxxxxxxxxxxxxxxx
GOOGLE_PLACES_API_KEY=AIzaxxxxxxxxxxxxxxxxxxxxx

# Database Configuration
DATABASE_PATH=./database/daite.db

# Rate Limiting
RATE_LIMIT_PER_HOUR=10

# Data Retention
DATA_RETENTION_DAYS=30

# Agent Configuration
AGENT_HOST=0.0.0.0
AGENT_PORT=8000

# Frontend Configuration
VITE_AGENT_API_URL=http://localhost:8000/api/v1

# Development Mode
DEBUG=true
LOG_LEVEL=INFO
```

### Step 2: Initialize Database

The database schema is automatically created on first run, but you can manually initialize it:

```bash
# From project root
docker-compose run agent python -m scripts.init_db

# Or manually with sqlite3
sqlite3 database/daite.db < database/schema.sql
```

### Step 3: Load Sample Data (Optional)

For demo purposes, load sample users and conversations:

```bash
docker-compose run agent python -m scripts.seed_data

# This creates:
# - 10 sample dating profiles
# - 5 active conversations
# - Sample message history
```

### Step 4: Verify Installation

```bash
# Check agent health
curl http://localhost:8000/health

# Expected response:
# {"status": "healthy", "version": "1.0.0"}

# Check frontend
curl http://localhost:42069

# Should return HTML of React app
```

---

## Development Workflow

### Running Services Individually

**Agent Backend Only**:
```bash
cd daite-agent
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn src.agent:app --reload --host 0.0.0.0 --port 8000
```

**Frontend Only**:
```bash
cd frontend
npm install
npm run dev
```

### Running Tests

**Agent Tests (pytest)**:
```bash
# All tests
docker-compose run agent pytest

# Unit tests only
docker-compose run agent pytest tests/unit/

# With coverage
docker-compose run agent pytest --cov=src --cov-report=html

# Open coverage/index.html in browser to view report
```

**Frontend Tests (Vitest)**:
```bash
# All tests
docker-compose run frontend npm test

# Watch mode
docker-compose run frontend npm run test:watch

# Coverage
docker-compose run frontend npm run test:coverage
```

**E2E Tests (Playwright)**:
```bash
# Make sure services are running first
docker-compose up -d

# Run E2E tests
docker-compose run frontend npx playwright test

# Run with UI
docker-compose run frontend npx playwright test --ui
```

### Linting & Formatting

**Python (Backend)**:
```bash
# Format code
docker-compose run agent black src/ tests/
docker-compose run agent isort src/ tests/

# Lint
docker-compose run agent flake8 src/ tests/
docker-compose run agent mypy src/
```

**TypeScript (Frontend)**:
```bash
# Format code
docker-compose run frontend npm run format

# Lint
docker-compose run frontend npm run lint

# Type check
docker-compose run frontend npm run type-check
```

---

## Using the D-AI-TE Demo

### 1. Starting a Conversation

1. Open http://localhost:42069 in your browser
2. Select a user from the "Profiles" sidebar
3. Click "Start Conversation" to begin chatting
4. Type messages in the chat input

### 2. Testing Authenticity Verification (Tick)

1. In an active conversation, click the **AI** button (sparkle icon)
2. Select **"Tick - Verify Authenticity"**
3. Wait 3-5 seconds for analysis
4. View results showing:
   - Confidence score (0-100%)
   - Tier classification (insufficient/some concerns/high concerns)
   - Photo analysis results
   - Conversation pattern flags

**Demo Profiles**:
- `sarah_smith`: Clean profile (low concerns)
- `fake_user_001`: Flagged profile (high concerns)
- `new_user_003`: Minimal data (insufficient)

### 3. Testing Location Suggestions (Location)

1. Click **AI** button in chat
2. Select **"Location - Find Date Spots"**
3. Grant location permission when prompted (or use default NYC location)
4. Wait 5-10 seconds for suggestions
5. View 3-5 venue recommendations with:
   - Name, address, distance
   - Price level and rating
   - Why it matches your conversation
   - "Open Now" status

**Testing Tips**:
- Mention interests in conversation ("I love coffee and live music")
- Location suggestions adapt to detected interests
- Try different times of day to see "Open Now" changes

### 4. Testing Conversation Guidance (Chat)

1. Click **AI** button in chat
2. Select **"Chat - Get Conversation Ideas"**
3. Wait 2-3 seconds for suggestions
4. View 3-5 conversation prompts with:
   - Suggested message text
   - Why it's relevant to your chat
   - When to use it (initial/mid/stalled/transition)

**Testing Scenarios**:
- **New conversation**: Get icebreaker questions
- **Mid conversation**: Get follow-up questions on topics mentioned
- **Stalled conversation**: Get conversation restarters
- **Transition**: Get prompts to plan a date

### 5. Testing Rate Limiting

1. Make 10 requests to any AI tool within 1 hour
2. On the 11th request, you'll see:
   - "Rate limit exceeded" message
   - Time until limit resets
   - Remaining requests count (0)

### 6. Testing Error Scenarios

**Location Permission Denied**:
1. Request location suggestions
2. Click "Deny" when browser asks for permission
3. See error: "Location permission required"

**Non-English Conversation**:
1. Type messages in Spanish/French/etc.
2. Request any AI tool
3. See message: "English-only support in MVP"

**API Service Down** (simulate):
1. Stop PimEyes/Places API containers
2. Request authenticity/location
3. See graceful error with retry option

---

## Debugging

### View Agent Logs

```bash
# Follow agent logs
docker-compose logs -f agent

# Search for errors
docker-compose logs agent | grep ERROR

# View last 100 lines
docker-compose logs --tail=100 agent
```

### View Database Contents

```bash
# Open SQLite CLI
sqlite3 database/daite.db

# Run queries
sqlite> SELECT * FROM users;
sqlite> SELECT * FROM ai_requests ORDER BY created_at DESC LIMIT 10;
sqlite> .exit
```

### Inspect API Requests

```bash
# Use curl to test agent endpoints directly
curl -X POST http://localhost:8000/api/v1/tools/authenticity/check \
  -H "Content-Type: application/json" \
  -d '{
    "profile_id": "profile-002",
    "conversation_id": "conv-001",
    "requested_by_user_id": "user-001"
  }'
```

### Common Issues

**Port Already in Use**:
```bash
# Find process using port 8000
lsof -i :8000
# Kill it or change AGENT_PORT in .env
```

**Database Locked**:
```bash
# Stop all services
docker-compose down
# Remove database lock
rm database/daite.db-shm database/daite.db-wal
# Restart
docker-compose up
```

**API Key Invalid**:
```bash
# Verify keys in .env
cat .env | grep API_KEY
# Test Anthropic key
curl https://api.anthropic.com/v1/messages \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "anthropic-version: 2023-06-01"
```

---

## Next Steps

1. **Run `/speckit.tasks`** to generate implementation task breakdown
2. **Start with P1 (Authenticity)** user story for MVP
3. **Write tests first** (TDD workflow per constitution)
4. **Refer to contracts/** for API specifications
5. **Check data-model.md** for database schema

---

## Useful Commands Reference

```bash
# Start everything
docker-compose up

# Start in background
docker-compose up -d

# Stop all services
docker-compose down

# Rebuild after code changes
docker-compose up --build

# View logs
docker-compose logs -f [service-name]

# Run command in service
docker-compose run agent [command]

# Reset database
docker-compose down -v
rm database/daite.db
docker-compose up

# Access agent shell
docker-compose exec agent /bin/bash

# Access frontend shell
docker-compose exec frontend /bin/sh
```

---

## Architecture Diagram

```
┌─────────────────┐
│   Browser       │
│  (localhost:    │
│    42069)        │
└────────┬────────┘
         │ HTTP
         ▼
┌─────────────────┐
│  Vite Dev       │
│  Server         │
│  (React SPA)    │
└────────┬────────┘
         │ REST API
         │ (localhost:8000)
         ▼
┌─────────────────┐      ┌──────────────┐
│  Claude Agent   │─────>│ SQLite DB    │
│  SDK (Python)   │      │ (daite.db)   │
└────────┬────────┘      └──────────────┘
         │
    ┌────┴────┬────────┬──────────┐
    ▼         ▼        ▼          ▼
┌────────┐ ┌─────┐ ┌────────┐ ┌─────────┐
│Claude  │ │PimEyes│ │Google  │ │ Rate    │
│API     │ │API    │ │Places  │ │ Limiter │
└────────┘ └───────┘ └────────┘ └─────────┘
```

---

## Support

- **Issues**: Report bugs in GitHub Issues
- **Documentation**: See `/specs/001-daite-ai-extension/` for detailed specs
- **Constitution**: Review `.specify/memory/constitution.md` for coding standards

**Happy Hacking! 🚀**
