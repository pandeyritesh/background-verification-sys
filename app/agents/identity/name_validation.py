"""Name Validation Agent — verifies the candidate's full legal name."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class NameValidationAgent(BaseAgent):
    """Validates candidate name against government records and watch-lists."""

    agent_name: str = "NameValidationAgent"
    category: str = "identity"

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate name validation against multiple provider databases.

        Checks performed:
        * Format validation (alphabetical, length)
        * Cross-reference against SSA records
        * Alias / AKA discovery
        """
        full_name = candidate_data.get("full_name", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate provider response
        name_valid = len(full_name.strip()) > 2 and not any(ch.isdigit() for ch in full_name)

        if not name_valid:
            findings.append("Name format validation failed — contains digits or is too short")
            risk_score = 30

        # Simulate alias discovery (10 % chance)
        if random.random() < 0.10:
            findings.append("Potential alias discovered in public records")
            risk_score = max(risk_score, 15)

        status = "PASS" if risk_score == 0 else "FLAG"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings if findings else ["Name validated successfully"],
            "metadata": {
                "provider": "SSA_Records_API",
                "name_checked": full_name,
                "aliases_found": len(findings) > 0 and "alias" in " ".join(findings).lower(),
            },
        }
