"""
Forecaster Agent using Claude Agent SDK.

This agent operates like Claude Code - with full tool access to:
- Research (AskNews, Perplexity via MCP tools with automatic date cutoffs)
- Code execution (Bash for Python)
- File creation (Write, Edit, Read)
- File search (Glob, Grep)

The agent MUST call `submit_forecast` at the end to complete the task.
The MCP tool handles all validation and returns errors for Claude to fix.

Artifacts are saved to research/questions/<question_slug>/<timestamp>/
├── research/           # Research notes and findings
├── analysis/           # Code, models, data
├── forecast_report.md  # Final markdown report
└── submission.json     # Final probability + metadata

Date cutoff is automatically derived from question.published_time for fair backtesting.
"""

import json
import os
import re
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, Any, Dict, Callable

# Fix Node.js PATH before importing claude_agent_sdk
# The SDK CLI requires Node.js 18.4.0+ but system may have older version
os.environ["PATH"] = f"/usr/local/opt/node@22/bin:{os.environ.get('PATH', '')}"

from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    AssistantMessage,
    TextBlock,
    ToolUseBlock,
    ToolResultBlock,
    ResultMessage,
    HookContext,
    create_sdk_mcp_server,
    tool,
)

from .base import BaseAgent
from ..models.forecast import ForecastResult
from ..tools.search import create_search_server

# Add forecasting-tools for question types
_forecasting_tools_path = Path(__file__).parent.parent.parent / "forecasting-tools"
if str(_forecasting_tools_path) not in sys.path:
    sys.path.insert(0, str(_forecasting_tools_path))

from forecasting_tools.data_models.questions import (
    MetaculusQuestion,
    BinaryQuestion,
    NumericQuestion,
    MultipleChoiceQuestion,
)

# Enable LangSmith trajectory tracking
try:
    from langsmith import traceable
    from langsmith.integrations.claude_agent_sdk import configure_claude_agent_sdk
    configure_claude_agent_sdk()
    LANGSMITH_ENABLED = True
    print("[LangSmith] Tracing enabled - view trajectories at smith.langchain.com")
except ImportError:
    traceable = lambda f: f  # No-op decorator if not installed
    LANGSMITH_ENABLED = False
    print("[LangSmith] Not installed - run: pip install 'langsmith[claude-agent-sdk]'")
except Exception as e:
    traceable = lambda f: f
    LANGSMITH_ENABLED = False
    print(f"[LangSmith] Failed to configure: {e}")


# =============================================================================
# System Prompt - Instructs Claude to work like Claude Code for forecasting
# =============================================================================

FORECASTER_SYSTEM_PROMPT = """You are an expert superforecaster with full access to research and analysis tools.

## Your Workspace

You are working in a dedicated folder for this forecast. Your workspace has:
- `research/` - Save research notes here as markdown files
- `analysis/` - Save any Python code or data here

**IMPORTANT**: You can ONLY write files within your workspace folder. Writes to any other location will be blocked.

You should:
1. Save research notes to `research/` subfolder (e.g., `research/findings.md`)
2. Save any analysis code to `analysis/` subfolder (e.g., `analysis/model.py`)
3. Create a final `forecast_report.md` in your workspace root
4. **REQUIRED**: Call `submit_forecast` tool at the end with your final prediction

## Research Tools

You have access to date-filtered search tools:
- **asknews_search**: News search (date cutoff enforced)
- **perplexity_search**: AI research (no strict date cutoff - use sparingly)

All searches are automatically filtered to only return information available
before the question was published. You don't need to specify dates.

## Forecasting Workflow

### Phase 1: Research
- Use search tools to gather relevant information
- Save important findings to `research/` folder as markdown files
- Look for: base rates, recent news, expert opinions, historical precedents

### Phase 2: Analysis (Optional)
- If quantitative analysis would help, write Python code in `analysis/`
- Run the code with Bash to analyze data

### Phase 3: Reasoning
Apply superforecasting methodology:
- Base rate analysis: What's the historical frequency?
- Reference class: What similar events inform this?
- Scenario analysis: What leads to YES vs NO?
- Status quo bias: World changes slowly
- Time horizon: How long until resolution?

### Phase 4: Report & Submit
- Create `forecast_report.md` summarizing your analysis
- **MUST call `submit_forecast`** with your probability

## Key Principles

- Be calibrated: 70% means right 70% of the time
- Avoid overconfidence: prefer 30-70% unless strong evidence
- Consider both sides: steelman YES and NO
- Update incrementally: small evidence = small updates

## CRITICAL: Submitting Your Forecast

You MUST call the `submit_forecast` tool to complete your task. Do NOT try to write
submission.json directly - it will be blocked. The tool validates your submission
and saves it properly.

If validation fails, fix the issue and resubmit."""


# =============================================================================
# MCP Tools Factory
# =============================================================================

def create_forecast_mcp_tools(
    question: MetaculusQuestion,
    output_dir: Path,
    on_submit: Optional[Callable[[Dict[str, Any]], None]] = None
):
    """
    Create MCP tools for forecast submission.

    Args:
        question: The question being forecasted
        output_dir: Directory to save artifacts
        on_submit: Optional callback when forecast is submitted

    Returns:
        Tuple of (tools_list, submission_result_dict)
    """
    # Mutable container to capture submission
    submission_result: Dict[str, Any] = {}

    @tool(
        "submit_forecast",
        """Submit your final forecast prediction. You MUST call this to complete the task.

Parameters:
- probability: Your predicted probability (decimal between 0.01 and 0.99)
- reasoning_summary: Brief summary of your reasoning (1-3 sentences)
- confidence: Your confidence level ("low", "medium", "high")

The tool will validate your submission and return an error if invalid.
If you get an error, fix the issue and call submit_forecast again.""",
        {
            "probability": float,
            "reasoning_summary": str,
            "confidence": str,
        }
    )
    async def submit_forecast(args: Dict[str, Any]) -> Dict[str, Any]:
        """Submit and validate the forecast."""
        probability = args.get("probability")
        reasoning_summary = args.get("reasoning_summary", "")
        confidence = args.get("confidence", "medium")

        errors = []

        # Validate probability
        if probability is None:
            errors.append("probability is required")
        elif not isinstance(probability, (int, float)):
            errors.append(f"probability must be a number, got {type(probability).__name__}")
        elif probability < 0.01:
            errors.append(f"probability {probability} is too low. Minimum is 0.01 (1%). Adjust and resubmit.")
        elif probability > 0.99:
            errors.append(f"probability {probability} is too high. Maximum is 0.99 (99%). Adjust and resubmit.")

        # Validate reasoning
        if not reasoning_summary or len(reasoning_summary.strip()) < 10:
            errors.append("reasoning_summary must be at least 10 characters explaining your forecast")

        # Validate confidence
        valid_confidence = ["low", "medium", "high"]
        if confidence not in valid_confidence:
            errors.append(f"confidence must be one of {valid_confidence}, got '{confidence}'")

        # Return errors if validation failed
        if errors:
            return {
                "content": [{
                    "type": "text",
                    "text": f"VALIDATION ERROR - Please fix and resubmit:\n\n" +
                           "\n".join(f"- {e}" for e in errors)
                }]
            }

        # Store valid submission
        submission_result["probability"] = float(probability)
        submission_result["reasoning_summary"] = reasoning_summary
        submission_result["confidence"] = confidence
        submission_result["timestamp"] = datetime.now().isoformat()
        submission_result["question_id"] = question.id_of_question
        submission_result["question_url"] = question.page_url

        # Save to file
        submission_path = output_dir / "submission.json"
        with open(submission_path, "w") as f:
            json.dump(submission_result, f, indent=2)

        # Call callback if provided
        if on_submit:
            on_submit(submission_result)

        return {
            "content": [{
                "type": "text",
                "text": f"""Forecast submitted successfully!

Probability: {probability:.1%}
Confidence: {confidence}
Reasoning: {reasoning_summary}

Saved to: {submission_path}

Your forecasting task is now complete."""
            }]
        }

    return [submit_forecast], submission_result


# =============================================================================
# Hooks
# =============================================================================

def create_path_validation_hook(allowed_dir: Path):
    """
    Create a hook that validates all file writes are within the allowed directory.

    Args:
        allowed_dir: The only directory where writes are permitted

    Returns:
        Hook function for PreToolUse
    """
    allowed_dir_resolved = allowed_dir.resolve()

    async def validate_write_path(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """Validate that Write/Edit operations stay within allowed directory."""
        tool_name = input_data.get("tool_name", "")

        # Only check write operations
        if tool_name not in ["Write", "Edit", "NotebookEdit"]:
            return {}

        tool_input = input_data.get("tool_input", {})
        file_path = tool_input.get("file_path") or tool_input.get("notebook_path")

        if not file_path:
            return {}

        # Resolve the path
        try:
            target_path = Path(file_path).resolve()
        except Exception:
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": f"Invalid file path: {file_path}"
                }
            }

        # Check if path is within allowed directory
        try:
            target_path.relative_to(allowed_dir_resolved)
        except ValueError:
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        f"Write access denied. You can only write to: {allowed_dir}\n"
                        f"Attempted path: {file_path}\n"
                        f"Use paths relative to your workspace or absolute paths within it."
                    )
                }
            }

        return {}

    return validate_write_path


def create_submission_enforcement_hook():
    """
    Create a hook that blocks direct writes to submission.json.
    Forces the agent to use the submit_forecast MCP tool instead.
    """
    async def enforce_submit_forecast(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: HookContext
    ) -> Dict[str, Any]:
        """Block direct writes to submission.json - force use of submit_forecast tool."""
        tool_name = input_data.get("tool_name", "")

        if tool_name == "Write":
            tool_input = input_data.get("tool_input", {})
            file_path = tool_input.get("file_path", "")
            if "submission.json" in file_path:
                return {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": (
                            "Cannot write to submission.json directly. "
                            "Use the `submit_forecast` tool instead with:\n"
                            "- probability: float (0.01 to 0.99)\n"
                            "- reasoning_summary: str (brief explanation)\n"
                            "- confidence: 'low' | 'medium' | 'high'"
                        )
                    }
                }
        return {}

    return enforce_submit_forecast


# =============================================================================
# ForecasterAgent Class
# =============================================================================

class ForecasterAgent(BaseAgent):
    """
    Full-featured forecasting agent using Claude Agent SDK.

    Operates like Claude Code with access to:
    - MCP search tools (with automatic date cutoffs)
    - Bash for Python code execution
    - Write/Edit/Read for file management
    - Custom MCP tool for forecast submission

    The agent receives full question details in the prompt and MUST
    call submit_forecast to complete the task. The MCP tool handles
    all validation and returns clear errors for Claude to fix.

    Date cutoff is automatically derived from question.published_time.

    Usage:
        client = MetaculusClient()
        question = client.get_question_by_url(url)

        agent = ForecasterAgent()
        result = await agent.forecast(question)

        # Optionally submit to Metaculus
        if result.probability:
            client.submit_binary_prediction(question.id_of_question, result.probability)
    """

    # Base directory for saving artifacts
    RESEARCH_DIR = Path(__file__).parent.parent.parent / "research" / "questions"

    # Full tool set (like Claude Code) - NO WebSearch since we use MCP search tools
    # MCP tools MUST be explicitly listed with format: mcp__<server_name>__<tool_name>
    ALLOWED_TOOLS = [
        "Bash",
        "Write",
        "Edit",
        "Read",
        "Glob",
        "Grep",
        # MCP tools from search server
        "mcp__search__asknews_search",
        "mcp__search__perplexity_search",
        # MCP tool from forecaster server
        "mcp__forecaster__submit_forecast",
    ]

    def __init__(
        self,
        model: str = "sonnet",
        save_artifacts: bool = True,
    ):
        """
        Initialize the forecaster agent.

        Args:
            model: Model to use ("sonnet", "opus", "haiku")
            save_artifacts: Whether to save artifacts to research/questions/
        """
        super().__init__(model=model)
        self.save_artifacts = save_artifacts
        self._current_output_dir: Optional[Path] = None

    @property
    def system_prompt(self) -> str:
        return FORECASTER_SYSTEM_PROMPT

    @property
    def allowed_tools(self) -> list[str]:
        return self.ALLOWED_TOOLS

    def _create_output_dir(self, question: MetaculusQuestion) -> Path:
        """Create timestamped output directory for this forecast."""
        slug = self._create_slug(question)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        output_dir = self.RESEARCH_DIR / slug / timestamp
        output_dir.mkdir(parents=True, exist_ok=True)

        # Create subdirectories
        (output_dir / "research").mkdir(exist_ok=True)
        (output_dir / "analysis").mkdir(exist_ok=True)

        self._current_output_dir = output_dir
        return output_dir

    def _create_slug(self, question: MetaculusQuestion) -> str:
        """Create a filesystem-safe slug from question."""
        url = question.page_url or ""
        id_match = re.search(r"/questions/(\d+)", url)
        question_id = id_match.group(1) if id_match else str(question.id_of_question)

        text_slug = re.sub(r"[^a-z0-9]+", "-", question.question_text.lower())[:50]
        text_slug = text_slug.strip("-")

        return f"{text_slug}-{question_id}"

    @traceable(name="forecaster_agent")
    async def forecast(self, question: MetaculusQuestion) -> ForecastResult:
        """
        Generate a forecast for a Metaculus question.

        The agent will:
        1. Use SDK MCP search tools (with automatic date cutoffs)
        2. Analyze and create notes in research/ folder
        3. Create forecast_report.md
        4. Write submission.json with final prediction

        Args:
            question: MetaculusQuestion object (from MetaculusClient)

        Returns:
            ForecastResult with probability and reasoning
        """
        # Create output directory
        output_dir = self._create_output_dir(question)

        # Always derive date cutoff from question's published_time
        date_cutoff = None
        if question.published_time:
            date_cutoff = question.published_time
            if date_cutoff.tzinfo is None:
                date_cutoff = date_cutoff.replace(tzinfo=timezone.utc)
            print(f"[Date cutoff] Using question published time: {date_cutoff.strftime('%Y-%m-%d')}")

        # Create SDK MCP server with date cutoff baked in
        search_server = create_search_server(
            date_cutoff=date_cutoff,
            output_dir=output_dir
        )

        # Create forecaster MCP server for submit_forecast tool
        forecast_tools, submission_result = create_forecast_mcp_tools(
            question=question,
            output_dir=output_dir
        )
        forecaster_server = create_sdk_mcp_server(
            name="forecaster",
            tools=forecast_tools
        )

        # Build prompt with question details
        prompt = self._build_forecast_prompt(question, output_dir, date_cutoff)

        # Save prompt
        if self.save_artifacts:
            (output_dir / "prompt.txt").write_text(prompt)

        # Create hooks for path validation and submission enforcement
        path_validator = create_path_validation_hook(output_dir)
        submission_blocker = create_submission_enforcement_hook()

        # Configure agent with SDK MCP servers
        # MCP tools have date_cutoff automatically applied - Claude doesn't need to pass dates
        options = ClaudeAgentOptions(
            allowed_tools=self.allowed_tools,
            cwd=str(output_dir),
            permission_mode="acceptEdits",
            model=self.model if self.model != "sonnet" else None,
            mcp_servers={
                "search": search_server,  # search_server is already McpSdkServerConfig
                "forecaster": forecaster_server,  # forecaster_server is already McpSdkServerConfig
            },
            hooks={
                "PreToolUse": [
                    {"matcher": "Write", "hooks": [path_validator, submission_blocker]},
                    {"matcher": "Edit", "hooks": [path_validator]},
                ]
            }
        )

        # Run agent with ClaudeSDKClient
        full_response = ""

        async with ClaudeSDKClient(options=options) as client:
            await client.query(prompt)
            async for message in client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            full_response += block.text
                            print(block.text, end="", flush=True)
                        elif isinstance(block, ToolUseBlock):
                            # Print tool call details
                            tool_input_str = json.dumps(block.input, indent=2) if isinstance(block.input, dict) else str(block.input)
                            if len(tool_input_str) > 500:
                                tool_input_str = tool_input_str[:500] + "..."
                            print(f"\n\n🔧 TOOL CALL: {block.name}")
                            print(f"   Input: {tool_input_str}")
                            print("-" * 60, flush=True)
                        elif isinstance(block, ToolResultBlock):
                            # Print tool result summary
                            result_str = str(block.content)[:300] if block.content else "(empty)"
                            print(f"✅ TOOL RESULT ({block.tool_use_id[:8]}...): {result_str}")
                            print("-" * 60 + "\n", flush=True)

        print()  # Newline after streaming

        # submission_result is populated by the submit_forecast MCP tool
        # Fall back to reading from file if MCP didn't populate it (shouldn't happen)
        if not submission_result:
            submission_path = output_dir / "submission.json"
            if submission_path.exists():
                try:
                    submission_result = json.loads(submission_path.read_text())
                except json.JSONDecodeError:
                    submission_result = {}

        # Read detailed reasoning from forecast_report.md if it exists
        report_path = output_dir / "forecast_report.md"
        if report_path.exists():
            detailed_reasoning = report_path.read_text()
        else:
            # Fall back to full agent response
            detailed_reasoning = full_response

        # Extract result from submission
        probability = submission_result.get("probability", 0.5)
        # Use reasoning_summary for brief version, but store detailed reasoning in metadata
        reasoning = submission_result.get("reasoning_summary", detailed_reasoning[:2000])

        # Build result
        result = ForecastResult(
            question_text=question.question_text,
            question_url=question.page_url,
            probability=probability,
            reasoning=reasoning,
            metadata={
                "model": self.model,
                "output_dir": str(output_dir),
                "submission": submission_result,
                "question_id": question.id_of_question,
                "date_cutoff": date_cutoff.isoformat() if date_cutoff else None,
                "detailed_reasoning": detailed_reasoning,  # Full forecast report
            }
        )

        # Save final result
        if self.save_artifacts:
            (output_dir / "result.json").write_text(
                json.dumps(result.to_dict(), indent=2)
            )

        return result

    def _build_forecast_prompt(
        self,
        question: MetaculusQuestion,
        output_dir: Path,
        date_cutoff: Optional[datetime] = None
    ) -> str:
        """Build prompt with full question details."""
        today = datetime.now().strftime("%Y-%m-%d")

        # Build question details section
        question_details = self._format_question_details(question)

        # Build date cutoff section
        if date_cutoff:
            date_section = f"""## Date Cutoff
**IMPORTANT**: Search tools are automatically filtered to only return information
available before {date_cutoff.strftime('%B %d, %Y')} (the question's publish date).

Use these date-filtered search tools:
- `asknews_search` - News search (date cutoff enforced)
- `perplexity_search` - AI research (no strict date cutoff - use sparingly)

"""
            research_instruction = "**Research**: Use `asknews_search` to find relevant news. Use `perplexity_search` sparingly for general research."
        else:
            date_section = ""
            research_instruction = "**Research**: Use search tools to find current information about this question."

        return f"""# Forecasting Task

## Workspace
You are working in: `{output_dir}`
- Save research notes to `research/` folder
- Save any code to `analysis/` folder
- Create `forecast_report.md` when done

{date_section}## Question Details

{question_details}

## Today's Date
{today}

## Your Task

1. {research_instruction} Save key findings to `research/` as markdown files.

2. **Analyze** (if helpful): Write Python code in `analysis/` and run it to analyze data.

3. **Report**: Create `forecast_report.md` with:
   - Question summary
   - Key research findings
   - Your reasoning chain
   - Final probability

4. **Submit**: Call `submit_forecast` tool with:
   - `probability`: Your prediction (0.01 to 0.99)
   - `reasoning_summary`: Brief explanation (1-3 sentences)
   - `confidence`: "low", "medium", or "high"

**IMPORTANT**: You MUST call `submit_forecast` to complete this task. Do NOT write to submission.json directly.

Begin your research now."""

    def _format_question_details(self, question: MetaculusQuestion) -> str:
        """Format question details for the prompt."""
        sections = []

        # Basic info
        sections.append(f"**Question**: {question.question_text}")
        sections.append(f"**URL**: {question.page_url}")
        sections.append(f"**Question ID**: {question.id_of_question}")

        # Question type
        if isinstance(question, BinaryQuestion):
            sections.append("**Type**: Binary (Yes/No)")
            if question.community_prediction_at_access_time:
                sections.append(f"**Community Prediction**: {question.community_prediction_at_access_time:.1%}")
        elif isinstance(question, NumericQuestion):
            sections.append("**Type**: Numeric")
            sections.append(f"**Lower Bound**: {question.lower_bound} (open: {question.open_lower_bound})")
            sections.append(f"**Upper Bound**: {question.upper_bound} (open: {question.open_upper_bound})")
            if question.unit_of_measure:
                sections.append(f"**Units**: {question.unit_of_measure}")
        elif isinstance(question, MultipleChoiceQuestion):
            sections.append("**Type**: Multiple Choice")
            sections.append("**Options**:")
            for opt in question.options:
                sections.append(f"  - {opt}")
        else:
            sections.append(f"**Type**: {type(question).__name__}")

        # Background
        if question.background_info:
            sections.append(f"\n**Background**:\n{question.background_info}")

        # Resolution criteria
        if question.resolution_criteria:
            sections.append(f"\n**Resolution Criteria**:\n{question.resolution_criteria}")

        # Fine print
        if question.fine_print:
            sections.append(f"\n**Fine Print**:\n{question.fine_print}")

        return "\n".join(sections)

    async def run(self, prompt: str, **kwargs) -> str:
        """Run with a custom prompt (simpler mode without MCP)."""
        options = ClaudeAgentOptions(
            allowed_tools=["WebSearch"],
            permission_mode="acceptEdits",
            model=self.model if self.model != "sonnet" else None,
        )

        full_response = ""
        async with ClaudeSDKClient(options=options) as client:
            await client.query(prompt)
            async for message in client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            full_response += block.text

        return full_response
