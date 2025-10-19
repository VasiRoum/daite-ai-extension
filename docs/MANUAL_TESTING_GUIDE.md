# D-AI-TE Manual Testing Guide

**Version:** 1.0
**Last Updated:** 2025-10-18
**Prerequisites:** Python 3.11+, uv, bun, API keys

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [Backend Setup](#backend-setup)
3. [Frontend Setup](#frontend-setup)
4. [Testing Workflows](#testing-workflows)
5. [Development Commands](#development-commands)
6. [Troubleshooting](#troubleshooting)
7. [API Testing](#api-testing)

---

## Quick Start

**Two Terminal Setup:**

```bash
# Terminal 1 - Backend
cd daite-agent
make setup && make run

# Terminal 2 - Frontend
cd frontend
bun install && bun run dev
```

**Access:**
- Frontend: http://localhost:42069
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## Backend Setup

### Step 1: Navigate to Backend Directory

```bash
cd /path/to/SPEC_DAITE/daite-agent
```

### Step 2: Configure Environment Variables

Create `.env` file with your API keys:

```bash
cat > .env << 'EOF'
# Required API Keys
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
PIMEYES_API_KEY=pim_your-actual-key-here
GOOGLE_PLACES_API_KEY=AIza-your-actual-key-here

# Database Configuration
DATABASE_PATH=./database/daite.db

# Rate Limiting
RATE_LIMIT_PER_HOUR=10

# Data Retention
DATA_RETENTION_DAYS=30

# Agent Configuration
AGENT_HOST=0.0.0.0
AGENT_PORT=8000

# Development Mode
DEBUG=true
LOG_LEVEL=INFO
EOF
```

**Then edit with your real keys:**

```bash
nano .env
# OR
code .env
# OR
vim .env
```

### Step 3: Install Dependencies

```bash
# Using make (recommended)
make setup

# OR using uv directly
uv sync --all-extras
```

**Expected output:**
```
Resolved 81 packages in 5ms
Installed 56 packages in 139ms
✓ daite-agent installed successfully
```

### Step 4: Start Backend Server

```bash
# With hot-reload (recommended for development)
make run

# OR using uv directly
uv run uvicorn src.agent:app --reload --host 0.0.0.0 --port 8000

# Production mode (no hot-reload)
make run-prod
```

**Expected output:**
```
INFO:     Will watch for changes in these directories: ['/path/to/daite-agent']
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [12345] using WatchFiles
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### Step 5: Verify Backend is Running

**Test 1: Health Check**
```bash
curl http://localhost:8000/health
# Expected: {"status":"healthy"}
```

**Test 2: API Documentation**
- Visit: http://localhost:8000/docs
- Should see Swagger UI with endpoints:
  - `/api/v1/tools/authenticity/check`
  - `/api/v1/tools/location/suggest`
  - `/api/v1/tools/conversation/suggest`

**Test 3: Check Logs**
```bash
# Logs should show:
# - Database initialization
# - Service startup
# - No errors
```

---

## Frontend Setup

### Step 1: Navigate to Frontend Directory

**Open a NEW terminal** (keep backend running in first terminal)

```bash
cd /path/to/SPEC_DAITE/frontend
```

### Step 2: Configure Frontend Environment

Create `.env` file:

```bash
cat > .env << 'EOF'
VITE_AGENT_API_URL=http://localhost:8000/api/v1
EOF
```

**Optional environment variables:**
```bash
# Add to .env if needed
VITE_DEBUG=true
VITE_LOG_LEVEL=debug
```

### Step 3: Install Dependencies

```bash
# Using bun (recommended)
bun install

# OR using npm
npm install

# OR using pnpm
pnpm install
```

**Expected output:**
```
bun install v1.x.x
+ react@18.2.0
+ react-dom@18.2.0
+ react-router-dom@6.20.0
[... more packages ...]

✓ Installed 123 packages in 2.3s
```

### Step 4: Start Frontend Dev Server

```bash
# Using bun
bun run dev

# OR using npm
npm run dev
```

**Expected output:**
```
  VITE v5.x.x  ready in 234 ms

  ➜  Local:   http://localhost:42069/
  ➜  Network: use --host to expose
  ➜  press h + enter to show help
```

### Step 5: Verify Frontend is Running

**Test 1: Load Application**
- Visit: http://localhost:42069
- Should see: D-AI-TE chat interface
- No console errors in browser DevTools

**Test 2: Check API Connection**
- Open browser DevTools (F12)
- Go to Network tab
- Interact with app
- Should see successful requests to `localhost:8000`

---

## Testing Workflows

### Manual Feature Testing

#### 1. Authenticity Tool (Tick ✓)

**Test Steps:**
1. Open http://localhost:42069
2. Click the **"✨ AI"** button
3. Select **"Tick - Verify Authenticity"**
4. Enter test data:
   - Profile ID: `profile-test-001`
   - Conversation ID: `conv-test-001`
5. Click submit

**Expected Result:**
- Loading indicator appears
- Results modal shows:
  - Confidence score (0-100)
  - Tier classification (insufficient_data / some_concerns / high_confidence_concerns)
  - Photo analysis details
  - Conversation pattern flags
  - Profile consistency score
  - Explanation text

**Backend Logs to Check:**
```
INFO: Authenticity check request received
INFO: Fetching profile profile-test-001
INFO: Analyzing conversation patterns
INFO: Photo verification with PimEyes
INFO: Calculating confidence score
INFO: Request completed in XXXms
```

#### 2. Location Tool (📍)

**Test Steps:**
1. Click **"✨ AI"** button
2. Select **"Location - Find Date Spots"**
3. Allow browser location permission (or it will fail)
4. Wait for suggestions

**Expected Result:**
- Browser prompts for location permission
- Loading indicator
- Results show 3-5 venue suggestions with:
  - Place name
  - Address
  - Distance in meters
  - Price level (0-4 $)
  - Rating (0-5 stars)
  - Open/closed status
  - Relevance score
  - Explanation
  - Photo (if available)

**Permission Denied Test:**
- Deny location permission
- Should show error: "Location permission denied. Please enable location access..."

#### 3. Conversation Tool (💬)

**Test Steps:**
1. Click **"✨ AI"** button
2. Select **"Chat - Get Conversation Ideas"**
3. Enter conversation ID: `conv-test-001`

**Expected Result:**
- 3-5 conversation prompts
- Each prompt has:
  - Prompt text
  - Relevance score
  - Prompt type (question / observation / transition / icebreaker)
  - Context explanation
  - Suggested stage
- Conversation stage indicator (initial / mid / stalled / transition)

### Rate Limiting Test

**Test Steps:**
1. Make 10+ requests to same tool rapidly
2. 11th request should fail

**Expected Result:**
- First 10 requests: ✅ Success
- 11th request: ❌ Error 429
- Error message: "You have exceeded the limit of 10 [tool] per hour"
- Response includes:
  - `rate_limit.limit`: 10
  - `rate_limit.remaining`: 0
  - `rate_limit.reset_at`: ISO timestamp

### Error Handling Test

**Test Invalid Data:**

```bash
# Test with curl
curl -X POST http://localhost:8000/api/v1/tools/authenticity/check \
  -H "Content-Type: application/json" \
  -d '{
    "profile_id": "",
    "conversation_id": "invalid!!!",
    "requested_by_user_id": "test"
  }'
```

**Expected Result:**
- HTTP 400 Bad Request
- Error details explaining validation failure

---

## Development Commands

### Backend Commands (in `daite-agent/` directory)

```bash
# Setup & Installation
make setup              # Install all dependencies (dev + prod)
make install            # Install production dependencies only
make dev                # Install with dev dependencies

# Running
make run                # Start dev server with hot-reload
make run-prod           # Start production server (no reload)

# Testing
make test               # Run all tests with coverage
make test-unit          # Run unit tests only
make test-integration   # Run integration tests only
make coverage           # Generate HTML coverage report

# Code Quality
make lint               # Run all linters (ruff + mypy)
make lint-fix           # Auto-fix linting issues
make format             # Format code with ruff
make format-check       # Check formatting (no changes)
make type-check         # Run mypy type checking

# Package Management
make add PKG=httpx      # Add new dependency
make add-dev PKG=pytest # Add new dev dependency
make lock               # Update uv.lock
make sync               # Sync with uv.lock
make upgrade            # Upgrade all dependencies

# Cleanup
make clean              # Remove generated files and caches

# Docker
make docker-build       # Build Docker image
make docker-up          # Start with Docker Compose
make docker-up-d        # Start in background
make docker-down        # Stop containers
make docker-logs        # View logs
make docker-shell       # Open shell in container

# Help
make help               # Show all available commands
```

### Frontend Commands (in `frontend/` directory)

```bash
# Development
bun run dev             # Start dev server (hot-reload)
bun run build           # Build for production
bun run preview         # Preview production build

# Testing
bun run test            # Run unit tests
bun run test:watch      # Run tests in watch mode
bun run test:coverage   # Generate coverage report
bun run test:e2e        # Run E2E tests with Playwright
bun run test:e2e:ui     # Run E2E tests with UI

# Code Quality
bun run lint            # Lint TypeScript
bun run format          # Format with Prettier
bun run type-check      # TypeScript type checking
```

### Direct uv Commands (Backend)

```bash
# Package management
uv add package-name             # Add dependency
uv add --dev pytest            # Add dev dependency
uv remove package-name         # Remove dependency
uv lock                        # Update lockfile
uv lock --upgrade              # Upgrade all packages
uv lock --upgrade-package httpx # Upgrade specific package
uv sync                        # Install from lockfile
uv sync --frozen               # Strict lockfile mode (CI)

# Running commands
uv run python script.py        # Run Python script
uv run pytest                  # Run tests
uv run uvicorn src.agent:app   # Run server

# Environment info
uv pip list                    # List installed packages
uv pip show package-name       # Show package details
uv python list                 # List available Python versions
```

---

## Troubleshooting

### Backend Issues

#### Port 8000 Already in Use

**Problem:** `Error: [Errno 48] Address already in use`

**Solution:**
```bash
# Find process using port 8000
lsof -ti:8000

# Kill the process
lsof -ti:8000 | xargs kill -9

# OR use a different port
uv run uvicorn src.agent:app --reload --port 8001
```

#### Missing API Keys

**Problem:** `KeyError: 'ANTHROPIC_API_KEY'` or API calls fail

**Solution:**
```bash
# Check .env file exists
ls -la daite-agent/.env

# Verify keys are set
cat daite-agent/.env | grep API_KEY

# Keys should NOT be empty
# Should see: ANTHROPIC_API_KEY=sk-ant-actual-key-here
```

#### Database Errors

**Problem:** `sqlite3.OperationalError` or table not found

**Solution:**
```bash
# Delete and recreate database
cd daite-agent
rm -f database/daite.db
mkdir -p database

# Restart server (will auto-create DB)
make run
```

#### Import Errors

**Problem:** `ModuleNotFoundError: No module named 'xxx'`

**Solution:**
```bash
# Reinstall dependencies
cd daite-agent
rm -rf .venv
make setup
```

#### Permission Denied

**Problem:** Can't create database or write files

**Solution:**
```bash
# Fix directory permissions
chmod -R 755 daite-agent/database
mkdir -p daite-agent/database
```

### Frontend Issues

#### Port 42069 Already in Use

**Problem:** `Port 42069 is in use`

**Solution:**
```bash
# Kill process on port 42069
lsof -ti:42069 | xargs kill -9

# OR run on different port
bun run dev -- --port 5174
```

#### Can't Connect to Backend

**Problem:** Network errors, CORS errors, or 404s

**Solution 1: Check backend is running**
```bash
curl http://localhost:8000/health
# Should return: {"status":"healthy"}
```

**Solution 2: Check .env file**
```bash
cat frontend/.env
# Should have: VITE_AGENT_API_URL=http://localhost:8000/api/v1
```

**Solution 3: Check browser console**
- Open DevTools (F12)
- Look for CORS errors
- Look for network errors
- Verify request URL is correct

**Solution 4: Restart both servers**
```bash
# Kill both servers (Ctrl+C)
# Then restart in order:

# Terminal 1
cd daite-agent && make run

# Terminal 2 (wait for backend to start)
cd frontend && bun run dev
```

#### Module Not Found

**Problem:** `Cannot find module 'react'` or similar

**Solution:**
```bash
# Reinstall node modules
cd frontend
rm -rf node_modules
bun install
```

#### TypeScript Errors

**Problem:** Build fails with type errors

**Solution:**
```bash
# Check types without building
bun run type-check

# Clear TypeScript cache
rm -rf frontend/node_modules/.cache
```

### Common Error Messages

#### "Rate limit exceeded"

**Cause:** Made too many requests (>10 per hour per tool)

**Solution:** Wait for rate limit to reset (check `reset_at` timestamp)

#### "Harmful content detected"

**Cause:** Content moderation flagged conversation

**Solution:** Check conversation messages for flagged keywords

#### "Profile not found"

**Cause:** Profile ID doesn't exist in database

**Solution:** Use valid profile ID or create test data

#### "Location permission denied"

**Cause:** Browser blocked location access

**Solution:**
1. Click lock icon in address bar
2. Set Location permission to "Allow"
3. Refresh page
4. Try again

### Performance Issues

#### Backend Slow Response

**Check:**
```bash
# Look at processing_time_ms in API responses
# Should be:
# - Authenticity: < 5 seconds
# - Location: < 10 seconds
# - Conversation: < 3 seconds

# Check logs for slow operations
tail -f logs/app.log | grep "Slow"
```

#### Frontend Slow Loading

**Check:**
```bash
# Check bundle size
bun run build
# Look at dist/ size

# Check network in DevTools
# Look for large assets or slow API calls
```

---

## API Testing

### Using curl

#### Health Check
```bash
curl http://localhost:8000/health
```

#### Authenticity Check
```bash
curl -X POST http://localhost:8000/api/v1/tools/authenticity/check \
  -H "Content-Type: application/json" \
  -d '{
    "profile_id": "profile-001",
    "conversation_id": "conv-001",
    "requested_by_user_id": "user-001"
  }'
```

#### Location Suggestions
```bash
curl -X POST http://localhost:8000/api/v1/tools/location/suggest \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "conv-001",
    "user_lat": 40.7128,
    "user_lon": -74.0060,
    "radius_meters": 5000,
    "requested_by_user_id": "user-001"
  }'
```

#### Conversation Suggestions
```bash
curl -X POST http://localhost:8000/api/v1/tools/conversation/suggest \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "conv-001",
    "requested_by_user_id": "user-001",
    "max_suggestions": 5
  }'
```

### Using Swagger UI

1. Open http://localhost:8000/docs
2. Click on any endpoint
3. Click "Try it out"
4. Fill in request body
5. Click "Execute"
6. View response

**Benefits:**
- Visual interface
- Automatic request validation
- Copy curl command
- See all response codes

### Using Python Requests

```python
import requests

# Base URL
BASE_URL = "http://localhost:8000/api/v1"

# Authenticity check
response = requests.post(
    f"{BASE_URL}/tools/authenticity/check",
    json={
        "profile_id": "profile-001",
        "conversation_id": "conv-001",
        "requested_by_user_id": "user-001"
    }
)

print(response.json())
```

---

## Testing Checklist

### Pre-Testing Setup
- [ ] Backend `.env` configured with valid API keys
- [ ] Frontend `.env` configured
- [ ] Backend dependencies installed (`make setup`)
- [ ] Frontend dependencies installed (`bun install`)
- [ ] Database directory created
- [ ] Ports 8000 and 42069 available

### Backend Health
- [ ] Health endpoint returns 200
- [ ] Swagger UI loads at `/docs`
- [ ] No errors in terminal logs
- [ ] Database file created at `daite-agent/database/daite.db`

### Frontend Health
- [ ] App loads at localhost:42069
- [ ] No console errors in browser
- [ ] AI button visible and clickable
- [ ] Modal opens when clicking AI button

### Feature Testing
- [ ] Authenticity tool works and returns results
- [ ] Location tool requests permission
- [ ] Location tool returns venue suggestions
- [ ] Conversation tool returns prompts
- [ ] All tools show loading states
- [ ] All tools show errors gracefully
- [ ] Rate limiting works (11th request fails)
- [ ] Error messages are user-friendly

### Code Quality (Optional)
- [ ] Backend tests pass (`make test`)
- [ ] Backend linting passes (`make lint`)
- [ ] Frontend tests pass (`bun run test`)
- [ ] Frontend linting passes (`bun run lint`)
- [ ] Type checking passes (`bun run type-check`)

---

## Quick Reference Card

### Two-Terminal Setup
```bash
# Terminal 1 (Backend)
cd daite-agent && make run

# Terminal 2 (Frontend)
cd frontend && bun run dev
```

### Access Points
- App: http://localhost:42069
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

### Stop Servers
- Press `Ctrl+C` in each terminal

### Common Issues
1. Port in use → `lsof -ti:8000 | xargs kill -9`
2. Missing deps → `make setup` or `bun install`
3. API keys → Check `.env` files
4. Database → Delete and restart server

---

## Additional Resources

- **Project README**: `../README.md`
- **API Documentation**: http://localhost:8000/docs
- **Specification**: `../specs/001-daite-ai-extension/spec.md`
- **Task Tracking**: `../specs/001-daite-ai-extension/tasks.md`
- **Architecture**: `../docs/architecture.md` (if exists)

---

**Last Updated:** 2025-10-18
**Maintained By:** D-AI-TE Team
**Questions?** Check README.md or open an issue
