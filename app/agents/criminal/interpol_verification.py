"""Interpol Verification Agent — searches Interpol notices and databases."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class InterpolVerificationAgent(BaseAgent):
    """Searches Interpol Red Notices and international criminal databases."""

    agent_name: str = "InterpolVerificationAgent"
    category: str = "criminal"
    dependencies: list[str] = ["NameValidationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate Interpol database search.

        Checks performed:
        * Interpol Red Notice database
        * Interpol Yellow Notice (missing persons)
        * International criminal tribunal records
        """
        full_name = candidate_data.get("full_name", "")
        nationality = candidate_data.get("nationality", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate Interpol red notice match (1 %)
        if random.random() < 0.01:
            findings.append("Interpol Red Notice match detected — immediate escalation required")
            risk_score = 50
            status = "FAIL"
        else:
            findings.append("No Interpol notices or international criminal records found")
            status = "PASS"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings,
            "metadata": {
                "provider": "Interpol_I24_7_API",
                "candidate_name": full_name,
                "nationality": nationality,
                "databases_checked": ["Red Notices", "Yellow Notices", "ICPO Records"],
            },
        }
