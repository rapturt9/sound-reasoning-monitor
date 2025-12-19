"""
Token and cost tracking for Claude Agent SDK usage.

Implements best practices from Claude SDK documentation:
- Deduplicates usage by message ID
- Tracks cumulative usage across conversation steps
- Calculates costs based on token pricing
"""

from typing import Dict, Set, List, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class UsageStep:
    """Usage data for a single conversation step."""
    message_id: str
    timestamp: str
    input_tokens: int
    output_tokens: int
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0
    cost_usd: float = 0.0


@dataclass
class CumulativeUsage:
    """Cumulative usage across all steps."""
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cache_creation_tokens: int = 0
    total_cache_read_tokens: int = 0
    total_cost_usd: float = 0.0
    steps: List[UsageStep] = field(default_factory=list)


class UsageTracker:
    """
    Tracks token usage and costs from Claude Agent SDK.

    Handles deduplication of parallel tool uses (same message ID).
    Calculates costs based on standard Claude pricing.
    """

    # Pricing per 1M tokens (as of 2025)
    PRICING = {
        "haiku": {
            "input": 0.25,  # $0.25 per 1M input tokens
            "output": 1.25,  # $1.25 per 1M output tokens
            "cache_write": 0.30,  # $0.30 per 1M cache write tokens
            "cache_read": 0.03,  # $0.03 per 1M cache read tokens
        },
        "sonnet": {
            "input": 3.00,
            "output": 15.00,
            "cache_write": 3.75,
            "cache_read": 0.30,
        },
        "opus": {
            "input": 15.00,
            "output": 75.00,
            "cache_write": 18.75,
            "cache_read": 1.50,
        },
    }

    def __init__(self, model: str = "sonnet"):
        """
        Initialize tracker.

        Args:
            model: Model name (haiku, sonnet, opus) for cost calculation
        """
        self.model = model.lower()
        self.processed_message_ids: Set[str] = set()
        self.cumulative = CumulativeUsage()

    def process_message(self, message: dict) -> Optional[UsageStep]:
        """
        Process a message from the Claude SDK.

        Skips duplicate message IDs (parallel tool uses).

        Args:
            message: Message dict from SDK with 'id', 'type', and 'usage' fields

        Returns:
            UsageStep if this is a new message, None if duplicate
        """
        # Only process assistant messages with usage
        if message.get("type") != "assistant" or "usage" not in message:
            return None

        message_id = message.get("id")
        if not message_id:
            return None

        # Skip if already processed (parallel tool uses)
        if message_id in self.processed_message_ids:
            return None

        # Mark as processed
        self.processed_message_ids.add(message_id)

        # Extract usage
        usage = message["usage"]
        step = UsageStep(
            message_id=message_id,
            timestamp=datetime.now().isoformat(),
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            cache_creation_input_tokens=usage.get("cache_creation_input_tokens", 0),
            cache_read_input_tokens=usage.get("cache_read_input_tokens", 0),
        )

        # Calculate cost
        step.cost_usd = self.calculate_cost(
            step.input_tokens,
            step.output_tokens,
            step.cache_creation_input_tokens,
            step.cache_read_input_tokens,
        )

        # Update cumulative
        self.cumulative.total_input_tokens += step.input_tokens
        self.cumulative.total_output_tokens += step.output_tokens
        self.cumulative.total_cache_creation_tokens += step.cache_creation_input_tokens
        self.cumulative.total_cache_read_tokens += step.cache_read_input_tokens
        self.cumulative.total_cost_usd += step.cost_usd
        self.cumulative.steps.append(step)

        return step

    def calculate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        cache_creation_tokens: int = 0,
        cache_read_tokens: int = 0,
    ) -> float:
        """
        Calculate cost in USD for token usage.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            cache_creation_tokens: Tokens used for cache creation
            cache_read_tokens: Tokens read from cache

        Returns:
            Total cost in USD
        """
        # Get pricing for model (default to sonnet if not found)
        pricing = self.PRICING.get(self.model, self.PRICING["sonnet"])

        # Calculate per-token-type costs
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        cache_write_cost = (cache_creation_tokens / 1_000_000) * pricing["cache_write"]
        cache_read_cost = (cache_read_tokens / 1_000_000) * pricing["cache_read"]

        return input_cost + output_cost + cache_write_cost + cache_read_cost

    def get_summary(self) -> Dict:
        """
        Get usage summary.

        Returns:
            Dict with cumulative usage and cost data
        """
        return {
            "total_input_tokens": self.cumulative.total_input_tokens,
            "total_output_tokens": self.cumulative.total_output_tokens,
            "total_cache_creation_tokens": self.cumulative.total_cache_creation_tokens,
            "total_cache_read_tokens": self.cumulative.total_cache_read_tokens,
            "total_tokens": (
                self.cumulative.total_input_tokens +
                self.cumulative.total_output_tokens
            ),
            "total_cost_usd": self.cumulative.total_cost_usd,
            "num_steps": len(self.cumulative.steps),
            "model": self.model,
        }
