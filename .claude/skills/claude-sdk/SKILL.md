---
name: claude-sdk
description: Claude Python Agent SDK patterns for building AI agents with tools. Use when creating agents, defining MCP tools, or working with ClaudeSDKClient.
---

# Claude Python Agent SDK

## Installation

```bash
pip install claude-agent-sdk
```

## Core Patterns

### One-off Tasks with `query()`

```python
from claude_agent_sdk import query

async for message in query("Analyze this code", options=options):
    print(message)
```

### Persistent Conversations with `ClaudeSDKClient`

```python
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

options = ClaudeAgentOptions(
    allowed_tools=["Read", "Write", "Edit", "Bash", "Glob", "Grep"],
    system_prompt="You are a helpful assistant.",
    cwd="/path/to/workspace",
)

async with ClaudeSDKClient(options=options) as client:
    await client.query("Initial prompt")
    async for message in client.receive_response():
        process(message)  # Claude maintains context
```

## Defining Custom Tools

```python
from claude_agent_sdk import tool, create_sdk_mcp_server

@tool("search_news", "Search for news articles", {
    "query": str,
    "max_results": int,
})
async def search_news(args: dict) -> dict:
    results = await fetch_news(args["query"], args["max_results"])
    return {"content": [{"type": "text", "text": json.dumps(results)}]}

# Group tools into an MCP server
server = create_sdk_mcp_server("news-tools", tools=[search_news])
```

## Key Options (`ClaudeAgentOptions`)

| Option | Description |
|--------|-------------|
| `allowed_tools` | List of tools the agent can use |
| `disallowed_tools` | Tools to explicitly block |
| `system_prompt` | Custom system prompt (or use presets) |
| `permission_mode` | `"acceptEdits"`, `"plan"`, or `"bypassPermissions"` |
| `cwd` | Working directory for file operations |
| `env` | Environment variables to pass |
| `mcp_servers` | List of MCP servers to connect |
| `hooks` | Event interceptors for tool calls |
| `can_use_tool` | Custom permission handler function |

## Hooks

```python
from claude_agent_sdk import ClaudeAgentOptions

def pre_tool_hook(tool_name: str, tool_input: dict) -> dict | None:
    """Called before each tool execution. Return None to proceed, or dict to block."""
    if tool_name == "Write" and "/secrets" in tool_input.get("path", ""):
        return {"error": "Cannot write to secrets directory"}
    return None

def post_tool_hook(tool_name: str, tool_input: dict, result: dict) -> None:
    """Called after each tool execution."""
    print(f"Tool {tool_name} completed")

options = ClaudeAgentOptions(
    hooks={
        "PreToolUse": pre_tool_hook,
        "PostToolUse": post_tool_hook,
    }
)
```

## Message Types

- `TextMessage` - Text output from Claude
- `ToolUseMessage` - Tool invocation
- `ToolResultMessage` - Tool execution result
- `ResultMessage` - Final response (conversation turn complete)
