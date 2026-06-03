"""Criminal verification sub-graph — fan-out / fan-in for 5 criminal agents."""

from __future__ import annotations

import asyncio
from typing import Any

from app.agents.criminal.federal_criminal_check import FederalCriminalCheckAgent
from app.agents.criminal.state_criminal_check import StateCriminalCheckAgent
from app.agents.criminal.county_records_check import CountyRecordsCheckAgent
from app.agents.criminal.interpol_verification import InterpolVerificationAgent
from app.graphs.state import VerificationState


CRIMINAL_AGENTS = [
    FederalCriminalCheckAgent(),
    StateCriminalCheckAgent(),
    CountyRecordsCheckAgent(),
    InterpolVerificationAgent(),
]


async def run_criminal_verification(state: VerificationState) -> dict[str, Any]:
    """Execute all criminal agents in parallel (fan-out / fan-in).

    Args:
        state: Current workflow state containing candidate_data.

    Returns:
        Dict with ``criminal_results`` mapping agent names to their results.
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
        for agent in CRIMINAL_AGENTS
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    criminal_results: dict[str, Any] = {}
    for agent, result in zip(CRIMINAL_AGENTS, results):
        if isinstance(result, Exception):
            criminal_results[agent.agent_name] = {
                "agent_name": agent.agent_name,
                "status": "ERROR",
                "risk_score": 0,
                "findings": [f"Execution error: {result}"],
                "metadata": {"error": str(result)},
            }
        else:
            criminal_results[agent.agent_name] = result

    return {"criminal_results": criminal_results}
