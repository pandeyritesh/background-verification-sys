"""Deterministic risk scoring engine — no AI involved."""

from __future__ import annotations

from typing import Any


class RiskEngine:
    """Rule-based risk scoring engine.

    Computes a deterministic risk score from agent results using
    configurable rules. The score is NOT computed via AI.

    Rules:
        Identity mismatch → 30
        Criminal record   → 50
        Sanctions match   → 40
        PEP match         → 20
        Bankruptcy found  → 15
        Fraud indicator   → 25
        Adverse media     → 10

    Risk Levels:
        0–29  → LOW
        30–59 → MEDIUM
        60+   → HIGH
    """

    RULES: dict[str, int] = {
        "identity_mismatch": 30,
        "criminal_record": 50,
        "sanctions_match": 40,
        "pep_match": 20,
        "bankruptcy_found": 15,
        "fraud_indicator": 25,
        "adverse_media": 10,
    }

    # Map agent names to rule keys
    AGENT_RULE_MAP: dict[str, str] = {
        "NameValidationAgent": "identity_mismatch",
        "DOBVerificationAgent": "identity_mismatch",
        "AddressVerificationAgent": "identity_mismatch",
        "GovernmentIDValidationAgent": "identity_mismatch",
        "AddressHistoryVerificationAgent": "identity_mismatch",
        "FederalCriminalCheckAgent": "criminal_record",
        "StateCriminalCheckAgent": "criminal_record",
        "CountyRecordsCheckAgent": "criminal_record",
        "InterpolVerificationAgent": "criminal_record",
        "CreditVerificationAgent": "fraud_indicator",
        "FraudDetectionAgent": "fraud_indicator",
        "SanctionsScreeningAgent": "sanctions_match",
        "BankruptcyCheckAgent": "bankruptcy_found",
        "PEPScreeningAgent": "pep_match",
        "AdverseMediaAgent": "adverse_media",
    }

    def compute(self, agent_results: list[dict[str, Any]]) -> dict[str, Any]:
        """Compute risk score and level from a list of agent results.

        Args:
            agent_results: List of dicts returned by agents.

        Returns:
            Dict with ``risk_score`` (int) and ``risk_level`` (str).
        """
        triggered_rules: set[str] = set()
        risk_score = 0

        for result in agent_results:
            agent_name = result.get("agent_name", "")
            status = result.get("status", "PASS")

            if status in ("FAIL", "FLAG"):
                rule_key = self.AGENT_RULE_MAP.get(agent_name)
                if rule_key and rule_key not in triggered_rules:
                    triggered_rules.add(rule_key)
                    risk_score += self.RULES[rule_key]

        risk_level = self._level_from_score(risk_score)

        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "triggered_rules": list(triggered_rules),
        }

    @staticmethod
    def _level_from_score(score: int) -> str:
        """Map a numeric score to a risk level string."""
        if score >= 60:
            return "HIGH"
        if score >= 30:
            return "MEDIUM"
        return "LOW"
