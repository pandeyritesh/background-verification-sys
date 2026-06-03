"""FastAPI dependency injection providers."""

from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session_factory
from app.repositories.verification_repository import VerificationRepository
from app.repositories.execution_repository import ExecutionRepository
from app.repositories.report_repository import ReportRepository
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.audit_repository import AuditRepository
from app.services.openai_service import OpenAIService
from app.services.risk_engine import RiskEngine
from app.services.verification_service import VerificationService


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session and ensure cleanup."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_verification_repository(session: AsyncSession) -> VerificationRepository:
    """Return a VerificationRepository bound to the given session."""
    return VerificationRepository(session)


def get_execution_repository(session: AsyncSession) -> ExecutionRepository:
    """Return an ExecutionRepository bound to the given session."""
    return ExecutionRepository(session)


def get_report_repository(session: AsyncSession) -> ReportRepository:
    """Return a ReportRepository bound to the given session."""
    return ReportRepository(session)


def get_feedback_repository(session: AsyncSession) -> FeedbackRepository:
    """Return a FeedbackRepository bound to the given session."""
    return FeedbackRepository(session)


def get_audit_repository(session: AsyncSession) -> AuditRepository:
    """Return an AuditRepository bound to the given session."""
    return AuditRepository(session)


def get_openai_service() -> OpenAIService:
    """Return an OpenAIService instance."""
    return OpenAIService()


def get_risk_engine() -> RiskEngine:
    """Return a RiskEngine instance."""
    return RiskEngine()


def get_verification_service(
    session: AsyncSession = Depends(get_db_session),
) -> VerificationService:
    """Return a fully-wired VerificationService."""
    return VerificationService(
        verification_repo=get_verification_repository(session),
        execution_repo=get_execution_repository(session),
        report_repo=get_report_repository(session),
        feedback_repo=get_feedback_repository(session),
        audit_repo=get_audit_repository(session),
        openai_service=get_openai_service(),
        risk_engine=get_risk_engine(),
    )
