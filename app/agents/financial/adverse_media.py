"""Adverse Media Agent — scans news and media for negative mentions."""

from __future__ import annotations

import random
from typing import Any

from app.agents.base import BaseAgent


class AdverseMediaAgent(BaseAgent):
    """Scans global news and media sources for adverse mentions of the candidate."""

    agent_name: str = "AdverseMediaAgent"
    category: str = "financial"
    dependencies: list[str] = ["NameValidationAgent"]

    async def _verify(self, candidate_data: dict[str, Any]) -> dict[str, Any]:
        """Simulate adverse media screening via news aggregation APIs.

        Sources scanned:
        * Major international news outlets
        * Financial crime databases
        * Legal proceedings databases
        * Social media sentinel monitoring
        """
        full_name = candidate_data.get("full_name", "")
        findings: list[str] = []
        risk_score = 0

        # Simulate adverse media hit (10 %)
        if random.random() < 0.10:
            topic = random.choice([
                "Financial fraud allegation in news media",
                "Involvement in regulatory enforcement action",
                "Subject of investigative journalism report",
                "Named in corporate misconduct proceedings",
            ])
            findings.append(f"Adverse media detected: {topic}")
            risk_score = 10
            status = "FLAG"
        else:
            findings.append("No adverse media detected across monitored sources")
            status = "PASS"

        return {
            "agent_name": self.agent_name,
            "status": status,
            "risk_score": risk_score,
            "findings": findings,
            "metadata": {
                "provider": "AdverseMedia_Aggregator_API",
                "candidate_name": full_name,
                "sources_scanned": 15000,
                "languages": ["English", "Spanish", "French", "German", "Chinese"],
            },
        }
