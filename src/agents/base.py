"""
Base agent interface.

Defines the interface that all agents must implement.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BaseAgent(ABC):
    """
    Base class for all agents.

    Agents are wrappers around Claude Agent SDK that provide
    specialized functionality (forecasting, research, etc.)
    """

    def __init__(self, model: str = "sonnet"):
        """
        Initialize the agent.

        Args:
            model: Model to use ("sonnet", "opus", "haiku")
        """
        self.model = model

    @abstractmethod
    async def run(self, prompt: str, **kwargs) -> str:
        """
        Run the agent with the given prompt.

        Args:
            prompt: The prompt to send to the agent
            **kwargs: Additional arguments

        Returns:
            Agent response text
        """
        pass

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """The system prompt for this agent."""
        pass

    @property
    def allowed_tools(self) -> list[str]:
        """Tools this agent is allowed to use."""
        return []
