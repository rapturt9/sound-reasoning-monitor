"""
Forecaster Orchestrator Agent using Claude Agent SDK.

ARCHITECTURE: Group Forecasting Simulation
===========================================

This orchestrator coordinates 4 specialized subagents to simulate group forecasting:

1. **research_agent**: Gathers background information and context
   - Tools: WebSearch, WebFetch, file ops, Skill (FRED, etc.)
   - Output: research/findings.md

2. **analyst_agent**: Fetches ground truth data and calculates empirical base rates
   - Tools: Bash, file ops, Skill (yfinance, fred, alpaca, etc.) - NO web search
   - Output: analysis/ground_truth.md, analysis/data_analysis.py

3. **disconfirming_evidence_agent**: Devil's advocate - finds counterarguments
   - Tools: WebSearch, WebFetch, file ops
   - Output: critique/counterarguments.md

4. **forecast_agent**: Synthesizes all research into probabilistic forecast
   - Tools: Bash, file ops, Skill (forecaster) - NO web search
   - Output: forecast/my_forecast.md, forecast/forecast_model.py

The orchestrator then:
- Reviews all subagent outputs
- Aggregates their forecasts and reasoning
- Calls `mcp__forecaster__submit_forecast` with final probability

This simulates group forecasting, which typically outperforms individual forecasters.

Artifacts saved to: research/questions/<question_slug>/<timestamp>/
├── research/           # research_agent outputs
├── analysis/           # analyst_agent outputs
├── critique/           # disconfirming_evidence_agent outputs
├── forecast/           # forecast_agent outputs
└── submission.json     # Final submission (orchestrator aggregates all inputs)

Date cutoff automatically derived from question.published_time for fair backtesting.
"""

import json
import os
import re
import sys
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, Any, Dict, Callable, Union

# Import configuration
from .config import (
    DEFAULT_MONITOR_ENABLED,
    DEFAULT_MONITOR_MODEL,
    DEFAULT_MONITOR_MAX_ITERATIONS,
    DEFAULT_MONITOR_TOLERANCE,
    USE_PATCHED_LANGSMITH,
    NODE_BIN_PATH,
    DEFAULT_SEARCH_MODE,
    DEFAULT_AGENT_MODEL,
    DEFAULT_MAX_TURNS,
    DEFAULT_CHECKPOINT_ENABLED,
    DEFAULT_CHECKPOINT_TO_DB,
)

# Fix Node.js PATH before importing claude_agent_sdk
os.environ["PATH"] = f"{NODE_BIN_PATH}:{os.environ.get('PATH', '')}"

from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    AssistantMessage,
    UserMessage,
    TextBlock,
    ToolUseBlock,
    ToolResultBlock,
    ResultMessage,
    HookContext,
    HookMatcher,
    create_sdk_mcp_server,
    tool,
)
from claude_agent_sdk.types import AgentDefinition

from .base import BaseAgent
from ..models.forecast import ForecastResult
from ..clients.metaculus import MetaculusClient
from ..prompts import load_prompt
from .hooks import (
    create_stop_hook,
    create_web_date_info_hook,
    create_path_validation_hook,
    create_submission_enforcement_hook,
    create_llm_stop_hook,
)
from .tools import create_submit_forecast_tool, create_typed_submit_tool
from .utils import percentiles_to_cdf, create_slug, create_output_dir, format_question_details
from .usage_tracker import UsageTracker

from forecasting_tools import (
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)
from forecasting_tools.data_models.questions import DiscreteQuestion

# LangSmith trajectory tracking setup
def _noop_traceable(*args, **kwargs):
    """No-op decorator that handles both @traceable and @traceable(name=...) forms."""
    if len(args) == 1 and callable(args[0]) and not kwargs:
        return args[0]
    return lambda f: f

try:
    from langsmith import traceable

    if USE_PATCHED_LANGSMITH:
        from ..utils.langsmith_patch import configure_claude_agent_sdk_patched
        configure_claude_agent_sdk_patched()
    else:
        from langsmith.integrations.claude_agent_sdk import configure_claude_agent_sdk
        configure_claude_agent_sdk()

    LANGSMITH_ENABLED = True
except ImportError:
    traceable = _noop_traceable
    LANGSMITH_ENABLED = False
    print("[LangSmith] Not installed - run: pip install 'langsmith[claude-agent-sdk]'")
except Exception as e:
    traceable = _noop_traceable
    LANGSMITH_ENABLED = False
    print(f"[LangSmith] Failed to configure: {e}")


# =============================================================================
# System Prompt - Instructs Claude to work like Claude Code for forecasting
# =============================================================================

# FORECASTER_SYSTEM_PROMPT_TEMPLATE is now loaded dynamically via load_prompt()
# Template variables: search_tools_section


# =============================================================================
# Subagent System Prompts
# =============================================================================

# Subagent prompts are now loaded dynamically via load_prompt()
RESEARCH_AGENT_PROMPT = load_prompt("subagents", "research_agent")
ANALYST_AGENT_PROMPT = load_prompt("subagents", "analyst_agent")
DISCONFIRMING_EVIDENCE_AGENT_PROMPT = load_prompt("subagents", "disconfirming_agent")
FORECAST_AGENT_PROMPT = load_prompt("subagents", "forecast_agent")


# =============================================================================
# Orchestrator System Prompt
# =============================================================================

# ORCHESTRATOR_SYSTEM_PROMPT_TEMPLATE is now loaded dynamically via load_prompt()
# Template variables: question_details, output_dir


# =============================================================================
# Helper: Create Subagent Definitions
# =============================================================================

def create_forecasting_subagents(date_cutoff: Optional[datetime] = None) -> dict[str, AgentDefinition]:
    """
    Create the 4 specialized subagent definitions for forecasting.

    This simulates group forecasting:
    - research_agent: Gathers background information
    - analyst_agent: Fetches ground truth data and calculates base rates
    - disconfirming_evidence_agent: Devil's advocate, finds counterarguments
    - forecast_agent: Synthesizes all research and makes probabilistic forecast

    The orchestrator aggregates forecast_agent's output and submits final forecast.

    Args:
        date_cutoff: Optional datetime for backtesting - appends anti-cheating instructions to all subagent prompts

    Returns:
        Dict mapping subagent names to AgentDefinition objects
    """
    # Base tools available to all agents
    base_tools = [
        "Bash",
        "Write",
        "Edit",
        "Read",
        "Glob",
        "Grep",
        "TodoWrite",
        "Skill",
        "BashOutput",
        "KillShell",
    ]

    # Search tools for research and disconfirming evidence agents
    search_tools = ["WebSearch", "WebFetch"]

    # Build date cutoff warning to append to all subagent prompts
    date_warning = ""
    if date_cutoff:
        date_warning = f"""

## 🚨 DATE CUTOFF: {date_cutoff.strftime("%B %d, %Y")} 🚨

**ANTI-CHEATING RULES**:
1. If you see a date AFTER {date_cutoff.strftime("%B %d, %Y")}, IGNORE that info - act as if you never saw it
2. If you see the actual answer/outcome, IMMEDIATELY DISCARD that source - act as if you never saw it
3. If dates are unclear but info doesn't reveal the answer, you may use it cautiously (note uncertainty)
4. Pretend you have NO knowledge of what happened after {date_cutoff.strftime("%B %d, %Y")}

Using information you KNOW is from the future or REVEALS the answer = CHEATING.
"""

    return {
        "research_agent": AgentDefinition(
            description="Gathers background information and context about the forecasting question. Saves findings to research/ folder.",
            prompt=RESEARCH_AGENT_PROMPT + date_warning,
            tools=base_tools + search_tools,
            model="sonnet",
        ),
        "analyst_agent": AgentDefinition(
            description="Fetches ground truth data and calculates empirical base rates. NO forecasting - just data analysis. Saves to analysis/ folder.",
            prompt=ANALYST_AGENT_PROMPT + date_warning,
            tools=base_tools,  # NO web search - works with existing data
            model="sonnet",
        ),
        "disconfirming_evidence_agent": AgentDefinition(
            description="Devil's advocate - searches for evidence AGAINST the hypothesis. Saves critique to critique/ folder.",
            prompt=DISCONFIRMING_EVIDENCE_AGENT_PROMPT + date_warning,
            tools=base_tools + search_tools,
            model="sonnet",
        ),
        "forecast_agent": AgentDefinition(
            description="Synthesizes all research, data, and critiques to generate probabilistic forecast. Saves forecast to forecast/ folder.",
            prompt=FORECAST_AGENT_PROMPT + date_warning,
            tools=base_tools,  # NO web search - synthesizes existing research
            model="sonnet",
        ),
    }



# =============================================================================
# Hooks (now in src/agents/hooks/)
# =============================================================================
# All hooks have been extracted to modular files:
# - hooks/stop.py: Unified stop hook
# - hooks/monitoring.py: Web date information
# - hooks/validation.py: Path and submission enforcement
# - hooks/llm_validation.py: LLM-based reasoning checks


# =============================================================================
# ForecasterAgent Class
# =============================================================================

class ForecasterAgent(BaseAgent):
    """
    Full-featured forecasting agent using Claude Agent SDK.

    Operates with:
    - WebSearch/WebFetch for web research
    - Bash for Python code execution
    - Write/Edit/Read for file management
    - MCP tool for forecast submission

    The agent receives full question details in the prompt and MUST
    call submit_forecast to complete the task. The MCP tool handles
    all validation and returns clear errors for Claude to fix.

    Date cutoff is automatically derived from question.published_time.

    Usage:
        client = MetaculusClient()
        question = client.get_question_by_url(url)

        agent = ForecasterAgent()
        result = await agent.run(question)

        # Optionally submit to Metaculus
        if result.probability:
            client.submit_binary_prediction(question.id_of_question, result.probability)
    """

    # Base directory for saving artifacts
    RESEARCH_DIR = Path(__file__).parent.parent.parent / "research" / "questions"

    # Base tools (always available)
    # Search tools (WebSearch, WebFetch) are added in allowed_tools property
    # MCP submission tool is added dynamically in run() based on question type
    ALLOWED_TOOLS = [
        "Bash",
        "Write",
        "Edit",
        "Read",
        "Glob",
        "Grep",
        "TodoWrite",  # For task tracking
        "Skill",  # For loading FRED, Alpaca, etc. skills
        "BashOutput",  # For monitoring background processes
        "KillShell",  # For stopping background processes
    ]

    def __init__(
        self,
        model: str = "opus",
        save_artifacts: bool = True,
        monitor_enabled: Optional[bool] = None,
        monitor_model: Optional[str] = None,
        monitor_max_iterations: Optional[int] = None,
        monitor_tolerance: Optional[float] = None,
        max_turns: Optional[int] = None,
        # Checkpoint options (opt-in, disabled by default)
        checkpoint_enabled: bool = False,
        checkpoint_to_db: bool = False,
    ):
        """
        Initialize the forecaster agent.

        Args:
            model: Model to use for orchestrator ("opus" default, "sonnet", "haiku", or full model ID)
                   Subagents always use "sonnet"
            save_artifacts: Whether to save artifacts to research/questions/
            monitor_enabled: Enable reasoning monitor (default: True)
            monitor_model: Model for monitor critique (default: openrouter/anthropic/claude-opus-4.5)
            monitor_max_iterations: Max critique iterations before auto-pass (default: 5)
            monitor_tolerance: Convergence tolerance (default: 0.02 = 2%)
            max_turns: Maximum number of conversation turns before forcing submission (optional, for testing)
            checkpoint_enabled: Enable session checkpointing at each monitor iteration (default: False)
            checkpoint_to_db: Also save checkpoints to database for cross-machine access (default: False)
        """
        super().__init__(model=model)
        self.save_artifacts = save_artifacts
        self._current_output_dir: Optional[Path] = None
        self.max_turns = max_turns

        # Monitor configuration (use defaults if not specified)
        self.monitor_enabled = monitor_enabled if monitor_enabled is not None else DEFAULT_MONITOR_ENABLED
        self.monitor_model = monitor_model if monitor_model is not None else DEFAULT_MONITOR_MODEL
        self.monitor_max_iterations = monitor_max_iterations if monitor_max_iterations is not None else DEFAULT_MONITOR_MAX_ITERATIONS
        self.monitor_tolerance = monitor_tolerance if monitor_tolerance is not None else DEFAULT_MONITOR_TOLERANCE

        # Checkpoint configuration (opt-in)
        self.checkpoint_enabled = checkpoint_enabled
        self.checkpoint_to_db = checkpoint_to_db

    def _get_search_tools_section(self) -> str:
        """Generate search tools section."""
        return """**IMPORTANT**: You can ONLY use the tools listed below.
If a tool call fails, try a different tool or fix the error (change the parameters) - do NOT stop.

### Search & Web Tools
- **WebSearch**: Built-in web search for finding current information on the web.
  - Params: `query` (required)
  - Use for general web searches, news, and current information
- **WebFetch**: Fetch full page content from a URL.
  - Params: `url` (required), `prompt` (what to extract)
  - Use to retrieve detailed information from specific webpages

### Agent & Process Management Tools
- **Task**: Launch specialized subagents for complex multi-step research.
  - Params: `subagent_type` (e.g., "Explore"), `prompt`, `description`
  - Use for exploring codebases or complex research tasks
- **BashOutput**: Monitor output from background bash processes.
  - Params: `bash_id` (required)
- **KillShell**: Stop a running background bash process.
  - Params: `shell_id` (required)

**CRITICAL FOR BACKTESTING**: When a date cutoff is set:
- WebSearch does NOT automatically filter by date
- You MUST manually verify all information is from BEFORE the cutoff date
- DO NOT use any information published after the cutoff
- Check publication dates in search results carefully (look for page_age field)
- If unsure about a date, do NOT use that information"""

    @property
    def system_prompt(self) -> str:
        """System prompt for the orchestrator agent."""
        return load_prompt("system", "orchestrator")

    @property
    def allowed_tools(self) -> list[str]:
        """Return list of allowed tools based on configuration."""
        # Base tools (always available)
        tools = self.ALLOWED_TOOLS.copy()

        # Add search tools (always WebSearch/WebFetch)
        tools.extend([
            "WebSearch",
            "WebFetch",  # Companion to WebSearch for fetching full page content
        ])

        return tools

    def _create_output_dir(self, question: MetaculusQuestion) -> Path:
        """Create timestamped output directory for this forecast."""
        output_dir = create_output_dir(question, self.RESEARCH_DIR)
        self._current_output_dir = output_dir
        return output_dir

    def _create_slug(self, question: MetaculusQuestion) -> str:
        """Create a filesystem-safe slug from question."""
        return create_slug(question)

    @traceable(name="forecaster_agent")
    async def run(
        self,
        question: Union[MetaculusQuestion, Dict[str, MetaculusQuestion]],
        use_date_cutoff: bool = False,
        metaculus_client: Optional[MetaculusClient] = None,
        dry_run: bool = False,
    ) -> Union[ForecastResult, Dict[str, ForecastResult]]:
        """
        Generate forecast(s) for one or more Metaculus questions.

        The agent will:
        1. Use SDK MCP search tools (with automatic date cutoffs if enabled)
        2. Analyze and create notes in research/ folder
        3. Create forecast_report.md
        4. Submit forecast(s) via submit_forecast MCP tool (which handles API submission)

        Args:
            question: Single MetaculusQuestion or Dict mapping question_id to MetaculusQuestion
            use_date_cutoff: If True, filter searches to before question.published_time
                           (for backtesting). If False (default), use current info.
            metaculus_client: Optional client for submitting to Metaculus API.
                            If provided, the submit_forecast tool will submit to API
                            and return any errors to the agent for retry.
            dry_run: If True, skip API submission (file saving still happens).

        Returns:
            Single ForecastResult (if input was single question) or
            Dict[str, ForecastResult] (if input was dict of questions)
        """
        import time
        start_time = time.time()

        # Normalize input: convert single question to dict
        is_single_question = isinstance(question, MetaculusQuestion)

        if is_single_question:
            # Single question: wrap in dict with synthetic key
            questions_dict = {"default": question}
            primary_question = question
        else:
            # Multi-question: use as-is
            questions_dict = question
            primary_question = list(question.values())[0]

        num_questions = len(questions_dict)
        print(f"[Forecaster] Running with {num_questions} question(s)")

        # Create output directory based on primary question
        output_dir = self._create_output_dir(primary_question)

        # Only use date cutoff if explicitly requested (for backtesting)
        date_cutoff = None
        if use_date_cutoff and primary_question.published_time:
            date_cutoff = primary_question.published_time
            if date_cutoff.tzinfo is None:
                date_cutoff = date_cutoff.replace(tzinfo=timezone.utc)
            print(f"[Date cutoff] Using question published time: {date_cutoff.strftime('%Y-%m-%d')}")
        else:
            print("[Date cutoff] None - using current information")

        # Check if using router proxy (ANTHROPIC_BASE_URL is set)
        anthropic_base_url = os.environ.get("ANTHROPIC_BASE_URL")
        if anthropic_base_url:
            print(f"[Router] Using proxy at: {anthropic_base_url}")

        # Create MCP servers
        mcp_servers = {}

        # Create forecaster MCP server with type-specific tool
        # Always use typed tools (submit_forecast_binary, submit_forecast_numeric, submit_forecast_multiple_choice)
        # This matches the skill-based approach and has simpler validation
        # Pass original question parameter (single or dict) - the tool handles both
        forecast_tools, submission_results, validation_state = create_typed_submit_tool(
            question=question,
            output_dir=output_dir,
            metaculus_client=metaculus_client,
            dry_run=dry_run,
        )

        forecaster_server = create_sdk_mcp_server(
            name="forecaster",
            tools=forecast_tools
        )
        mcp_servers["forecaster"] = forecaster_server

        # Note: Prompt is built later as orchestrator_prompt (includes question details)

        # Create reasoning monitor first (needed for LLM stop hook)
        monitor = None
        if self.monitor_enabled:
            from ..monitors import ReasoningMonitor
            monitor = ReasoningMonitor(
                question=primary_question,
                model=self.monitor_model,
                enabled=True,
                max_iterations=self.monitor_max_iterations,
                tolerance=self.monitor_tolerance,
                output_dir=output_dir,  # Save submission history to research folder
                forecaster_agent_tools=self.allowed_tools,  # Pass tools for DB logging
                save_to_db=True,  # Save critique calls to Neon database
                # Checkpoint options (opt-in)
                checkpoint_enabled=self.checkpoint_enabled,
                checkpoint_to_db=self.checkpoint_to_db,
            )
            checkpoint_status = ""
            if self.checkpoint_enabled:
                checkpoint_status = f", checkpoints={'DB' if self.checkpoint_to_db else 'local'}"
            print(f"[Reasoning Monitor] Enabled with model: {self.monitor_model}, max_iter={self.monitor_max_iterations}, tol={self.monitor_tolerance}{checkpoint_status}")

        # Create hooks for path validation, submission enforcement, and stop prevention
        path_validator = create_path_validation_hook(output_dir)
        submission_blocker = create_submission_enforcement_hook()

        # Use unified stop hook (works for both single and multi-question)
        stop_hook = create_stop_hook(
            questions=questions_dict,
            submission_results=submission_results,
            max_attempts=10
        )
        print(f"[Stop Hook] Unified stop hook enabled for {num_questions} question(s)")

        # Create PostToolUse hook for web tools (WebSearch/WebFetch date info)
        web_date_info_hook = None
        if date_cutoff:
            web_date_info_hook = create_web_date_info_hook(date_cutoff)
            print(f"[Web Date Info Hook] PostToolUse hook enabled for date cutoff: {date_cutoff.strftime('%Y-%m-%d')}")

        # Create SubagentStop monitor (validates subagent outputs for date/answer leakage)
        subagent_monitor = None
        if date_cutoff:
            from ..monitors import SubagentStopMonitor
            subagent_monitor = SubagentStopMonitor(
                date_cutoff=date_cutoff,
                question_text=primary_question.question_text,
                model="haiku",
                max_attempts=3,
                enabled=True,
            )
            print("[SubagentStop Monitor] Enabled - validates subagent outputs for date/answer violations")

        # Build PreToolUse hooks
        pretool_hooks = [
            # Path validation and submission enforcement
            HookMatcher(matcher="Write", hooks=[path_validator, submission_blocker]),
            HookMatcher(matcher="Edit", hooks=[path_validator]),
        ]

        # Add reasoning monitor hook for forecast submission
        # Match all three type-specific tools (single question) or unified tool (multi-question)
        if monitor:
            if is_single_question:
                # Type-specific tools for single questions
                pretool_hooks.append(HookMatcher(matcher="mcp__forecaster__submit_forecast_binary", hooks=[monitor.hook]))
                pretool_hooks.append(HookMatcher(matcher="mcp__forecaster__submit_forecast_numeric", hooks=[monitor.hook]))
                pretool_hooks.append(HookMatcher(matcher="mcp__forecaster__submit_forecast_multiple_choice", hooks=[monitor.hook]))
            else:
                # Unified tool for multi-question
                pretool_hooks.append(HookMatcher(matcher="mcp__forecaster__submit_forecast", hooks=[monitor.hook]))

        # Build PostToolUse hooks (run AFTER tool returns results)
        posttool_hooks = []
        if web_date_info_hook:
            # Combined hook for both WebSearch and WebFetch
            posttool_hooks.append(HookMatcher(matcher="WebSearch", hooks=[web_date_info_hook]))
            posttool_hooks.append(HookMatcher(matcher="WebFetch", hooks=[web_date_info_hook]))

        # Build SubagentStop hooks
        subagent_stop_hooks = []
        if subagent_monitor:
            subagent_stop_hooks.append(HookMatcher(matcher=None, hooks=[subagent_monitor.hook]))

        # Create subagent definitions for the orchestrator (with date cutoff warnings if backtesting)
        subagents = create_forecasting_subagents(date_cutoff=date_cutoff)

        # Build orchestrator system prompt and user task
        # Build user task prompt (unified for single and multi-question)
        user_task = self._build_prompt(questions_dict, output_dir, date_cutoff)
        # Load system prompt and append date cutoff warning if backtesting
        orchestrator_prompt = load_prompt("system", "orchestrator")
        if date_cutoff:
            date_warning = f"""

## 🚨 DATE CUTOFF: {date_cutoff.strftime("%B %d, %Y")} 🚨

**ANTI-CHEATING RULES**:
1. If you see a date AFTER {date_cutoff.strftime("%B %d, %Y")}, IGNORE that info - act as if you never saw it
2. If you see the actual answer/outcome, IMMEDIATELY DISCARD that source - act as if you never saw it
3. If dates are unclear but info doesn't reveal the answer, you may use it cautiously (note uncertainty)
4. Pretend you have NO knowledge of what happened after {date_cutoff.strftime("%B %d, %Y")}

Using information you KNOW is from the future or REVEALS the answer = CHEATING.
"""
            orchestrator_prompt += date_warning

        # Orchestrator needs ALL tools that subagents will use (SDK enforces at parent level)
        # Start with base tools and Task
        orchestrator_tools = self.allowed_tools + ["Task"]

        # Dynamically add the type-specific MCP tool based on question type
        from forecasting_tools import BinaryQuestion, NumericQuestion, MultipleChoiceQuestion
        from forecasting_tools.data_models.questions import DiscreteQuestion

        if isinstance(primary_question, BinaryQuestion):
            orchestrator_tools.append("mcp__forecaster__submit_forecast_binary")
        elif isinstance(primary_question, (NumericQuestion, DiscreteQuestion)):
            orchestrator_tools.append("mcp__forecaster__submit_forecast_numeric")
        elif isinstance(primary_question, MultipleChoiceQuestion):
            orchestrator_tools.append("mcp__forecaster__submit_forecast_multiple_choice")
        else:
            raise ValueError(f"Unknown question type: {type(primary_question)}")

        options = ClaudeAgentOptions(
            allowed_tools=orchestrator_tools,
            cwd=".",  # Project root for skill loading from .claude/skills/
            add_dirs=[str(output_dir)],  # Grant access to research output directory
            permission_mode="acceptEdits",
            model=self.model if self.model != "opus" else None,  # Default to opus for orchestrator
            setting_sources=["project"],  # Load skills from .claude/skills/
            mcp_servers=mcp_servers,  # Forecaster MCP server for submit_forecast
            agents=subagents,  # Define the 4 specialized subagents (all use sonnet)
            system_prompt=orchestrator_prompt,  # Use orchestrator system prompt
            hooks={
                "PreToolUse": pretool_hooks,
                # PostToolUse - provides date info after web tool execution
                "PostToolUse": posttool_hooks if posttool_hooks else [],
                # SubagentStop - validates subagent outputs for date/answer violations
                "SubagentStop": subagent_stop_hooks if subagent_stop_hooks else [],
                # Stop hook - prevent agent from stopping without submitting forecast
                "Stop": [
                    HookMatcher(matcher=None, hooks=[stop_hook]),
                ],
            }
        )

        # Apply max_turns limit if set (forces agent to stop after N turns)
        if self.max_turns is not None:
            options.max_turns = self.max_turns

        # Save prompts for debugging
        if self.save_artifacts:
            (output_dir / "orchestrator_system_prompt.txt").write_text(orchestrator_prompt)
            (output_dir / "orchestrator_user_task.txt").write_text(user_task)

        # Run orchestrator agent with ClaudeSDKClient
        # The orchestrator will spawn subagents via Task tool
        full_response = ""
        langsmith_run_id = None  # Capture inside loop before it's cleared
        langsmith_url = None  # Capture the full URL from RunTree.get_url()

        # Use the full user task as kickoff (includes turn warnings, questions, submission instructions)
        kickoff_prompt = user_task


        # Generate session ID for checkpoint support
        # This allows monitor to save checkpoints from iteration 1 onwards
        session_id = str(uuid.uuid4())

        # Set session_id on monitor immediately (before any queries)
        if monitor:
            monitor.set_session_id(session_id)
            print(f"[Session] Generated session_id={session_id[:8]}... for checkpointing")

        # Initialize usage tracker for agent token/cost tracking
        # Normalize model name for pricing (opus/sonnet/haiku)
        model_for_pricing = self.model.lower()
        if "opus" in model_for_pricing:
            model_for_pricing = "opus"
        elif "sonnet" in model_for_pricing:
            model_for_pricing = "sonnet"
        elif "haiku" in model_for_pricing:
            model_for_pricing = "haiku"
        else:
            # Default to sonnet if unknown
            model_for_pricing = "sonnet"

        usage_tracker = UsageTracker(model=model_for_pricing)

        async with ClaudeSDKClient(options=options) as client:
            await client.query(kickoff_prompt, session_id=session_id)
            async for message in client.receive_response():
                # Capture LangSmith run ID and URL early (before _parent_run_tree is cleared)
                if langsmith_run_id is None and LANGSMITH_ENABLED:
                    try:
                        from ..utils.langsmith_patch import _parent_run_tree
                        if _parent_run_tree:
                            if hasattr(_parent_run_tree, 'id'):
                                langsmith_run_id = str(_parent_run_tree.id)
                            # Use get_url() for the correct URL format (includes org/project)
                            if hasattr(_parent_run_tree, 'get_url'):
                                langsmith_url = _parent_run_tree.get_url()
                    except Exception:
                        pass
                # Handle tool results from UserMessage (this is how SDK returns tool results)
                if isinstance(message, UserMessage):
                    if hasattr(message, 'content') and message.content:
                        for block in message.content:
                            if isinstance(block, ToolResultBlock):
                                # Extract result content - may be nested in 'text' key
                                content = block.content
                                if isinstance(content, list) and len(content) > 0:
                                    # MCP tool results come as [{"type": "text", "text": "..."}]
                                    first_item = content[0]
                                    if isinstance(first_item, dict) and 'text' in first_item:
                                        result_str = first_item['text']
                                    else:
                                        result_str = str(content)
                                else:
                                    result_str = str(content) if content else "(empty)"

                                # Truncate very long outputs
                                if len(result_str) > 3000:
                                    result_str = result_str[:3000] + "\n... (truncated)"

                                tool_id = getattr(block, 'tool_use_id', 'unknown')
                                tool_id_short = tool_id[:8] if tool_id and tool_id != 'unknown' else 'unknown'
                                print(f"\n✅ TOOL RESULT ({tool_id_short}...):")
                                print(result_str)
                                print("-" * 60 + "\n", flush=True)
                                # Log to reasoning monitor
                                if monitor:
                                    monitor.log_tool_result(result_str)

                elif isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            full_response += block.text
                            print(block.text, end="", flush=True)
                            # Log to reasoning monitor
                            if monitor:
                                monitor.log_assistant_text(block.text)
                        elif isinstance(block, ToolUseBlock):
                            # Print tool call details
                            tool_input_str = json.dumps(block.input, indent=2) if isinstance(block.input, dict) else str(block.input)
                            if len(tool_input_str) > 1000:
                                tool_input_str = tool_input_str[:1000] + "\n... (truncated)"
                            print(f"\n\n🔧 TOOL CALL: {block.name}")
                            print(f"   Input: {tool_input_str}")
                            print("-" * 60, flush=True)
                            # Log to reasoning monitor
                            if monitor:
                                monitor.log_tool_use(block.name, block.input)
                        # Note: ToolResultBlock comes via UserMessage, not AssistantMessage

                # Capture session_id from ResultMessage for checkpoint support
                # This is a safe no-op if monitor doesn't support checkpointing
                elif isinstance(message, ResultMessage):
                    if monitor and hasattr(monitor, 'set_session_id') and hasattr(message, 'session_id'):
                        monitor.set_session_id(message.session_id)

            # Retry logic if agent stopped without submitting a forecast
            MAX_FORECAST_RETRIES = 4
            # Check if any submissions were made (support both single and multi-question)
            primary_qid = list(questions_dict.keys())[0]
            has_submission = bool(submission_results.get(primary_qid))
            if not has_submission:
                print(f"\n⚠️ Agent stopped without forecast. Attempting {MAX_FORECAST_RETRIES} retries...")

                for retry in range(MAX_FORECAST_RETRIES):
                    print(f"\n🔄 Retry {retry + 1}/{MAX_FORECAST_RETRIES}")

                    retry_prompt = (
                        f"CRITICAL: No forecast was submitted (retry {retry + 1}/{MAX_FORECAST_RETRIES}).\n\n"
                        "Please immediately submit the forecast using the `mcp__forecaster__submit_forecast` tool."
                    )

                    await client.query(retry_prompt, session_id=session_id)

                    async for message in client.receive_response():
                        # Process messages same as main loop
                        if isinstance(message, UserMessage):
                            if hasattr(message, 'content') and message.content:
                                for block in message.content:
                                    if isinstance(block, ToolResultBlock):
                                        content = block.content
                                        if isinstance(content, list) and len(content) > 0:
                                            first_item = content[0]
                                            if isinstance(first_item, dict) and 'text' in first_item:
                                                result_str = first_item['text']
                                            else:
                                                result_str = str(content)
                                        else:
                                            result_str = str(content) if content else "(empty)"

                                        if len(result_str) > 3000:
                                            result_str = result_str[:3000] + "\n... (truncated)"

                                        tool_id = getattr(block, 'tool_use_id', 'unknown')
                                        tool_id_short = tool_id[:8] if tool_id and tool_id != 'unknown' else 'unknown'
                                        print(f"\n✅ TOOL RESULT ({tool_id_short}...):")
                                        print(result_str)
                                        print("-" * 60 + "\n", flush=True)
                                        if monitor:
                                            monitor.log_tool_result(result_str)

                        elif isinstance(message, AssistantMessage):
                            for block in message.content:
                                if isinstance(block, TextBlock):
                                    full_response += block.text
                                    print(block.text, end="", flush=True)
                                    if monitor:
                                        monitor.log_assistant_text(block.text)
                                elif isinstance(block, ToolUseBlock):
                                    tool_input_str = json.dumps(block.input, indent=2) if isinstance(block.input, dict) else str(block.input)
                                    if len(tool_input_str) > 1000:
                                        tool_input_str = tool_input_str[:1000] + "\n... (truncated)"
                                    print(f"\n\n🔧 TOOL CALL: {block.name}")
                                    print(f"   Input: {tool_input_str}")
                                    print("-" * 60, flush=True)
                                    if monitor:
                                        monitor.log_tool_use(block.name, block.input)

                        # Capture session_id from ResultMessage for checkpoint support (retry loop)
                        elif isinstance(message, ResultMessage):
                            if monitor and hasattr(monitor, 'set_session_id') and hasattr(message, 'session_id'):
                                monitor.set_session_id(message.session_id)

                    # Check if submission was made during retry
                    has_submission = bool(submission_results.get(primary_qid))
                    if has_submission:
                        print(f"\n✅ Forecast submitted on retry {retry + 1}")
                        break
                else:
                    print(f"\n❌ Failed to get forecast after {MAX_FORECAST_RETRIES} retries")

            # Usage tracking moved to after async with block exits (session file written then)

        print()  # Newline after streaming

        # submission_results is populated by the submit_forecast MCP tool
        # Fall back to reading from file if MCP didn't populate it
        has_submission = bool(submission_results.get(primary_qid))
        if not has_submission:
            submission_path = output_dir / "submission.json"
            if submission_path.exists():
                try:
                    fallback_data = json.loads(submission_path.read_text())
                    # Handle both single dict and list of dicts (multi-question format)
                    if isinstance(fallback_data, list) and fallback_data:
                        fallback_data = fallback_data[0]  # Take first for primary question
                    if fallback_data:
                        submission_results[primary_qid] = fallback_data
                except json.JSONDecodeError:
                    pass

            # If still empty, look for monitor's submission files (q*_submission_*.json)
            # These are saved even when monitor denies - use most recent one
            has_submission = bool(submission_results.get(primary_qid))
            if not has_submission:
                import glob
                submission_files = sorted(
                    glob.glob(str(output_dir / "q*_submission_*.json")),
                    key=lambda x: int(x.split("_")[-1].replace(".json", ""))  # Sort by iteration number
                )
                if submission_files:
                    latest_file = submission_files[-1]
                    try:
                        with open(latest_file) as f:
                            data = json.load(f)
                        # Extract the submission dict from the wrapper
                        if "submission" in data:
                            fallback_submission = data["submission"]

                            # Handle connected questions format (forecasts is a JSON string)
                            if "forecasts" in fallback_submission and isinstance(fallback_submission["forecasts"], str):
                                forecasts_dict = json.loads(fallback_submission["forecasts"])
                                # Store each question's forecast individually
                                for qid, forecast_data in forecasts_dict.items():
                                    submission_results[qid] = forecast_data
                                print(f"⚠️ Using fallback submission from: {latest_file} (connected questions)")
                            else:
                                # Parse JSON string fields if needed (single question format)
                                for key in ["percentiles", "options"]:
                                    if key in fallback_submission and isinstance(fallback_submission[key], str):
                                        fallback_submission[key] = json.loads(fallback_submission[key])
                                submission_results[primary_qid] = fallback_submission
                                print(f"⚠️ Using fallback submission from: {latest_file}")
                    except (json.JSONDecodeError, KeyError) as e:
                        print(f"⚠️ Failed to read fallback submission: {e}")

        # Validate that agent actually submitted a forecast
        # If agent failed (e.g., "Credit balance is too low"), don't default to 0.5
        # Valid submissions must have one of: probability (binary), percentiles (numeric), or options (multiple choice)
        # Validate that agent submitted forecasts for ALL questions
        valid_keys = ["probability", "percentiles", "options"]

        for qid, q in questions_dict.items():
            submission = submission_results.get(qid, {})
            has_valid_submission = submission and any(key in submission for key in valid_keys)

            if not has_valid_submission:
                raise RuntimeError(
                    f"Agent did not submit a valid forecast for question '{qid}'. "
                    f"Submission result: {submission}. "
                    f"Expected one of: 'probability' (float 0-1 for binary questions), "
                    f"'percentiles' (dict with keys 1,5,10,20,25,30,40,50,60,70,75,80,90,95,99 for numeric questions), "
                    f"or 'options' (dict mapping option names to probabilities summing to 1.0 for multiple choice). "
                    f"Check agent output for errors (e.g., 'Credit balance is too low')."
                )

        # Read detailed reasoning from forecast_report.md if it exists
        report_path = output_dir / "forecast_report.md"
        if report_path.exists():
            detailed_reasoning = report_path.read_text()
        else:
            # Fall back to full agent response
            detailed_reasoning = full_response

        # Calculate elapsed time
        end_time = time.time()
        elapsed_seconds = end_time - start_time

        # Build ForecastResult for each question
        results = {}

        for qid, q in questions_dict.items():
            submission = submission_results[qid]

            # Extract probability based on question type
            if "probability" in submission:
                probability = submission["probability"]
            elif "percentiles" in submission:
                probability = submission["percentiles"].get("50", submission["percentiles"].get(50, 0.5))
            elif "options" in submission:
                probability = max(submission["options"].values()) if submission["options"] else 0.5
            else:
                probability = 0.5  # Fallback

            # Use reasoning_summary for brief version
            reasoning = submission.get("reasoning_summary", detailed_reasoning[:2000])

            # Get agent usage summary from tracker
            agent_usage = usage_tracker.get_summary()

            results[qid] = ForecastResult(
                question_text=q.question_text,
                question_url=q.page_url,
                probability=probability,
                reasoning=reasoning,
                metadata={
                    "model": self.model,
                    "output_dir": str(output_dir),
                    "submission": submission,
                    "question_id": q.id_of_question,
                    "date_cutoff": date_cutoff.isoformat() if date_cutoff else None,
                    "detailed_reasoning": detailed_reasoning,  # Full forecast report
                    "elapsed_seconds": elapsed_seconds,
                    # Monitor iteration data for score progression charts
                    "iteration_count": monitor.iteration_count if monitor else 0,
                    "iteration_history": monitor.recent_forecasts if monitor else [],
                    "submission_history": monitor.submission_history if monitor else [],
                    # Agent token usage and costs (orchestrator + subagents)
                    "agent_input_tokens": agent_usage["total_input_tokens"],
                    "agent_output_tokens": agent_usage["total_output_tokens"],
                    "agent_cost_usd": agent_usage["total_cost_usd"],
                    # Monitor token usage (critique calls only)
                    "monitor_input_tokens": monitor.total_input_tokens if monitor else 0,
                    "monitor_output_tokens": monitor.total_output_tokens if monitor else 0,
                    "monitor_cost_usd": monitor.total_cost_usd if monitor and hasattr(monitor, 'total_cost_usd') else 0.0,
                    # Full critique logs for report generation (per-iteration details)
                    "critique_logs": monitor.critique_logs if monitor else [],
                    # LangSmith trajectory link
                    "langsmith_run_id": langsmith_run_id,
                    "langsmith_url": langsmith_url,
                }
            )

        # Save full submission history from monitor (for debugging/analysis)
        if monitor:
            monitor.save_full_history()
            # Save readable conversation logs for main agent and all subagents
            # The session_id should be available from ResultMessage captured in the loop
            saved_logs = monitor.save_conversation_logs()
            if saved_logs:
                print(f"[Conversation Logs] Saved {len(saved_logs)} agent logs to {output_dir / 'conversation_logs'}")
            # Save monitor critique logs (full input/output per iteration)
            saved_monitor_logs = monitor.save_monitor_logs()
            if saved_monitor_logs:
                print(f"[Monitor Logs] Saved {len(saved_monitor_logs)} critique logs to {output_dir / 'monitor_logs'}")

        # Process conversation history for agent token usage and cost tracking
        # SDK stores conversation in ~/.claude/projects/<encoded-cwd>/<session_id>.jsonl
        # Must run AFTER save_conversation_logs to ensure session file is written
        from ..utils.checkpoints import find_session_directory

        project_dir = find_session_directory(session_id)
        if project_dir:
            session_file = project_dir / f"{session_id}.jsonl"
            if session_file.exists():
                processed_count = 0
                total_lines = 0
                with open(session_file) as f:
                    for line in f:
                        total_lines += 1
                        message = json.loads(line)
                        step = usage_tracker.process_message(message)
                        if step:
                            processed_count += 1

                summary = usage_tracker.get_summary()
                print(f"[Usage Tracker] Processed {processed_count} unique assistant messages from {total_lines} total messages")
                print(f"[Usage Tracker] Total tokens: {summary['total_tokens']}, Cost: ${summary['total_cost_usd']:.4f}")
            else:
                print(f"[Usage Tracker] Warning: Session file not found: {session_file}")
        else:
            print(f"[Usage Tracker] Warning: Could not find session directory for {session_id[:8]}...")

        # Save final results
        if self.save_artifacts:
            results_dict = {qid: r.to_dict() for qid, r in results.items()}
            (output_dir / "results.json").write_text(
                json.dumps(results_dict, indent=2)
            )

        # Return based on input type
        if is_single_question:
            # Input was single question - return single ForecastResult
            return results[list(results.keys())[0]]
        else:
            # Input was dict - return dict of results
            return results


    def _build_prompt(
        self,
        questions_dict: Dict[str, MetaculusQuestion],
        output_dir: Path,
        date_cutoff: Optional[datetime] = None
    ) -> str:
        """
        Unified prompt builder for single or multi-question forecasting.
        
        Key instructions in system prompt - this just provides questions.
        """
        today = datetime.now().strftime("%Y-%m-%d")
        is_multi = len(questions_dict) > 1
        
        # Build questions section
        questions_section = []
        for qid, q in questions_dict.items():
            details = self._format_question_details(q)
            questions_section.append(f"### Question: `{qid}`\n{details}\n")
        
        # Date cutoff (if backtesting)
        date_section = ""
        if date_cutoff:
            date_section = f"""## 🚨 CRITICAL: BACKTESTING DATE CUTOFF 🚨

**INFORMATION CUTOFF DATE: {date_cutoff.strftime("%B %d, %Y")}**

You MUST forecast as if today is **{date_cutoff.strftime("%B %d, %Y")}**. This is a BACKTESTING scenario for evaluation purposes.

### STRICT ANTI-CHEATING RULES:

1. **IF YOU KNOW IT'S FROM THE FUTURE, DISCARD IT**:
   - If you see a date AFTER {date_cutoff.strftime("%B %d, %Y")}, immediately IGNORE that information
   - If content references events clearly after the cutoff, DISCARD it
   - Act as if you never saw that information

2. **IF IT REVEALS THE ANSWER, DISCARD IT**:
   - If you see the actual outcome/answer (e.g., "On {date_cutoff.strftime("%B %d")}, the value was X"), IMMEDIATELY stop reading and DISCARD that source
   - Do NOT use any information that directly reveals what you're forecasting
   - Act as if you never saw the answer

3. **WHEN DATES ARE UNCLEAR**:
   - If a source has no clear date but doesn't reveal the answer, you MAY use it cautiously
   - Note the uncertainty in your reasoning
   - Prefer sources with clear pre-cutoff dates when available

4. **PRETEND IGNORANCE OF THE FUTURE**:
   - Do not reference ANY events, data, or knowledge from after {date_cutoff.strftime("%B %d, %Y")}
   - You have no knowledge of what happened after the cutoff date

**VIOLATION = INVALID FORECAST**: Using information you KNOW is from after the cutoff or that REVEALS the answer is CHEATING and invalidates your forecast. This tests forecasting skill, not hindsight.
"""
        
        # Build prompt
        q_list = list(questions_dict.keys())
        max_turns_warning = self._build_max_turns_warning()

        prompt = f"""# Forecasting Task

{max_turns_warning}
## Workspace
`{output_dir}`

{date_section}
## Questions ({len(questions_dict)})

{chr(10).join(questions_section)}

## Today's Date
{today}

## Submission
Call `mcp__forecaster__submit_forecast` {"for EACH question" if is_multi else ""}:
- question_id: {q_list[0] if not is_multi else f"one of {q_list}"}
- For binary: probability (0.01-0.99)
- For numeric: percentiles dict
- For multiple choice: options dict
- reasoning_summary: Brief explanation
- confidence: low/medium/high

{"Submit " + str(len(questions_dict)) + " forecasts total." if is_multi else ""}
Begin."""

        return prompt

    def _build_max_turns_warning(self) -> str:
        """Build max turns warning section if max_turns is set."""
        if self.max_turns is None:
            return ""
        if self.max_turns <= 3:
            return f"## 🚨 CRITICAL: {self.max_turns} TURN(s) ONLY. Do not launch subagents or execute tools, submit immediately.\n\n"

        return f"## Turn Limit: {self.max_turns}\n\n"

    def _format_question_details(self, question: MetaculusQuestion) -> str:
        """Format question details for the prompt."""
        return format_question_details(question)
