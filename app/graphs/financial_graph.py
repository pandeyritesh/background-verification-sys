"""Financial verification sub-graph — fan-out / fan-in for 6 financial agents."""

from __future__ import annotations

import asyncio
from typing import Any

from app.agents.financial.credit_verification import CreditVerificationAgent
from app.agents.financial.fraud_detection import FraudDetectionAgent
from app.agents.financial.sanctions_screening import SanctionsScreeningAgent
from app.agents.financial.bankruptcy_check import BankruptcyCheckAgent
from app.agents.financial.pep_screening import PEPScreeningAgent
from app.agents.financial.adverse_media import AdverseMediaAgent
from app.graphs.state import VerificationState


FINANCIAL_AGENTS = [
    CreditVerificationAgent(),
    FraudDetectionAgent(),
    SanctionsScreeningAgent(),
    BankruptcyCheckAgent(),
    PEPScreeningAgent(),
    AdverseMediaAgent(),
]


async def run_financial_verification(state: VerificationState) -> dict[str, Any]:
    """Execute all financial agents in parallel (fan-out / fan-in).

    Args:
        state: Current workflow state containing candidate_data.

    Returns:
        Dict with ``financial_results`` mapping agent names to their results.
    """
    candidate_data = state["candidate_data"]
    import uuid
    from app.services.tracking import execute_agent_with_tracking

    req_id = state.get("request_id")
    request_id = uuid.UUID(req_id) if isinstance(req_id, str) else req_id
    version = state.get("execution_version", 1)
    session = state.get("db_session")
    lock = state.get("db_lock")

    tasks = [
        execute_agent_with_tracking(
            agent=agent,
            candidate_data=candidate_data,
            request_id=request_id,
            version=version,
            session=session,
            lock=lock,
        )
        for agent in FINANCIAL_AGENTS
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    financial_results: dict[str, Any] = {}
    for agent, result in zip(FINANCIAL_AGENTS, results):
        if isinstance(result, Exception):
            financial_results[agent.agent_name] = {
                "agent_name": agent.agent_name,
                "status": "ERROR",
                "risk_score": 0,
                "findings": [f"Execution error: {result}"],
                "metadata": {"error": str(result)},
            }
        else:
            financial_results[agent.agent_name] = result

    return {"financial_results": financial_results}
