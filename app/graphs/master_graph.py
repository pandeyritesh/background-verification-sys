"""Master LangGraph orchestrator — coordinates all verification sub-graphs.

Flow:
    START → [identity, criminal, financial] (parallel) → aggregate → risk score → report → persist → END
"""

from __future__ import annotations

import asyncio
from typing import Any

from langgraph.graph import StateGraph, END

from app.graphs.state import VerificationState
from app.graphs.identity_graph import run_identity_verification
from app.graphs.criminal_graph import run_criminal_verification
from app.graphs.financial_graph import run_financial_verification
from app.services.risk_engine import RiskEngine
from app.services.openai_service import OpenAIService
from app.core.logging import log_event


# ──────────────────────────────────────────────
# Node functions
# ──────────────────────────────────────────────

async def parallel_verification_node(state: VerificationState) -> dict[str, Any]:
    """Fan-out: run identity, criminal and financial graphs in parallel."""
    log_event("Workflow Started", request_id=state.get("request_id", ""))

    identity_task = run_identity_verification(state)
    criminal_task = run_criminal_verification(state)
    financial_task = run_financial_verification(state)

    identity_res, criminal_res, financial_res = await asyncio.gather(
        identity_task, criminal_task, financial_task,
    )

    return {
        **identity_res,
        **criminal_res,
        **financial_res,
    }


async def aggregate_results_node(state: VerificationState) -> dict[str, Any]:
    """Fan-in: combine results from all sub-graphs into a single structure."""
    aggregated: dict[str, Any] = {
        "identity": state.get("identity_results", {}),
        "criminal": state.get("criminal_results", {}),
        "financial": state.get("financial_results", {}),
    }
    return {"aggregated_results": aggregated}


async def risk_scoring_node(state: VerificationState) -> dict[str, Any]:
    """Compute deterministic risk score from aggregated results."""
    engine = RiskEngine()
    all_results: list[dict[str, Any]] = []

    for _category, agents in state.get("aggregated_results", {}).items():
        if isinstance(agents, dict):
            all_results.extend(agents.values())

    risk = engine.compute(all_results)
    return {
        "risk_score": risk["risk_score"],
        "risk_level": risk["risk_level"],
    }


async def report_generation_node(state: VerificationState) -> dict[str, Any]:
    """Generate an AI-powered verification report via OpenAI."""
    service = OpenAIService()
    report = await service.generate_report(
        candidate_data=state.get("candidate_data", {}),
        verification_results=state.get("aggregated_results", {}),
        risk_score=state.get("risk_score", 0),
        risk_level=state.get("risk_level", "LOW"),
    )
    log_event("Report Generated", request_id=state.get("request_id", ""))
    return {"report": report}


async def persistence_node(state: VerificationState) -> dict[str, Any]:
    """Placeholder node — actual DB persistence is handled by VerificationService.

    This node simply marks the workflow as complete inside the graph.
    """
    log_event("Workflow Completed", request_id=state.get("request_id", ""))
    return {}


# ──────────────────────────────────────────────
# Graph construction
# ──────────────────────────────────────────────

def build_master_graph() -> StateGraph:
    """Build and compile the master verification workflow graph.

    Returns:
        A compiled LangGraph ``StateGraph`` ready for invocation.
    """
    graph = StateGraph(VerificationState)

    # Add nodes
    graph.add_node("parallel_verification", parallel_verification_node)
    graph.add_node("aggregate_results", aggregate_results_node)
    graph.add_node("risk_scoring", risk_scoring_node)
    graph.add_node("report_generation", report_generation_node)
    graph.add_node("persistence", persistence_node)

    # Define edges (sequential after parallel fan-out/fan-in)
    graph.set_entry_point("parallel_verification")
    graph.add_edge("parallel_verification", "aggregate_results")
    graph.add_edge("aggregate_results", "risk_scoring")
    graph.add_edge("risk_scoring", "report_generation")
    graph.add_edge("report_generation", "persistence")
    graph.add_edge("persistence", END)

    return graph.compile()


# Module-level compiled graph (singleton)
master_graph = build_master_graph()
