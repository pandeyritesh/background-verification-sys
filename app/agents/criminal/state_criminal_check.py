"""State Criminal Check Agent — searches state-level criminal records."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class StateCriminalCheckAgent(BaseAgent):
    """Searches state criminal court records across all 50 states."""

    agent_name: str = "StateCriminalCheckAgent"
    category: str = "criminal"
    dependencies: list[str] = ["NameValidationAgent", "DOBVerificationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate state-level criminal record search.

        Checks performed:
        * Statewide repository search (all 50 states)
        * Superior / circuit court records
        * Misdemeanor and felony records
        """
        full_name = candidate_data.get("full_name", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate state record hit (8 %)
        if random.random() < 0.08:
            state = random.choice(["California", "Texas", "New York", "Florida", "Illinois"])
            offense = random.choice([
                "DUI / DWI",
                "Assault (misdemeanor)",
                "Burglary (felony)",
                "Theft (misdemeanor)",
            ])
            findings.append(f"State criminal record found in {state}: {offense}")
            risk_score = 50
            status = "FAIL"
        else:
            findings.append("No state criminal records found across 50 states")
            status = "PASS"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings,
            "metadata": {
                "provider": "StateRecords_Aggregator_API",
                "states_searched": 50,
                "candidate_name": full_name,
            },
        }
