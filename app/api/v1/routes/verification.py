"""Verification API routes."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db_session, get_verification_service
from app.schemas.verification import (
    AuditLogResponse,
    CreateVerificationRequest,
    ExecuteVerificationResponse,
    FeedbackRequest,
    FeedbackResponse,
    HealthResponse,
    ReportResponse,
    RerunResponse,
    VerificationRequestResponse,
)
from app.services.verification_service import VerificationService
from app.core.config import settings

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Service health check."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "service": settings.APP_NAME,
    }


@router.post(
    "/verifications",
    response_model=VerificationRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_verification(
    request: CreateVerificationRequest,
    service: VerificationService = Depends(get_verification_service),
):
    """Create a new verification request."""
    return await service.create_verification(
        candidate_name=request.candidate_name,
        candidate_data=request.candidate_data.model_dump(),
    )


@router.post("/verifications/{id}/execute", response_model=ExecuteVerificationResponse)
async def execute_verification(
    id: uuid.UUID,
    service: VerificationService = Depends(get_verification_service),
):
    """Trigger the LangGraph-based verification workflow."""
    try:
        return await service.execute_verification(id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/verifications/{id}", response_model=VerificationRequestResponse)
async def get_verification(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
):
    """Retrieve a verification request by ID."""
    from app.repositories.verification_repository import VerificationRepository
    repo = VerificationRepository(db)
    request = await repo.get_by_id(id)
    if not request:
        raise HTTPException(status_code=404, detail="Verification request not found")
    return request


@router.get("/verifications/{id}/report", response_model=ReportResponse)
async def get_report(
    id: uuid.UUID,
    service: VerificationService = Depends(get_verification_service),
):
    """Retrieve the latest report for a verification."""
    report = await service._report_repo.get_latest_by_request_id(id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.post("/verifications/{id}/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    id: uuid.UUID,
    request: FeedbackRequest,
    service: VerificationService = Depends(get_verification_service),
):
    """Submit feedback and identify affected agents."""
    try:
        return await service.submit_feedback(id, request.feedback)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/verifications/{id}/rerun", response_model=RerunResponse)
async def rerun_verification(
    id: uuid.UUID,
    service: VerificationService = Depends(get_verification_service),
):
    """Rerun only affected agents based on feedback."""
    try:
        return await service.rerun_verification(id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/verifications/{id}/audit", response_model=list[AuditLogResponse])
async def get_audit_logs(
    id: uuid.UUID,
    service: VerificationService = Depends(get_verification_service),
):
    """Retrieve audit logs for a verification request."""
    return await service._audit_repo.get_by_request_id(id)
