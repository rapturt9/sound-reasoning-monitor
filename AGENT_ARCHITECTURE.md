# Agent Architecture Visualization

Complete overview of the forecasting agent system implementation.

## Table of Contents

1. [System Overview](#system-overview)
2. [Agent Hierarchy](#agent-hierarchy)
3. [Prompts](#prompts)
4. [Tools & Capabilities](#tools--capabilities)
5. [MCP Servers](#mcp-servers)
6. [Skills](#skills)
7. [Hooks System](#hooks-system)
8. [Monitor System](#monitor-system)
9. [Workflow](#workflow)
10. [Configuration](#configuration)

---

## System Overview

The forecasting system uses a **multi-agent orchestration pattern** built on Claude Agent SDK:

```
┌─────────────────────────────────────────────────────────────┐
│                    ForecasterAgent                           │
│  (Orchestrator - coordinates 4 specialized subagents)       │
│                                                              │
│  • Model: sonnet/opus/haiku (configurable)                  │
│  • Search Mode: websearch | mcp                             │
│  • Monitor: ReasoningMonitor (optional)                      │
│  • Hooks: Path validation, submission enforcement, etc.    │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ spawns via Task tool
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│ Research     │   │ Reasoning    │   │ Disconfirming│
│ Agent        │   │ Agent        │   │ Evidence     │
│              │   │              │   │ Agent        │
│ • WebSearch  │   │ • Read       │   │ • WebSearch  │
│ • WebFetch   │   │ • Write      │   │ • WebFetch   │
│ • MCP Search │   │ • Bash       │   │ • MCP Search │
│ • Write      │   │ • Analysis   │   │ • Write      │
└──────────────┘   └──────────────┘   └──────────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            │
                            ▼
                    ┌──────────────┐
                    │ Forecast     │
                    │ Agent        │
                    │              │
                    │ • Read       │
                    │ • Synthesize │
                    │ • Submit     │
                    └──────────────┘
```

---

## Agent Hierarchy

### 1. ForecasterAgent (Orchestrator)

**Location**: `src/agents/forecaster.py:1572`

**Role**: Main orchestrator that coordinates 4 specialized subagents. Does NOT do research/analysis itself - delegates to subagents.

**Key Features**:
- Uses `Task` tool to spawn subagents
- Manages MCP servers (search, forecaster)
- Applies hooks for validation and enforcement
- Integrates with ReasoningMonitor (optional)
- Handles date cutoffs for backtesting

**Configuration**:
```python
ForecasterAgent(
    model="sonnet",                    # or "opus", "haiku"
    save_artifacts=True,
    monitor_enabled=True,              # Enable reasoning monitor
    monitor_model="claude-opus-4-5",   # Monitor's critique model
    monitor_max_iterations=5,          # Max critique iterations
    monitor_tolerance=0.02,            # Convergence tolerance (2%)
    search_mode="websearch",           # or "mcp"
    max_turns=None,
)
```

### 2. Research Agent

**Location**: `src/agents/forecaster.py:274` (prompt), `491` (definition)

**Role**: Gathers comprehensive information about the forecasting question.

**Tools**:
- `WebSearch` / `WebFetch` (websearch mode)
- `mcp__search__asknews_search` (MCP mode)
- `mcp__search__perplexity_search` (MCP mode)
- `mcp__search__exa_search` (MCP mode)
- `Read`, `Write`, `Bash`, `Grep`, `Glob`, `TodoWrite`

**Output**: Saves findings to `research/` folder:
- `research/findings.md` - Main findings
- `research/sources.md` - Sources with dates
- `research/data/` - Raw data files

**Strategy**:
1. Base rates first (historical frequencies)
2. Current context (recent developments)
3. Expert opinions
4. Multiple sources (3+ parallel searches)

### 3. Reasoning Agent

**Location**: `src/agents/forecaster.py:304` (prompt), `518` (definition)

**Role**: Analyzes research findings and applies superforecasting methodology.

**Tools**:
- `Read`, `Write`, `Bash`, `Grep`, `Glob`, `TodoWrite`
- NO search tools (reads from research/)

**Output**: Saves analysis to `analysis/` folder:
- `analysis/reasoning.md` - Main reasoning
- `analysis/scenarios.md` - Scenario analysis
- `analysis/calculations.py` - Quantitative code

**Methodology**:
1. Read ALL research files
2. Base rate analysis (reference classes)
3. Scenario analysis (what leads to each outcome)
4. Evidence integration (how evidence shifts probability)
5. Calibration check (avoid overconfidence)

### 4. Disconfirming Evidence Agent

**Location**: `src/agents/forecaster.py:338` (prompt), `524` (definition)

**Role**: Devil's advocate - searches for evidence AGAINST the hypothesis.

**Tools**:
- `WebSearch` / `WebFetch` (websearch mode)
- `mcp__search__*` (MCP mode)
- `Read`, `Write`, `TodoWrite`

**Output**: Saves critique to `critique/` folder:
- `critique/counterarguments.md` - Evidence against
- `critique/blind_spots.md` - What was missed
- `critique/alternative_scenarios.md` - Other possibilities

**Strategy**:
1. Read research and analysis
2. Identify key claims/assumptions
3. Search for CONTRADICTING evidence (parallel searches)
4. Find blind spots (what wasn't searched)
5. Alternative explanations

### 5. Forecast Agent

**Location**: `src/agents/forecaster.py:379` (prompt), `530` (definition)

**Role**: Synthesizes everything and submits the final prediction.

**Tools**:
- `Read`, `Write`, `Grep`, `Glob`
- `mcp__forecaster__submit_forecast` (REQUIRED)

**Output**: Saves report to `forecast/` folder:
- `forecast/final_report.md` - Synthesis
- Calls `submit_forecast` tool

**Process**:
1. Read ALL inputs (research/, analysis/, critique/) in parallel
2. Synthesize (integrate all evidence)
3. Adjust if critique found valid issues
4. Final estimate with confidence level
5. **Submit** via `mcp__forecaster__submit_forecast`

---

## Prompts

### Orchestrator System Prompt

**Location**: `src/agents/forecaster.py:420`

**Key Instructions**:
- Coordinate 4 subagents (don't do work yourself)
- ALWAYS spawn 3+ subagents in parallel
- Phase 1: `research_agent` + `disconfirming_evidence_agent` (parallel)
- Phase 2: `reasoning_agent` (reads Phase 1 outputs)
- Phase 3: `forecast_agent` (synthesizes everything)
- Task is INCOMPLETE until `forecast_agent` calls `submit_forecast`

### Research Agent Prompt

**Location**: `src/agents/forecaster.py:274`

**Key Instructions**:
- Gather comprehensive information
- ALWAYS call 3+ tools in parallel
- Document ALL sources with dates
- Save to `research/` folder
- Focus: base rates, current context, expert opinions

### Reasoning Agent Prompt

**Location**: `src/agents/forecaster.py:304`

**Key Instructions**:
- Read ALL files in `research/` folder
- Apply superforecasting methodology
- Use Bash for quantitative analysis
- Document reasoning chain clearly
- Propose probability with confidence level

### Disconfirming Evidence Agent Prompt

**Location**: `src/agents/forecaster.py:338`

**Key Instructions**:
- CHALLENGE the hypothesis
- Search for evidence AGAINST (not confirming)
- ALWAYS call 3+ search tools in parallel
- Be skeptical and contrarian
- Focus on finding reasons the estimate might be WRONG

### Forecast Agent Prompt

**Location**: `src/agents/forecaster.py:379`

**Key Instructions**:
- Synthesize ALL inputs (research, analysis, critique)
- Read 3+ files in parallel
- Consider BOTH main analysis AND counterarguments
- Adjust probability if critique found valid issues
- **MUST call `submit_forecast`** - task incomplete without it

### Main Forecaster System Prompt

**Location**: `src/agents/forecaster.py:115`

**Key Sections**:
1. **CRITICAL**: Must submit forecast (task incomplete until `submit_forecast` called)
2. **Workspace**: `research/`, `analysis/` folders
3. **Available Tools**: Search tools (mode-dependent), file tools, submission tool
4. **Forecasting Workflow**: Research → Analysis → Reasoning → Report & Submit
5. **Superforecasting Principles**: Calibration, base rates, scenario analysis, etc.
6. **Question Types**: Binary, Numeric/Discrete, Multiple Choice (with specific submission formats)

---

## Tools & Capabilities

### Base Tools (Always Available)

**Location**: `src/agents/forecaster.py:1606`

```python
ALLOWED_TOOLS = [
    "Bash",                          # Python code execution
    "Write",                         # Create files
    "Edit",                          # Edit files
    "Read",                          # Read files
    "Glob",                          # File pattern matching
    "Grep",                          # Text search in files
    "TodoWrite",                     # Task tracking
    "Skill",                         # Load API docs (FRED, Alpaca, etc.)
    "Task",                          # Launch subagents
    "BashOutput",                    # Monitor background processes
    "KillShell",                     # Stop background processes
    "mcp__forecaster__submit_forecast",  # Submit forecast (REQUIRED)
]
```

### Search Tools (Mode-Dependent)

#### WebSearch Mode

**Location**: `src/agents/forecaster.py:1670`

- `WebSearch`: Built-in web search
- `WebFetch`: Fetch full page content
- Date cutoff: Manual verification required (no automatic filtering)

#### MCP Mode

**Location**: `src/agents/forecaster.py:1697`

- `mcp__search__asknews_search`: News search (AskNews API)
- `mcp__search__perplexity_search`: AI web research (Perplexity API)
- `mcp__search__exa_search`: Semantic search (Exa AI)
- Date cutoff: Automatic filtering (built into MCP tools)

### File Tools

- **Read**: Read file contents
- **Write**: Create new files (validated to workspace only)
- **Edit**: Modify existing files
- **Glob**: Find files by pattern
- **Grep**: Search text in files

### Code Execution

- **Bash**: Run Python code for analysis
- **BashOutput**: Monitor background processes
- **KillShell**: Stop background processes

### Submission Tool

- **mcp__forecaster__submit_forecast**: Submit final forecast
  - Binary: `probability` (0.01-0.99)
  - Numeric/Discrete: `percentiles` (15 required: "1", "5", ..., "99")
  - Multiple Choice: `options` (dict mapping option names to probabilities)
  - Common: `reasoning_summary`, `confidence` ("low"|"medium"|"high")

---

## MCP Servers

### 1. Search Server

**Location**: `src/tools/search.py:654`

**Purpose**: Provides search tools with automatic date cutoff support for backtesting.

**Tools**:
1. **asknews_search** (`src/tools/search.py:238`)
   - API: AskNews SDK
   - Date filtering: `end_timestamp` parameter
   - Max range: 160 days
   - Returns: News articles with summaries

2. **perplexity_search** (`src/tools/search.py:365`)
   - API: Perplexity Search API
   - Date filtering: `last_updated_before_filter` parameter
   - Returns: Web search results with snippets

3. **exa_search** (`src/tools/search.py:503`)
   - API: Exa AI
   - Date filtering: `end_published_date` parameter
   - Returns: Semantic search results with highlights

**Configuration**:
```python
search_server = create_search_server(
    date_cutoff=date_cutoff,  # Optional datetime for backtesting
    output_dir=output_dir      # Save search results to files
)
```

### 2. Forecaster Server

**Location**: `src/agents/forecaster.py:543`

**Purpose**: Provides forecast submission tool with validation.

**Tools**:
1. **submit_forecast** (`src/agents/forecaster.py:714`)
   - Validates question type (binary/numeric/multiple choice)
   - Validates parameters (probability, percentiles, or options)
   - Saves to `submission.json`
   - Optionally submits to Metaculus API
   - Returns clear errors for agent to fix

**Question Type Handling**:
- **Binary**: Requires `probability` (0.01-0.99)
- **Numeric/Discrete**: Requires `percentiles` (15 levels, strictly increasing)
- **Multiple Choice**: Requires `options` (probabilities sum to 1.0, each 0.001-0.999)

**Validation Features**:
- Parameter type checking
- Range validation
- Strictly increasing percentiles
- Probability sum validation
- Auto-conversion of string values to floats
- Clear error messages for retry

---

## Skills

**Location**: `.claude/skills/`

Skills are API documentation loaded via the `Skill` tool. Available skills:

1. **fred** - US economic data (rates, inflation, GDP)
   - API Key: `FRED_API_KEY`
   
2. **alpaca** - Stock OHLCV data
   - API Key: `ALPACA_API_KEY`
   
3. **yfinance** - Stock/index prices
   - No API key needed
   
4. **bls** - Employment, CPI data
   - API Key: `BLS_API_KEY`
   
5. **eia** - Energy prices
   - API Key: `EIA_API_KEY`
   
6. **worldbank** - Global economic data
   - No API key needed
   
7. **eurostat** - EU data
   - No API key needed

**Usage Pattern**:
1. Call `Skill(skill="fred")` to load API documentation
2. Write Python code using the API
3. Run code with `Bash` tool

---

## Hooks System

Hooks intercept tool calls and agent events to enforce policies and validate behavior.

### Hook Types

1. **PreToolUse**: Called before each tool execution
2. **Stop**: Called when agent tries to stop

### Hook Implementations

#### 1. Tool Validation Hook

**Location**: `src/agents/forecaster.py:1474`

**Purpose**: Validates that tools are allowed and have required parameters.

**Matcher**: `None` (catches ALL tools)

**Validation**:
- Checks tool name is in `allowed_tools` list
- Checks required parameters are provided
- Returns clear error messages listing available tools

#### 2. Path Validation Hook

**Location**: `src/agents/forecaster.py:1291`

**Purpose**: Ensures all file writes stay within the workspace directory.

**Matcher**: `Write`, `Edit`, `NotebookEdit`

**Validation**:
- Resolves file path
- Checks if path is within `allowed_dir`
- Blocks writes outside workspace
- Returns clear error with allowed directory

#### 3. Submission Enforcement Hook

**Location**: `src/agents/forecaster.py:1360`

**Purpose**: Blocks direct writes to `submission.json` - forces use of `submit_forecast` tool.

**Matcher**: `Write`

**Validation**:
- Checks if file path contains `submission.json`
- Blocks direct writes
- Instructs to use `submit_forecast` tool instead

#### 4. WebFetch Date Cutoff Hook

**Location**: `src/agents/forecaster.py:1155`

**Purpose**: Validates WebFetch URLs are from before the date cutoff (for backtesting).

**Matcher**: `WebFetch`

**Validation**:
- Makes HEAD request with `If-Modified-Since` header
- Checks `Last-Modified` header
- Blocks if modified after cutoff
- Allows with warning if no `Last-Modified` header

#### 5. Stop Without Forecast Hook

**Location**: `src/agents/forecaster.py:1398`

**Purpose**: Prevents agent from stopping without submitting a forecast.

**Matcher**: `None` (catches all Stop events)

**Validation**:
- Checks if `submission_result` contains valid forecast
- Blocks stop if no forecast submitted
- Includes validation error context if available
- Max attempts: 10 (prevents infinite loop)

#### 6. Reasoning Monitor Hook

**Location**: `src/monitors/reasoning_monitor.py:655`

**Purpose**: Critiques reasoning before forecast submission and enforces convergence.

**Matcher**: `mcp__forecaster__submit_forecast`

**Features**:
- Logs trajectory (assistant text, tool calls, results)
- Calls LLM to critique reasoning quality
- Checks convergence (last 2 forecasts within tolerance)
- Approves when converged or max iterations reached
- Denies with feedback if not converged

**Convergence Logic**:
- Binary: Probability within tolerance (absolute)
- Multiple Choice: Each option within tolerance (absolute)
- Numeric/Discrete: Each percentile within tolerance (relative)

---

## Monitor System

### ReasoningMonitor

**Location**: `src/monitors/reasoning_monitor.py:344`

**Purpose**: Provides trajectory logging and reasoning critique before forecast submission.

**Features**:
1. **Trajectory Logging**
   - Captures assistant text blocks
   - Logs tool use (name + truncated input)
   - Logs tool results (truncated)
   - Automatic truncation to fit token limits

2. **Critique Function**
   - Calls LLM (Claude SDK or OpenRouter/LiteLLM)
   - Reviews reasoning quality
   - Checks: base rates, evidence balance, logical consistency, calibration
   - Returns actionable feedback

3. **Convergence Checking**
   - Tracks submission history
   - Compares last 2 submissions
   - Approves when within tolerance
   - Max iterations: 5 (configurable)

4. **Database Logging**
   - Saves each critique call to Neon database
   - Includes: question, trajectory, forecast, critique, tokens, timing

**Configuration**:
```python
monitor = ReasoningMonitor(
    question=question,
    model="claude-opus-4-5",      # or "openrouter/..."
    enabled=True,
    max_iterations=5,
    tolerance=0.02,               # 2% convergence
    max_tokens=200_000,
    output_dir=output_dir,        # Save submission history
    forecaster_agent_tools=tools,  # For DB logging
    save_to_db=True,
)
```

**Hook Integration**:
```python
HookMatcher(
    matcher="mcp__forecaster__submit_forecast",
    hooks=[monitor.hook]
)
```

**Trajectory Format**:
```
[0] ASSISTANT: I'll research this question...
[1] TOOL_USE (WebSearch): {"query": "..."}
[2] TOOL_RESULT: ...
[3] ASSISTANT: Based on the research...
```

---

## Workflow

### Complete Agent Execution Flow

```
1. ForecasterAgent.run() called
   ├─ Create output directory
   ├─ Set date cutoff (if backtesting)
   ├─ Create MCP servers (search, forecaster)
   ├─ Create hooks (validation, path, submission, stop, monitor)
   ├─ Create subagent definitions
   ├─ Build orchestrator prompt
   └─ Initialize ClaudeSDKClient

2. Orchestrator receives kickoff prompt
   └─ Spawns subagents via Task tool

3. Phase 1: Parallel Research
   ├─ research_agent: Gathers information
   │  └─ Saves to research/
   └─ disconfirming_evidence_agent: Finds counterarguments
      └─ Saves to critique/

4. Phase 2: Analysis
   └─ reasoning_agent: Analyzes research
      ├─ Reads research/ and critique/
      └─ Saves to analysis/

5. Phase 3: Synthesis & Submission
   └─ forecast_agent: Synthesizes everything
      ├─ Reads research/, analysis/, critique/
      ├─ Creates forecast/final_report.md
      └─ Calls mcp__forecaster__submit_forecast
         ├─ Monitor hook critiques (if enabled)
         ├─ Validates submission
         ├─ Saves to submission.json
         └─ Optionally submits to Metaculus API

6. Agent completes
   └─ Returns ForecastResult
```

### Subagent Workflow

Each subagent follows this pattern:

```
1. Receive task via Task tool
2. Read relevant files (if needed)
3. Execute research/analysis (parallel tool calls)
4. Write outputs to designated folder
5. Complete (orchestrator continues)
```

### Submission Workflow

```
1. Agent calls mcp__forecaster__submit_forecast
   ├─ PreToolUse hook triggered
   │  └─ Monitor hook (if enabled)
   │     ├─ Check convergence
   │     ├─ If not converged: critique and deny
   │     └─ If converged: approve
   │
   ├─ Tool validation hook
   │  └─ Check tool allowed, params valid
   │
   └─ submit_forecast tool executes
      ├─ Validate question type
      ├─ Validate parameters
      ├─ Save to submission.json
      ├─ Submit to Metaculus (if client provided)
      └─ Return result (or error for retry)
```

---

## Configuration

### ForecasterAgent Configuration

**Constructor Parameters**:
```python
ForecasterAgent(
    model="sonnet",                    # Claude model
    save_artifacts=True,               # Save outputs to files
    monitor_enabled=True,               # Enable reasoning monitor
    monitor_model="claude-opus-4-5",   # Monitor's critique model
    monitor_max_iterations=5,          # Max critique iterations
    monitor_tolerance=0.02,            # Convergence tolerance
    computer_use_enabled=False,        # Browser/desktop automation
    search_mode="websearch",           # "websearch" | "mcp"
    max_turns=None,                    # Max conversation turns
)
```

### Run Method Parameters

```python
await agent.run(
    question=question,                 # MetaculusQuestion object
    use_date_cutoff=False,            # Enable backtesting date cutoff
    metaculus_client=None,            # Optional: submit to API
    dry_run=False,                     # Skip API submission
)
```

### Environment Variables

**Search APIs**:
- `ASKNEWS_CLIENT_ID`, `ASKNEWS_SECRET` - AskNews
- `PERPLEXITY_API_KEY` - Perplexity
- `EXA_API_KEY` - Exa AI

**Data APIs**:
- `FRED_API_KEY` - FRED economic data
- `ALPACA_API_KEY` - Alpaca stock data
- `BLS_API_KEY` - Bureau of Labor Statistics
- `EIA_API_KEY` - Energy Information Administration

**Metaculus**:
- `METACULUS_USERNAME` - Metaculus username
- `METACULUS_PASSWORD` - Metaculus password

**OpenRouter** (for monitor):
- `OPENROUTER_API_KEY` - OpenRouter API key

**LangSmith** (optional):
- `LANGCHAIN_API_KEY` - LangSmith API key
- `LANGCHAIN_TRACING_V2=true` - Enable tracing
- `LANGCHAIN_PROJECT` - Project name

---

## Key Design Patterns

### 1. Orchestration Pattern

The orchestrator delegates work to specialized subagents rather than doing it itself. This enables:
- Parallel execution
- Specialized prompts per agent
- Clear separation of concerns

### 2. MCP Server Pattern

Tools are grouped into MCP servers:
- **search**: Search tools with date cutoff
- **forecaster**: Forecast submission with validation

Benefits:
- Automatic date filtering for backtesting
- Centralized validation
- Clear error messages

### 3. Hook-Based Validation

Hooks intercept tool calls to enforce policies:
- Path validation (workspace isolation)
- Tool validation (allowed tools only)
- Submission enforcement (use tool, not direct write)
- Date cutoff (backtesting integrity)

### 4. Monitor Pattern

ReasoningMonitor provides:
- Trajectory logging
- LLM-based critique
- Convergence checking
- Database persistence

### 5. Skill Pattern

Skills load API documentation dynamically:
- Agent calls `Skill(skill="fred")`
- SDK loads `.claude/skills/fred/SKILL.md`
- Agent uses docs to write code
- Code runs via `Bash` tool

---

## File Structure

```
src/agents/
├── __init__.py              # Exports ForecasterAgent
├── base.py                  # BaseAgent abstract class
└── forecaster.py            # Main implementation (2357 lines)
    ├── System prompts       # Lines 115-485
    ├── MCP tools factory    # Lines 543-1473
    ├── Hooks                # Lines 1155-1565
    └── ForecasterAgent      # Lines 1572-2357

src/tools/
└── search.py                # Search MCP server (674 lines)

src/monitors/
├── __init__.py              # Exports ReasoningMonitor
└── reasoning_monitor.py     # Monitor implementation (851 lines)

.claude/skills/
├── fred/
├── alpaca/
├── yfinance/
├── bls/
├── eia/
├── worldbank/
├── eurostat/
└── ... (API documentation)
```

---

## Summary

The agent system is a sophisticated multi-agent orchestration framework for forecasting:

- **5 Agents**: 1 orchestrator + 4 specialized subagents
- **2 MCP Servers**: Search (3 tools) + Forecaster (1 tool)
- **6 Hooks**: Validation, path, submission, date cutoff, stop, monitor
- **7+ Skills**: FRED, Alpaca, yfinance, BLS, EIA, WorldBank, Eurostat
- **1 Monitor**: ReasoningMonitor with trajectory logging and critique

The system emphasizes:
- **Parallelism**: Agents and tools run in parallel
- **Validation**: Multiple layers of hooks ensure correctness
- **Backtesting**: Date cutoffs prevent data leakage
- **Convergence**: Monitor ensures stable forecasts
- **Modularity**: Clear separation of concerns

