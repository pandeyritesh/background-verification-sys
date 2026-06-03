"""Identity verification sub-graph — fan-out / fan-in for 5 identity agents."""

from __future__ import annotations

import asyncio
from typing import Any

from app.agents.identity.name_validation import NameValidationAgent
from app.agents.identity.dob_verification import DOBVerificationAgent
from app.agents.identity.address_verification import AddressVerificationAgent
from app.agents.identity.government_id_validation import GovernmentIDValidationAgent
from app.agents.identity.address_history_verification import AddressHistoryVerificationAgent
from app.graphs.state import VerificationState


IDENTITY_AGENTS = [
    NameValidationAgent(),
    DOBVerificationAgent(),
    AddressVerificationAgent(),
    GovernmentIDValidationAgent(),
    AddressHistoryVerificationAgent(),
]


async def run_identity_verification(state: VerificationState) -> dict[str, Any]:
    """Execute all identity agents in parallel (fan-out / fan-in).

    Args:
        state: Current workflow state containing candidate_data.

    Returns:
        Dict with ``identity_results`` mapping agent names to their results.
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
        for agent in IDENTITY_AGENTS
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    identity_results: dict[str, Any] = {}
    for agent, result in zip(IDENTITY_AGENTS, results):
        if isinstance(result, Exception):
            identity_results[agent.agent_name] = {
                "agent_name": agent.agent_name,
                "status": "ERROR",
                "risk_score": 0,
                "findings": [f"Execution error: {result}"],
                "metadata": {"error": str(result)},
            }
        else:
            identity_results[agent.agent_name] = result

    return {"identity_results": identity_results}
