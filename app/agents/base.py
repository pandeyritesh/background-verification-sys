"""Abstract base class for all verification agents."""

from __future__ import annotations

import abc
import asyncio
import random
from typing import Any

from app.core.logging import log_event


class BaseAgent(abc.ABC):
    """Base class every verification agent must extend.

    Provides:
    * Simulated network latency
    * Automatic retry with exponential back-off
    * Structured logging on start, success, and failure
    """

    agent_name: str = "BaseAgent"
    category: str = "general"
    max_retries: int = 3
    base_delay: float = 0.1  # seconds
    dependencies: list[str] = []

    async def execute(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Execute the agent with retry logic and latency simulation.

        Args:
            candidate_data: The candidate information to verify.

        Returns:
            A standard result dict with keys:
                agent_name, status, risk_score, findings, metadata.
        """
        log_event("Agent Started", agent_name=self.agent_name)

        last_exception: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                # Simulate network latency (0.1 – 0.5 seconds)
                await asyncio.sleep(random.uniform(0.1, 0.5))

                result = await self._verify(candidate_data)

                log_event(
                    "Agent Completed",
                    agent_name=self.agent_name,
                    status=result.get("status", "UNKNOWN"),
                )
                return result

            except Exception as exc:
                last_exception = exc
                log_event(
                    "Agent Failed",
                    agent_name=self.agent_name,
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(self.base_delay * (2 ** (attempt - 1)))

        # All retries exhausted — return an error result
        return {
            "agent_name": self.agent_name,
            "status": "ERROR",
            "risk_score": 0,
            "findings": [f"Agent failed after {self.max_retries} retries: {last_exception}"],
            "metadata": {"error": str(last_exception)},
        }

    @abc.abstractmethod
    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Subclass-specific verification logic.

        Must return a dict of the form::

            {
                "agent_name": "<AgentClassName>",
                "status": "PASS" | "FAIL" | "FLAG" | "ERROR",
                "risk_score": <int 0-100>,
                "findings": [<str>, ...],
                "metadata": {<extra data>},
            }
        """
        ...
