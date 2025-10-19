# Correct Claude Agent SDK Usage

## ⚠️ CRITICAL DISTINCTION: Two Different Use Cases

### Use Case 1: MCP Tools (for Claude Code CLI)
The `@tool` decorator creates tools that **Claude Code CLI** can call. These are defined in `src/tools/` and bundled into an MCP server.

**Example:** When you use Claude Code and it calls `check_authenticity`, it's using the MCP tool.

### Use Case 2: HTTP API Endpoints (for Vite Frontend)
Your Vite frontend calls **FastAPI HTTP endpoints** defined in `src/api/`. These endpoints use `query()` internally but return JSON via HTTP.

**Example:** Your Vite app calls `POST /api/v1/tools/conversation/suggest` which is a FastAPI route.

### The Architecture:

```
┌─────────────────────────────────────────────────────────────────┐
│                    D-AI-TE Backend System                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Use Case 1: Vite Frontend → HTTP Requests                     │
│  ┌──────────────┐    HTTP POST                                 │
│  │ Vite         │─────────────────┐                            │
│  │ Frontend     │                 │                            │
│  └──────────────┘                 ▼                            │
│                          ┌──────────────────┐                  │
│                          │  FastAPI Routes  │                  │
│                          │   (src/api/)     │                  │
│                          │                  │                  │
│  JSON Response           │  - conversation  │                  │
│  ◄───────────────────────│  - location      │                  │
│  { prompts: [...] }      │  - authenticity  │                  │
│                          └────────┬─────────┘                  │
│                                   │                            │
│                                   │ Uses query()               │
│                                   ▼                            │
│                          ┌─────────────────┐                   │
│                          │  Claude API     │                   │
│                          │  (via SDK)      │                   │
│                          └─────────────────┘                   │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Use Case 2: Claude Code CLI → MCP Tools                       │
│  ┌──────────────┐    MCP Protocol                             │
│  │ Claude Code  │─────────────────┐                            │
│  │ CLI          │                 │                            │
│  └──────────────┘                 ▼                            │
│                          ┌──────────────────┐                  │
│                          │   MCP Server     │                  │
│                          │   (src/agent.py) │                  │
│  MCP Response            │                  │                  │
│  ◄───────────────────────│   Exposes:       │                  │
│  {content: [...]}        │   @tool funcs    │                  │
│                          │   (src/tools/)   │                  │
│                          └────────┬─────────┘                  │
│                                   │                            │
│                                   │ Uses query()               │
│                                   ▼                            │
│                          ┌─────────────────┐                   │
│                          │  Claude API     │                   │
│                          │  (via SDK)      │                   │
│                          └─────────────────┘                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Key insight:** BOTH use `query()` internally, but:
- **MCP Tools** (`src/tools/`) return MCP-formatted responses for Claude Code
- **API Routes** (`src/api/`) return JSON HTTP responses for your Vite frontend
- **Frontend sees NO CHANGE** - still calls HTTP endpoints like before!

## What We Did WRONG

**Incorrect Architecture:**
```python
# src/agents/base.py
class BaseAgent:
    def __init__(self):
        self.client = AsyncAnthropic(api_key=...)  # WRONG!

    async def query_claude(self, prompt):
        response = await self.client.messages.create(  # WRONG!
            model=self.model,
            thinking={"type": "enabled", ...},  # Manual thinking management
            ...
        )
```

**Why it's wrong:**
1. Manually managing `AsyncAnthropic` client
2. Manually handling extended thinking via `thinking` parameter
3. Creating custom "agent" abstraction not part of the SDK
4. Bypassing the SDK's transport and session management

## What We SHOULD Do (Correct)

**Correct Architecture:**
```python
from claude_agent_sdk import query, ClaudeAgentOptions, tool

@tool("suggest_conversation", "...", {...})
async def suggest_conversation_tool(args: dict[str, Any]) -> dict[str, Any]:
    # 1. Get data from database
    conversation, messages = await fetch_data(...)

    # 2. Build prompt for Claude
    prompt = f"""Analyze this conversation and generate suggestions...

    {context}
    """

    # 3. Use query() from SDK (extended thinking automatic!)
    options = ClaudeAgentOptions(
        system_prompt="You are an expert dating coach...",
        model="claude-sonnet-4-5-20250929",  # Extended thinking enabled
        permission_mode="bypassPermissions",
    )

    response_text = ""
    async for message in query(prompt=prompt, options=options):
        if hasattr(message, 'content') and message.content:
            for block in message.content:
                if hasattr(block, 'text'):
                    response_text += block.text

    # 4. Parse response and return
    return {"content": [{" type": "text", "text": result}]}
```

**Why it's correct:**
1. Uses SDK's `query()` function
2. Extended thinking handled automatically by model selection
3. SDK manages transport, sessions, and caching
4. Simpler, cleaner code
5. Follows official SDK patterns

## Key SDK Components

### 1. `@tool` Decorator
```python
@tool(name, description, input_schema)
async def my_tool(args: dict) -> dict:
    return {"content": [{"type": "text", "text": "..."}]}
```
- Creates MCP tools that Claude can call
- Runs in-process in your Python app
- Simple dict input/output

### 2. `query()` Function
```python
async for message in query(prompt=prompt, options=options):
    # Process SystemMessage, AssistantMessage, ResultMessage
    pass
```
- Queries Claude via SDK transport
- Returns async iterator of messages
- Handles extended thinking automatically via model
- **Extended thinking is AUTOMATIC with the right model!**

### 3. `ClaudeAgentOptions`
```python
options = ClaudeAgentOptions(
    model="claude-sonnet-4-5-20250929",  # Extended thinking model
    system_prompt="You are...",
    permission_mode="bypassPermissions",
    cwd="/path/to/workdir",
)
```
- Configures Claude's behavior
- No `enable_extended_thinking` parameter (it's automatic!)
- Controls permissions, working directory, etc.

### 4. `create_sdk_mcp_server()`
```python
mcp_server = create_sdk_mcp_server(
    name="my-server",
    tools=[tool1, tool2, tool3],
)
```
- Bundles tools into MCP server
- Can be used by Claude Code or directly in your app

## Message Types from `query()`

```python
async for message in query(...):
    if isinstance(message, SystemMessage):
        # Initialization: session_id, tools, cwd, etc.
        pass

    elif isinstance(message, AssistantMessage):
        # Claude's response
        for block in message.content:
            if hasattr(block, 'text'):
                response_text += block.text

    elif isinstance(message, ResultMessage):
        # Final result with usage stats
        final_text = message.result
        cost = message.total_cost_usd
        duration = message.duration_ms
```

## Extended Thinking

**How it works:**
- NOT controlled by `ClaudeAgentOptions` parameter
- NOT manually enabled via `thinking={"type": "enabled"}`
- **AUTOMATIC when using extended thinking models like `claude-sonnet-4-5-20250929`**

**Correct approach:**
```python
options = ClaudeAgentOptions(
    model="claude-sonnet-4-5-20250929",  # This model has extended thinking
)

# Extended thinking happens automatically!
async for message in query(prompt=prompt, options=options):
    ...
```

## ClaudeSDKClient vs query()

The SDK provides two ways to interact with Claude:

### 1. `query()` - One-shot queries (what we should use)

**Best for:**
- FastAPI endpoints that process single requests
- MCP tools that execute once per call
- Stateless operations
- Our use case! ✅

```python
# In FastAPI endpoint or MCP tool
async for message in query(prompt=prompt, options=options):
    # Process response
    pass
```

**Why it works for us:**
- Each HTTP request = one Claude query
- Each MCP tool call = one Claude query
- No need for persistent sessions
- Simple and clean

### 2. `ClaudeSDKClient` - Interactive sessions

**Best for:**
- Chat applications with back-and-forth conversation
- REPL-like interfaces
- When you need to send follow-up messages
- Interrupt capabilities

```python
# Interactive chat (NOT our use case)
async with ClaudeSDKClient(options) as client:
    response1 = await client.send_message("Hello")
    response2 = await client.send_message("Tell me more")
    # Persistent session across multiple messages
```

**Why we DON'T need it:**
- Our frontend sends single requests (not interactive chat)
- Each API call is independent
- No back-and-forth conversation state needed
- Simpler with `query()`

### For Your Vite Frontend:

Your frontend continues to work **exactly as before**:

```typescript
// frontend/src/services/agentClient.ts
const response = await fetch('http://localhost:8000/api/v1/tools/conversation/suggest', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    conversation_id: 'conv-001',
    max_suggestions: 5
  })
});

const data = await response.json();
// data.prompts contains the suggestions
```

**Nothing changes for the frontend!** The FastAPI endpoint internally uses `query()` to get Claude's response, then returns it as JSON.

## Refactoring Plan

### For src/api/ (FastAPI endpoints - used by Vite frontend):
1. Replace service/agent calls with `query()` function
2. Keep existing FastAPI route structure
3. Keep existing Pydantic request/response models
4. Frontend code unchanged!

### For src/tools/ (MCP tools - used by Claude Code):
1. Already using `@tool` decorator correctly ✅
2. Replace internal agent calls with `query()` function
3. Keep MCP server configuration

### Cleanup:
1. **Remove `src/agents/` directory** - Not part of SDK architecture
2. **Remove agent initialization from `agent.py`**
3. **Test both API endpoints and MCP tools**

## Benefits of Correct Approach

1. **Simpler code** - No custom agent classes
2. **Official SDK patterns** - Aligned with documentation
3. **Automatic extended thinking** - No manual management
4. **Better performance** - SDK handles caching, sessions
5. **Future-proof** - Updates to SDK benefit us automatically
