"""PEP Screening Agent — checks Politically Exposed Persons databases."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class PEPScreeningAgent(BaseAgent):
    """Screens candidate against Politically Exposed Persons (PEP) databases."""

    agent_name: str = "PEPScreeningAgent"
    category: str = "financial"
    dependencies: list[str] = ["NameValidationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate PEP screening across global databases.

        Checks performed:
        * Heads of state and government officials
        * Senior political party officials
        * Senior judicial or military officials
        * Senior executives of state-owned enterprises
        * Family members and close associates of PEPs
        """
        full_name = candidate_data.get("full_name", "")
        nationality = candidate_data.get("nationality", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate PEP match (4 %)
        if random.random() < 0.04:
            pep_level = random.choice([
                "Tier 1 — Head of State / Cabinet",
                "Tier 2 — Senior Government Official",
                "Tier 3 — PEP Family Member / Close Associate",
            ])
            findings.append(f"PEP match detected: {pep_level}")
            risk_score = 20
            status = "FLAG"
        else:
            findings.append("No PEP matches found")
            status = "PASS"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings,
            "metadata": {
                "provider": "GlobalPEP_Database_API",
                "candidate_name": full_name,
                "nationality": nationality,
                "databases_checked": ["World-Check", "Dow Jones Watchlist", "LexisNexis PEP"],
            },
        }
