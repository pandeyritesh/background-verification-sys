"""Federal Criminal Check Agent — searches federal court records."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class FederalCriminalCheckAgent(BaseAgent):
    """Searches U.S. federal court records for criminal history."""

    agent_name: str = "FederalCriminalCheckAgent"
    category: str = "criminal"
    dependencies: list[str] = ["NameValidationAgent", "DOBVerificationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate federal criminal record search via PACER-like provider.

        Checks performed:
        * Federal district court records search
        * Federal appeals court records search
        * U.S. Supreme Court records search
        """
        full_name = candidate_data.get("full_name", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate federal record hit (5 %)
        if random.random() < 0.05:
            offenses = random.choice([
                "Wire fraud (18 U.S.C. § 1343)",
                "Tax evasion (26 U.S.C. § 7201)",
                "Drug trafficking (21 U.S.C. § 841)",
            ])
            findings.append(f"Federal criminal record found: {offenses}")
            risk_score = 50
            status = "FAIL"
        else:
            findings.append("No federal criminal records found")
            status = "PASS"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings,
            "metadata": {
                "provider": "PACER_FederalCourt_API",
                "jurisdictions_searched": ["All U.S. Federal Districts"],
                "candidate_name": full_name,
            },
        }
