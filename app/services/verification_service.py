"""Verification service — orchestrates workflow execution, feedback re-processing, and persistence."""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from app.agents.feedback_agent import FeedbackAgent
from app.core.logging import log_event
from app.graphs.master_graph import master_graph
from app.graphs.identity_graph import IDENTITY_AGENTS
from app.graphs.criminal_graph import CRIMINAL_AGENTS
from app.graphs.financial_graph import FINANCIAL_AGENTS
from app.repositories.audit_repository import AuditRepository
from app.repositories.execution_repository import ExecutionRepository
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.report_repository import ReportRepository
from app.repositories.verification_repository import VerificationRepository
from app.services.openai_service import OpenAIService
from app.services.risk_engine import RiskEngine


# Build agent registry — maps agent_name → (agent instance, category)
_ALL_AGENTS = (
    [(a, "identity") for a in IDENTITY_AGENTS]
    + [(a, "criminal") for a in CRIMINAL_AGENTS]
    + [(a, "financial") for a in FINANCIAL_AGENTS]
)
AGENT_REGISTRY: dict[str, tuple[Any, str]] = {
    agent.agent_name: (agent, cat) for agent, cat in _ALL_AGENTS
}


class VerificationService:
    """High-level service coordinating the full verification lifecycle.

    Responsibilities:
    * Create verification requests
    * Trigger full workflow execution via LangGraph
    * Persist execution results, reports, and audit logs
    * Process user feedback and selectively re-execute affected agents
    """

    def __init__(
        self,
        verification_repo: VerificationRepository,
        execution_repo: ExecutionRepository,
        report_repo: ReportRepository,
        feedback_repo: FeedbackRepository,
        audit_repo: AuditRepository,
        openai_service: OpenAIService,
        risk_engine: RiskEngine,
    ) -> None:
        """Initialize with all required repositories and services."""
        self._verification_repo = verification_repo
        self._execution_repo = execution_repo
        self._report_repo = report_repo
        self._feedback_repo = feedback_repo
        self._audit_repo = audit_repo
        self._openai_service = openai_service
        self._risk_engine = risk_engine

    # ──────────────────────────────────────────
    # Create
    # ──────────────────────────────────────────

    async def create_verification(
        self,
        candidate_name: str,
        candidate_data: dict[str, Any],
    ) -> Any:
        """Create a new verification request record."""
        request = await self._verification_repo.create(candidate_name, candidate_data)
        await self._audit_repo.log(
            request_id=request.id,
            action="VERIFICATION_CREATED",
            details={"candidate_name": candidate_name},
        )
        return request

    # ──────────────────────────────────────────
    # Execute (full workflow)
    # ──────────────────────────────────────────

    async def execute_verification(self, request_id: uuid.UUID) -> dict[str, Any]:
        """Execute the full verification workflow via LangGraph.

        Returns a summary dict with execution results, risk score, and report.
        """
        request = await self._verification_repo.get_by_id(request_id)
        if not request:
            raise ValueError(f"Verification request {request_id} not found")

        await self._verification_repo.update_status(request_id, "IN_PROGRESS")

        latest_version = await self._execution_repo.get_latest_version(request_id)
        new_version = latest_version + 1

        log_event("Workflow Started", request_id=str(request_id), version=new_version)

        # Run master graph
        initial_state = {
            "request_id": str(request_id),
            "candidate_data": request.candidate_data,
            "execution_version": new_version,
        }

        final_state = await master_graph.ainvoke(initial_state)

        # Persist execution results
        executions = await self._persist_executions(
            request_id, final_state, new_version,
        )

        # Persist report
        report = final_state.get("report", {})
        risk_score = final_state.get("risk_score", 0)
        risk_level = final_state.get("risk_level", "LOW")

        await self._report_repo.create(
            request_id=request_id,
            report_json=report,
            risk_score=risk_score,
            risk_level=risk_level,
            execution_version=new_version,
        )

        await self._verification_repo.update_status(request_id, "COMPLETED")

        await self._audit_repo.log(
            request_id=request_id,
            action="VERIFICATION_COMPLETED",
            details={
                "execution_version": new_version,
                "risk_score": risk_score,
                "risk_level": risk_level,
            },
        )

        log_event("Workflow Completed", request_id=str(request_id), version=new_version)

        return {
            "request_id": request_id,
            "status": "COMPLETED",
            "execution_version": new_version,
            "executions": executions,
            "risk_score": risk_score,
            "risk_level": risk_level,
        }

    # ──────────────────────────────────────────
    # Feedback
    # ──────────────────────────────────────────

    async def submit_feedback(
        self,
        request_id: uuid.UUID,
        feedback_text: str,
    ) -> dict[str, Any]:
        """Store feedback and classify affected agents via the FeedbackAgent."""
        request = await self._verification_repo.get_by_id(request_id)
        if not request:
            raise ValueError(f"Verification request {request_id} not found")

        feedback_record = await self._feedback_repo.create(request_id, feedback_text)

        feedback_agent = FeedbackAgent()
        classification = await feedback_agent.classify_feedback(feedback_text)

        await self._audit_repo.log(
            request_id=request_id,
            action="FEEDBACK_SUBMITTED",
            details={
                "feedback": feedback_text,
                "affected_agents": classification.get("affected_agents", []),
            },
        )

        return {
            "id": feedback_record.id,
            "request_id": request_id,
            "feedback": feedback_text,
            "affected_agents": classification.get("affected_agents", []),
            "created_at": feedback_record.created_at,
        }

    # ──────────────────────────────────────────
    # Rerun (selective re-execution)
    # ──────────────────────────────────────────

    async def rerun_verification(self, request_id: uuid.UUID) -> dict[str, Any]:
        """Re-execute only affected agents based on latest feedback.

        Workflow:
        1. Load previous execution results.
        2. Get latest feedback → classify affected agents.
        3. Execute ONLY affected agents.
        4. Preserve unaffected results.
        5. Recompute risk score.
        6. Regenerate report.
        7. Create new execution version.
        """
        request = await self._verification_repo.get_by_id(request_id)
        if not request:
            raise ValueError(f"Verification request {request_id} not found")

        # Get latest feedback
        feedbacks = await self._feedback_repo.get_by_request_id(request_id)
        if not feedbacks:
            raise ValueError("No feedback found for this request")

        latest_feedback = feedbacks[0]  # already ordered desc

        # Classify affected agents
        feedback_agent = FeedbackAgent()
        classification = await feedback_agent.classify_feedback(latest_feedback.feedback)
        affected_agents = classification.get("affected_agents", [])

        if not affected_agents:
            raise ValueError("No agents identified for re-execution")

        log_event(
            "Reexecution Started",
            request_id=str(request_id),
            affected_agents=affected_agents,
        )

        # Load previous executions (latest version)
        prev_executions = await self._execution_repo.get_latest_executions(request_id)
        prev_results: dict[str, dict[str, Any]] = {
            ex.agent_name: ex.result_json for ex in prev_executions if ex.result_json
        }

        latest_version = await self._execution_repo.get_latest_version(request_id)
        new_version = latest_version + 1

        # Re-execute only affected agents in parallel
        rerun_tasks = []
        for agent_name in affected_agents:
            if agent_name in AGENT_REGISTRY:
                agent_instance, _cat = AGENT_REGISTRY[agent_name]
                rerun_tasks.append(agent_instance.execute(request.candidate_data))

        new_results_list = await asyncio.gather(*rerun_tasks)

        # Merge: update affected, preserve unaffected
        new_results_by_name: dict[str, dict[str, Any]] = {}
        for result in new_results_list:
            new_results_by_name[result["agent_name"]] = result

        merged: dict[str, dict[str, Any]] = {}
        for agent_name in AGENT_REGISTRY:
            if agent_name in new_results_by_name:
                merged[agent_name] = new_results_by_name[agent_name]
            elif agent_name in prev_results:
                merged[agent_name] = prev_results[agent_name]

        # Recompute risk
        all_results = list(merged.values())
        risk = self._risk_engine.compute(all_results)

        # Regenerate report
        aggregated = self._categorize_results(merged)
        report = await self._openai_service.generate_report(
            candidate_data=request.candidate_data,
            verification_results=aggregated,
            risk_score=risk["risk_score"],
            risk_level=risk["risk_level"],
        )

        # Persist new version executions
        executions = []
        for agent_name, result in merged.items():
            _agent, category = AGENT_REGISTRY.get(agent_name, (None, "unknown"))
            ex = await self._execution_repo.create(
                request_id=request_id,
                agent_name=agent_name,
                category=category,
                result_json=result,
                status=result.get("status", "COMPLETED"),
                execution_version=new_version,
            )
            executions.append(ex)

        # Persist new report
        await self._report_repo.create(
            request_id=request_id,
            report_json=report,
            risk_score=risk["risk_score"],
            risk_level=risk["risk_level"],
            execution_version=new_version,
        )

        await self._audit_repo.log(
            request_id=request_id,
            action="REEXECUTION_COMPLETED",
            details={
                "execution_version": new_version,
                "rerun_agents": affected_agents,
                "risk_score": risk["risk_score"],
                "risk_level": risk["risk_level"],
            },
        )

        return {
            "request_id": request_id,
            "status": "COMPLETED",
            "execution_version": new_version,
            "rerun_agents": affected_agents,
            "executions": executions,
            "risk_score": risk["risk_score"],
            "risk_level": risk["risk_level"],
        }

    # ──────────────────────────────────────────
    # Helpers
    # ──────────────────────────────────────────

    async def _persist_executions(
        self,
        request_id: uuid.UUID,
        final_state: dict[str, Any],
        version: int,
    ) -> list[Any]:
        """Persist individual agent execution records from the graph state."""
        executions = []
        for category in ("identity_results", "criminal_results", "financial_results"):
            cat_label = category.replace("_results", "")
            for agent_name, result in final_state.get(category, {}).items():
                ex = await self._execution_repo.create(
                    request_id=request_id,
                    agent_name=agent_name,
                    category=cat_label,
                    result_json=result,
                    status=result.get("status", "COMPLETED"),
                    execution_version=version,
                )
                executions.append(ex)
        return executions

    @staticmethod
    def _categorize_results(
        merged: dict[str, dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        """Categorize flat agent results into identity / criminal / financial buckets."""
        categorized: dict[str, dict[str, Any]] = {
            "identity": {},
            "criminal": {},
            "financial": {},
        }
        for agent_name, result in merged.items():
            if agent_name in AGENT_REGISTRY:
                _agent, category = AGENT_REGISTRY[agent_name]
                categorized[category][agent_name] = result
        return categorized
