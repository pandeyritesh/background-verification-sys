"""Sanctions Screening Agent — checks global sanctions lists."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class SanctionsScreeningAgent(BaseAgent):
    """Screens candidate against global sanctions and denied-party lists."""

    agent_name: str = "SanctionsScreeningAgent"
    category: str = "financial"
    dependencies: list[str] = ["NameValidationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate sanctions list screening.

        Lists checked:
        * OFAC SDN (Specially Designated Nationals)
        * EU Consolidated Sanctions List
        * UN Security Council Sanctions
        * UK HM Treasury Sanctions
        """
        full_name = candidate_data.get("full_name", "")
        nationality = candidate_data.get("nationality", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate sanctions match (3 %)
        if random.random() < 0.03:
            matched_list = random.choice(["OFAC SDN", "EU Sanctions", "UN Sanctions"])
            findings.append(f"Sanctions list match found: {matched_list}")
            risk_score = 40
            status = "FAIL"
        elif random.random() < 0.05:
            findings.append("Fuzzy name match on OFAC SDN list — manual review recommended")
            risk_score = 20
            status = "FLAG"
        else:
            findings.append("No sanctions matches found across all screened lists")
            status = "PASS"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings,
            "metadata": {
                "provider": "GlobalSanctions_API",
                "lists_screened": ["OFAC SDN", "EU Consolidated", "UN Security Council", "UK HMT"],
                "candidate_name": full_name,
                "nationality": nationality,
            },
        }
