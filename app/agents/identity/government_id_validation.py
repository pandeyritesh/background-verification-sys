"""Government ID Validation Agent — validates government-issued identification."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class GovernmentIDValidationAgent(BaseAgent):
    """Validates government-issued ID (passport, driver's license, national ID)."""

    agent_name: str = "GovernmentIDValidationAgent"
    category: str = "identity"
    dependencies: list[str] = ["NameValidationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate government ID verification against issuing authority databases.

        Checks performed:
        * ID number format validation (checksum)
        * Expiry / revocation status
        * Photo ID cross-reference (simulated)
        """
        gov_id = candidate_data.get("government_id", "")
        gov_id_type = candidate_data.get("government_id_type", "unknown")
        findings: list[str] = []
        risk_score = 0

        if not gov_id:
            findings.append("No government ID provided")
            risk_score = 30
        else:
            # Simulate checksum validation (95 % pass)
            if random.random() < 0.05:
                findings.append(f"Checksum validation failed for {gov_id_type}")
                risk_score = 30

            # Simulate expired / revoked check (3 %)
            if random.random() < 0.03:
                findings.append(f"Government ID ({gov_id_type}) reported as expired or revoked")
                risk_score = max(risk_score, 30)

        status = "PASS" if risk_score == 0 else "FAIL"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings if findings else ["Government ID verified successfully"],
            "metadata": {
                "provider": "GovID_Verification_API",
                "id_type": gov_id_type,
                "id_last_four": gov_id[-4:] if len(gov_id) >= 4 else "****",
            },
        }
