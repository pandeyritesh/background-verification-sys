"""DOB Verification Agent — validates the candidate's date of birth."""

from __future__ import annotations

import random
from datetime import datetime
from typing import Any

from app.agents.base import BaseAgent


class DOBVerificationAgent(BaseAgent):
    """Validates candidate date of birth against official records."""

    agent_name: str = "DOBVerificationAgent"
    category: str = "identity"
    dependencies: list[str] = ["NameValidationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate DOB verification against vital records providers.

        Checks performed:
        * Format validation (YYYY-MM-DD)
        * Age reasonability check (18-100)
        * Cross-reference with SSA death index
        """
        dob_str = candidate_data.get("date_of_birth", "")
        findings: list[str] = []
        risk_score = 0

        # Format check
        try:
            dob = datetime.strptime(dob_str, "%Y-%m-%d")
            age = (datetime.now() - dob).days // 365
            if age < 18 or age > 100:
                findings.append(f"Age {age} outside expected range (18–100)")
                risk_score = 30
        except (ValueError, TypeError):
            findings.append("Invalid date of birth format — expected YYYY-MM-DD")
            risk_score = 30

        # Simulate death index match (2 % chance)
        if random.random() < 0.02:
            findings.append("SSA Death Master File match detected")
            risk_score = max(risk_score, 30)

        status = "PASS" if risk_score == 0 else "FLAG"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings if findings else ["Date of birth verified successfully"],
            "metadata": {
                "provider": "VitalRecords_API",
                "dob_checked": dob_str,
            },
        }
