"""Feedback Agent — uses OpenAI to classify feedback into affected agents."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logging import log_event
from app.prompts.feedback_prompts import FEEDBACK_CLASSIFICATION_PROMPT


ALL_AGENT_NAMES: list[str] = [
    # Identity
    "NameValidationAgent",
    "DOBVerificationAgent",
    "AddressVerificationAgent",
    "GovernmentIDValidationAgent",
    "AddressHistoryVerificationAgent",
    # Criminal
    "FederalCriminalCheckAgent",
    "StateCriminalCheckAgent",
    "CountyRecordsCheckAgent",
    "InterpolVerificationAgent",
    # Financial
    "CreditVerificationAgent",
    "FraudDetectionAgent",
    "SanctionsScreeningAgent",
    "BankruptcyCheckAgent",
    "PEPScreeningAgent",
    "AdverseMediaAgent",
]


class FeedbackAgent:
    """Analyzes user feedback and determines which verification agents are affected.

    Uses OpenAI to parse natural-language feedback and map it to the specific
    agent names whose results should be re-executed.
    """

    def __init__(self) -> None:
        """Initialize the OpenAI async client."""
        self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self._model = settings.OPENAI_MODEL

    async def classify_feedback(self, feedback: str) -> dict[str, Any]:
        """Classify feedback and return the list of affected agent names.

        Args:
            feedback: Natural-language feedback from the user.

        Returns:
            Dict with key ``affected_agents`` containing a list of agent name strings.
        """
        log_event("Feedback Received", feedback=feedback)

        prompt = FEEDBACK_CLASSIFICATION_PROMPT.format(
            agent_list=json.dumps(ALL_AGENT_NAMES, indent=2),
            feedback=feedback,
        )

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a precise classifier. Return ONLY valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.0,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content or "{}"
            result = json.loads(content)

            # Validate agent names
            affected = [
                name for name in result.get("affected_agents", [])
                if name in ALL_AGENT_NAMES
            ]

            log_event(
                "Feedback Classified",
                affected_agents=affected,
                feedback=feedback,
            )

            return {"affected_agents": affected}

        except Exception as exc:
            log_event("Feedback Classification Failed", error=str(exc))
            return {"affected_agents": [], "error": str(exc)}
