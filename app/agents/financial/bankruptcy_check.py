"""Bankruptcy Check Agent — searches bankruptcy court records."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class BankruptcyCheckAgent(BaseAgent):
    """Searches federal bankruptcy court records."""

    agent_name: str = "BankruptcyCheckAgent"
    category: str = "financial"
    dependencies: list[str] = ["NameValidationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate bankruptcy records search.

        Checks performed:
        * Chapter 7 filings (liquidation)
        * Chapter 11 filings (reorganization)
        * Chapter 13 filings (wage earner plan)
        * Discharge status verification
        """
        full_name = candidate_data.get("full_name", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate bankruptcy filing found (7 %)
        if random.random() < 0.07:
            chapter = random.choice(["Chapter 7", "Chapter 11", "Chapter 13"])
            discharged = random.choice([True, False])
            status_text = "discharged" if discharged else "active"
            findings.append(f"Bankruptcy filing found: {chapter} ({status_text})")
            risk_score = 15
            status = "FLAG"
        else:
            findings.append("No bankruptcy records found")
            status = "PASS"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings,
            "metadata": {
                "provider": "PACER_Bankruptcy_API",
                "candidate_name": full_name,
                "courts_searched": "All U.S. Bankruptcy Courts",
            },
        }
