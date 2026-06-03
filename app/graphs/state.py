"""Strongly-typed LangGraph state definition for the verification workflow."""

from __future__ import annotations

from typing import Any, TypedDict


class VerificationState(TypedDict, total=False):
    """State flowing through the LangGraph verification workflow.

    Attributes:
        request_id: Unique identifier for this verification request.
        candidate_data: Candidate personal data to verify.
        identity_results: Results from identity verification agents.
        criminal_results: Results from criminal verification agents.
        financial_results: Results from financial verification agents.
        aggregated_results: Combined results from all categories.
        risk_score: Deterministic risk score (0-100+).
        risk_level: Risk level (LOW / MEDIUM / HIGH).
        report: Generated verification report.
        feedback: User feedback text (if applicable).
        execution_version: Version number of this execution.
    """

    request_id: str
    candidate_data: dict[str, Any]
    identity_results: dict[str, Any]
    criminal_results: dict[str, Any]
    financial_results: dict[str, Any]
    aggregated_results: dict[str, Any]
    risk_score: int
    risk_level: str
    report: dict[str, Any]
    feedback: str
    execution_version: int
    db_session: Any
    db_lock: Any
