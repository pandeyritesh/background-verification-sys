"""County Records Check Agent — searches county court records."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class CountyRecordsCheckAgent(BaseAgent):
    """Searches county-level court records in candidate's known counties of residence."""

    agent_name: str = "CountyRecordsCheckAgent"
    category: str = "criminal"
    dependencies: list[str] = ["NameValidationAgent", "DOBVerificationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate county court record search.

        Checks performed:
        * County civil court records
        * County criminal court records
        * Traffic / municipal court records
        """
        address = candidate_data.get("address", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate county record hit (6 %)
        if random.random() < 0.06:
            findings.append("County criminal record found — misdemeanor offense on file")
            risk_score = 50
            status = "FAIL"
        elif random.random() < 0.10:
            findings.append("County civil judgment found — may indicate financial dispute")
            risk_score = 10
            status = "FLAG"
        else:
            findings.append("No county-level records found")
            status = "PASS"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings,
            "metadata": {
                "provider": "CountyCourt_Records_API",
                "address_based_search": address,
                "counties_searched": random.randint(1, 5),
            },
        }
