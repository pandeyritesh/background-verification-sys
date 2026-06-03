"""OpenAI service for report generation and text analysis."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logging import log_event
from app.prompts.report_prompts import REPORT_GENERATION_PROMPT, SUMMARIZE_FINDINGS_PROMPT


class OpenAIService:
    """Wraps the OpenAI API for report generation, feedback classification, and summarization."""

    def __init__(self) -> None:
        """Initialize the async OpenAI client."""
        self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self._model = settings.OPENAI_MODEL

    async def generate_report(
        self,
        candidate_data: dict[str, Any],
        verification_results: dict[str, Any],
        risk_score: int,
        risk_level: str,
    ) -> dict[str, Any]:
        """Generate a structured verification report using OpenAI.

        Args:
            candidate_data: The candidate's personal information.
            verification_results: Aggregated results from all agents.
            risk_score: Computed deterministic risk score.
            risk_level: Computed risk level (LOW / MEDIUM / HIGH).

        Returns:
            A structured report dict.
        """
        log_event("Report Generation Started")

        prompt = REPORT_GENERATION_PROMPT.format(
            candidate_data=json.dumps(candidate_data, indent=2),
            verification_results=json.dumps(verification_results, indent=2),
            risk_score=risk_score,
            risk_level=risk_level,
        )

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert background verification report generator. Return ONLY valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content or "{}"
            report = json.loads(content)

            # Ensure risk score and level are consistent
            report["risk_score"] = risk_score
            report["risk_level"] = risk_level

            log_event("Report Generated", risk_score=risk_score, risk_level=risk_level)
            return report

        except Exception as exc:
            log_event("Report Generation Failed", error=str(exc))
            # Fallback report structure
            return self._build_fallback_report(
                candidate_data, verification_results, risk_score, risk_level, str(exc),
            )

    async def summarize_findings(self, findings: list[str]) -> str:
        """Summarize a list of findings into a professional paragraph.

        Args:
            findings: List of finding strings from agents.

        Returns:
            A single summary paragraph.
        """
        prompt = SUMMARIZE_FINDINGS_PROMPT.format(findings=json.dumps(findings, indent=2))

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a concise report writer.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
            )
            return response.choices[0].message.content or "Summary unavailable."
        except Exception:
            return "Summary generation failed — see individual findings for details."

    @staticmethod
    def _build_fallback_report(
        candidate_data: dict[str, Any],
        verification_results: dict[str, Any],
        risk_score: int,
        risk_level: str,
        error: str,
    ) -> dict[str, Any]:
        """Build a minimal report when OpenAI is unavailable."""
        all_findings: list[dict[str, Any]] = []
        for category, agents in verification_results.items():
            if isinstance(agents, dict):
                for agent_name, result in agents.items():
                    if isinstance(result, dict):
                        for finding in result.get("findings", []):
                            all_findings.append({
                                "category": category,
                                "agent": agent_name,
                                "severity": "HIGH" if result.get("status") == "FAIL" else "MEDIUM",
                                "description": finding,
                            })

        return {
            "executive_summary": (
                f"Background verification completed for {candidate_data.get('full_name', 'Unknown')}. "
                f"Risk level: {risk_level} (score: {risk_score}). "
                f"Note: AI-enhanced analysis unavailable — {error}"
            ),
            "verification_status": {
                "identity": "COMPLETED",
                "criminal": "COMPLETED",
                "financial": "COMPLETED",
                "overall": "COMPLETED",
            },
            "risk_score": risk_score,
            "risk_level": risk_level,
            "findings": all_findings,
            "alerts": [],
            "recommendations": ["Manual review recommended due to AI service unavailability."],
        }
