"""Pydantic V2 request and response schemas for the verification API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Request Schemas
# ──────────────────────────────────────────────

class CandidateData(BaseModel):
    """Candidate personal data submitted for verification."""

    full_name: str = Field(..., description="Candidate full legal name")
    date_of_birth: str = Field(..., description="Date of birth (YYYY-MM-DD)")
    ssn: str = Field(default="", description="Social Security Number")
    address: str = Field(default="", description="Current residential address")
    address_history: list[str] = Field(default_factory=list, description="Previous addresses")
    government_id: str = Field(default="", description="Government-issued ID number")
    government_id_type: str = Field(default="", description="Type of government ID")
    email: str = Field(default="", description="Email address")
    phone: str = Field(default="", description="Phone number")
    nationality: str = Field(default="", description="Nationality")


class CreateVerificationRequest(BaseModel):
    """Request body for creating a new verification request."""

    candidate_name: str = Field(..., min_length=1, max_length=255, description="Name of the candidate")
    candidate_data: CandidateData = Field(..., description="Candidate data for verification")


class FeedbackRequest(BaseModel):
    """Request body for submitting feedback on a verification."""

    feedback: str = Field(..., min_length=1, description="User feedback text")


# ──────────────────────────────────────────────
# Response Schemas
# ──────────────────────────────────────────────

class AgentResult(BaseModel):
    """Result from a single verification agent."""

    agent_name: str
    status: str
    risk_score: int = 0
    findings: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class VerificationRequestResponse(BaseModel):
    """Response for a verification request."""

    id: uuid.UUID
    candidate_name: str
    candidate_data: dict[str, Any]
    status: str
    data_hash: str | None = None
    data_integrity_valid: bool = True
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ExecutionResponse(BaseModel):
    """Response for a single verification execution."""

    id: uuid.UUID
    request_id: uuid.UUID
    agent_name: str
    category: str
    status: str
    result_json: dict[str, Any] | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    execution_version: int
    dependencies: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ExecuteVerificationResponse(BaseModel):
    """Response after triggering verification execution."""

    request_id: uuid.UUID
    status: str
    execution_version: int
    executions: list[ExecutionResponse]
    risk_score: int
    risk_level: str


class ReportResponse(BaseModel):
    """Response for a verification report."""

    id: uuid.UUID
    request_id: uuid.UUID
    report_json: dict[str, Any]
    risk_score: int
    risk_level: str
    execution_version: int
    created_at: datetime

    model_config = {"from_attributes": True}


class FeedbackResponse(BaseModel):
    """Response after submitting feedback."""

    id: uuid.UUID
    request_id: uuid.UUID
    feedback: str
    affected_agents: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class RerunResponse(BaseModel):
    """Response after triggering a rerun of affected agents."""

    request_id: uuid.UUID
    status: str
    execution_version: int
    rerun_agents: list[str]
    executions: list[ExecutionResponse]
    risk_score: int
    risk_level: str


class AuditLogResponse(BaseModel):
    """Response for an audit log entry."""

    id: uuid.UUID
    request_id: uuid.UUID
    action: str
    details: dict[str, Any] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    version: str
    service: str


class ErrorResponse(BaseModel):
    """Standard error response."""

    detail: str
    status_code: int

