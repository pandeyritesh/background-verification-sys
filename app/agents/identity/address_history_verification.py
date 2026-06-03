"""Address History Verification Agent — validates previous addresses."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class AddressHistoryVerificationAgent(BaseAgent):
    """Validates candidate's address history against credit bureau records."""

    agent_name: str = "AddressHistoryVerificationAgent"
    category: str = "identity"
    dependencies: list[str] = ["AddressVerificationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate address history verification via credit bureau data.

        Checks performed:
        * Number of addresses in last 7 years
        * Frequency of moves (stability indicator)
        * Gaps in recorded address history
        """
        address_history: list[str] = candidate_data.get("address_history", [])
        findings: list[str] = []
        risk_score = 0

        if not address_history:
            findings.append("No address history provided — unable to verify residential stability")
            risk_score = 15
        else:
            # Frequency-of-moves check
            if len(address_history) > 5:
                findings.append(f"High mobility detected — {len(address_history)} addresses in history")
                risk_score = 10

            # Simulate gap detection (15 %)
            if random.random() < 0.15:
                findings.append("Gap detected in address history (possible unreported period)")
                risk_score = max(risk_score, 15)

            # Simulate mismatch with credit bureau (8 %)
            if random.random() < 0.08:
                findings.append("Address history does not fully match credit bureau records")
                risk_score = max(risk_score, 20)

        status = "PASS" if risk_score == 0 else "FLAG"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings if findings else ["Address history verified successfully"],
            "metadata": {
                "provider": "CreditBureau_AddressHistory_API",
                "addresses_checked": len(address_history),
            },
        }
