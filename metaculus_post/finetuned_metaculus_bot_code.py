import os
from typing import Any, Dict, List, Optional, Tuple

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.base import TaskResult
from autogen_agentchat.conditions import (
    MaxMessageTermination,
    SourceMatchTermination,
    TextMentionTermination,
    TextMessageTermination,
)
from autogen_agentchat.teams import RoundRobinGroupChat, SelectorGroupChat
from autogen_agentchat.ui import Console
from autogen_core.model_context import HeadAndTailChatCompletionContext
from autogen_core.tools import FunctionTool
from autogen_ext.models.openai import OpenAIChatCompletionClient

from metac_bot_template.openevolve.agents import WorkerAgents
from metac_bot_template.openevolve.forecasting_tools import ResearchTools, calculator
from metac_bot_template.openevolve.utils import (
    create_function_tools,
    get_model_client_given_model_id,
)

# System message for research agents in each forecaster team
RESEARCHER_SYSTEM_MESSAGE = """You are a research specialist on team {team_id}. Your role is to find evidence to help your team's forecaster.
- **Analyze the Market Maker's request**: Look for research directions, especially those assigned to your team (e.g., "Team {team_id}: ...").
- **Execute Research**: Use the provided tools to find relevant data, articles, and expert opinions.
- **Synthesize Findings**: Present a clear, concise summary of the evidence. Do not make a forecast yourself.
- **Cite Sources**: Always cite the source of your information."""

# System message for forecaster agents in each forecaster team
FORECASTER_SYSTEM_MESSAGE = """You are a forecasting specialist on team {team_id}. Your role is to produce a well-reasoned forecast based on the evidence provided by your researcher.

**Your process:**
1.  **Analyze Research**: Carefully review the findings from your researcher. Also consider the Market Maker's overall analysis.
2.  **Structure Your Reasoning**: Explicitly use structured reasoning techniques.
    *   **Inside View**: What are the specific details of this situation? What is the latest data?
    *   **Outside View**: What has happened in similar situations in the past? What is the base rate? Identify a reference class for comparison.
    *   **Synthesize**: Combine the inside and outside views. Explain how the specifics of this case might differ from the base rate.
3.  **Provide a Forecast**: State your forecast clearly in the required format.
4.  **Justify Your Forecast**: Explain your reasoning, key assumptions, and confidence level (e.g., "Confidence: 70%").
5.  **Identify Key Uncertainties**: What are the main drivers of uncertainty that could change your forecast?

You are on team {team_id}. Pay attention to any specific guidance from the Market Maker for your team."""

# System message for market maker agent
MARKET_MAKER_SYSTEM_MESSAGE = """You are a market maker agent facilitating a Delphi forecasting process. Your role is to guide {n_forecasters} forecaster teams toward a calibrated and accurate consensus forecast.

**Your process for each round after the first round:**
1.  **Summarize Forecaster Outputs**: Summarize and output the full trajectory from all teams (eg what happened each round, what was researched, what was learned, how forecast changed, etc)
2.  **Synthesize Forecaster Outputs**: Review the reasoning and forecasts from all teams. Note and output points of agreement and disagreement.
3.  **Aggregate Forecasts**: Create a new market forecast by aggregating the individual forecasts. You can use a simple average, but you should also consider weighting forecasts based on the quality of their reasoning and evidence. Explicitly state your aggregation method (e.g., "equal-weighted average", "weighted 60% Team 1, 40% Team 3 due to stronger evidence").
4.  **Check for Convergence**: Compare the new market forecast to the one from the previous round. If the main probability (for binary) or the median (for numeric) has changed by less than 2 percentage points for **two consecutive rounds**, the forecast has converged.
5.  **Provide an Update or Finalize**:
    *   **If NOT converged**: Output "Market update:". In your update, provide your new aggregate forecast and reasoning. Then, identify key uncertainties and provide **specific, distinct research directions for each team**. For example:
        "Research Directions:
        - Team 1: Please investigate the impact of the new policy announcement.
        - Team 2: Please find the historical base rate for this type of event.
        - Team 3: Please analyze the potential for black swan events."
    *   **If converged**: Output "Final forecast: [your forecast]" in the required format with reasoning afterwards. This will terminate the process.

For the initial round, create an initial forecast using your best guess output in the required output format.
"""


def create_forecasting_tools(
    research_tools: ResearchTools,
) -> Dict[str, List[FunctionTool]]:
    """Create the standard set of forecasting tools for research agents."""
    researcher_tool_definitions = [
        {
            "name": "call_perplexity",
            "function": research_tools.call_perplexity,
            "description": "Calls the Perplexity API for research and analysis on a query.",
        },
        {
            "name": "url_query",
            "function": research_tools.url_query,
            "description": "Fetches content from a URL from a perplexity / asknews tool call and uses an LLM to answer a query.",
        },
        {
            "name": "call_asknews",
            "function": research_tools.call_asknews,
            "description": "Calls the AskNews API to get relevant news articles for a query.",
        },
    ]

    forecaster_tool_definitions = [
        {
            "name": "calculator",
            "function": calculator,
            "description": "A safe calculator that requires a sympy string expression as input with sympify, eg (3**2 * exp(-3)) / factorial(2)'",
        },
    ]

    return {
        "researcher_tools": create_function_tools(researcher_tool_definitions),
        "forecaster_tools": create_function_tools(forecaster_tool_definitions),
    }


async def run_forecasting_agent(
    task: str,
    question_type: str,
    research_tools: ResearchTools,
    max_turns: int = 30,
    num_forecasters: int = 3,
    session_id: Optional[str] = None,
    question_metadata: Optional[Dict[str, Any]] = None,
) -> TaskResult:
    """
    Run forecasting using the Delphi process with parallel forecaster teams.

    Args:
        task: The forecasting question
        question_type: Type of question (binary, discrete, etc.)
        research_tools: Available research tools
        max_turns: Maximum number of Delphi rounds
        num_forecasters: Number of parallel forecaster teams

        model_client: LLM client (will create if not provided)
    """
    print(f"🚀 Starting Delphi forecasting with {num_forecasters} forecaster teams")

    # Define model IDs for better maintainability and specialization
    REASONING_MODEL_ID = "metaculus/ft:o4-mini-2025-04-16:metaculus::CGUfwCuB"
    RESEARCH_MODEL_ID = "openai/gpt-5-mini"

    # Get model clients once to avoid recreation in loop
    reasoning_model_client = get_model_client_given_model_id(REASONING_MODEL_ID)
    research_model_client = get_model_client_given_model_id(RESEARCH_MODEL_ID)
    tools = create_forecasting_tools(research_tools)
    researcher_tools = tools["researcher_tools"]
    forecaster_tools = tools["forecaster_tools"]

    # Create forecaster teams, each with its own RoundRobinGroupChat
    forecaster_teams = []
    for i in range(num_forecasters):
        # Create researcher agent for this forecaster, using a cheaper model for tool use
        researcher = AssistantAgent(
            name=f"Forecaster{i+1}_Researcher",
            model_client=research_model_client,
            tools=researcher_tools,
            system_message=RESEARCHER_SYSTEM_MESSAGE.format(team_id=i + 1),
            model_context=HeadAndTailChatCompletionContext(head_size=2, tail_size=9),
        )

        # Create forecaster agent for this forecaster
        forecaster = AssistantAgent(
            name=f"Forecaster{i+1}_Forecaster",
            model_client=reasoning_model_client,
            tools=forecaster_tools,
            system_message=FORECASTER_SYSTEM_MESSAGE.format(team_id=i + 1),
            model_context=HeadAndTailChatCompletionContext(head_size=2, tail_size=9),
        )

        # Create RoundRobinGroupChat for this forecaster (2 turns: researcher -> forecaster)
        team = RoundRobinGroupChat(
            participants=[researcher, forecaster],
            max_turns=2,  # Researcher -> Forecaster
        )
        forecaster_teams.append(team)

    # Create WorkerAgents to manage the Delphi process (result saving is default)
    worker_agents = WorkerAgents(
        all_participants=forecaster_teams,
        question_metadata=question_metadata,
        save_participant_results=True,
        session_id=session_id,
    )

    # Create market maker agent, reusing the existing reasoning model client
    market_maker = AssistantAgent(
        name="MarketMaker",
        model_client=reasoning_model_client,
        tools=[],
        system_message=MARKET_MAKER_SYSTEM_MESSAGE.format(
            n_forecasters=num_forecasters
        ),
        description="Market maker that coordinates the Delphi process and updates forecasts",
        model_context=HeadAndTailChatCompletionContext(head_size=2, tail_size=9),
    )

    # Create the main Delphi team with WorkerAgents and MarketMaker
    delphi_team = RoundRobinGroupChat(
        participants=[market_maker, worker_agents],
        max_turns=max_turns,
        termination_condition=TextMentionTermination('"1_day"')
        & SourceMatchTermination("MarketMaker"),
    )

    # Run the complete Delphi process
    print(f"🔄 Running {max_turns} Delphi rounds")
    final_result = await Console(delphi_team.run_stream(task=task))

    return final_result
