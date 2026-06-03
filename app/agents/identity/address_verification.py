"""Address Verification Agent — validates the candidate's current address."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class AddressVerificationAgent(BaseAgent):
    """Validates candidate current address against postal and utility records."""

    agent_name: str = "AddressVerificationAgent"
    category: str = "identity"
    dependencies: list[str] = ["NameValidationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate address verification via postal service and utility providers.

        Checks performed:
        * Address format / deliverability via USPS API
        * Occupancy confirmation via utility records
        * Comparison against credit header data
        """
        address = candidate_data.get("address", "")
        findings: list[str] = []
        risk_score = 0

        if not address or len(address.strip()) < 5:
            findings.append("Address is missing or too short for validation")
            risk_score = 30
        else:
            # Simulate USPS validation (90 % deliverable)
            if random.random() < 0.10:
                findings.append("Address flagged as non-deliverable by USPS")
                risk_score = 20

            # Simulate utility record match (85 % success)
            if random.random() < 0.15:
                findings.append("No utility records found at provided address")
                risk_score = max(risk_score, 15)

        status = "PASS" if risk_score == 0 else "FLAG"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings if findings else ["Current address verified successfully"],
            "metadata": {
                "provider": "USPS_AddressValidation_API",
                "address_checked": address,
                "deliverable": risk_score == 0,
            },
        }
