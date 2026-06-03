"""Credit Verification Agent — checks the candidate's credit history."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class CreditVerificationAgent(BaseAgent):
    """Verifies credit history through major credit bureaus."""

    agent_name: str = "CreditVerificationAgent"
    category: str = "financial"
    dependencies: list[str] = ["NameValidationAgent", "AddressVerificationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate credit report retrieval from Experian, Equifax, TransUnion.

        Checks performed:
        * Credit score range assessment
        * Delinquent accounts detection
        * Collections and charge-offs
        * Credit utilization ratio
        """
        ssn = candidate_data.get("ssn", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate credit score
        credit_score = random.randint(300, 850)
        if credit_score < 580:
            findings.append(f"Poor credit score detected: {credit_score}")
            risk_score = 15
        elif credit_score < 670:
            findings.append(f"Fair credit score: {credit_score} — below average")
            risk_score = 5

        # Simulate delinquent accounts (12 %)
        if random.random() < 0.12:
            delinquent_count = random.randint(1, 4)
            findings.append(f"{delinquent_count} delinquent account(s) found on credit report")
            risk_score = max(risk_score, 10)

        # Simulate collections (8 %)
        if random.random() < 0.08:
            findings.append("Active collections account detected")
            risk_score = max(risk_score, 15)

        status = "PASS" if risk_score == 0 else "FLAG"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings if findings else ["Credit history verified — no adverse items"],
            "metadata": {
                "provider": "TriBureau_Credit_API",
                "credit_score": credit_score,
                "ssn_last_four": ssn[-4:] if len(ssn) >= 4 else "****",
            },
        }
