"""Repository for VerificationReport CRUD operations."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.models import VerificationReport


class ReportRepository:
    """Async repository for managing VerificationReport records."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize with an async database session."""
        self._session = session

    async def create(
        self,
        request_id: uuid.UUID,
        report_json: dict[str, Any],
        risk_score: int,
        risk_level: str,
        execution_version: int = 1,
    ) -> VerificationReport:
        """Create a new report record."""
        report = VerificationReport(
            id=uuid.uuid4(),
            request_id=request_id,
            report_json=report_json,
            risk_score=risk_score,
            risk_level=risk_level,
            execution_version=execution_version,
        )
        self._session.add(report)
        await self._session.flush()
        return report

    async def get_latest_by_request_id(
        self,
        request_id: uuid.UUID,
    ) -> VerificationReport | None:
        """Return the latest report for a verification request."""
        stmt = (
            select(VerificationReport)
            .where(VerificationReport.request_id == request_id)
            .order_by(VerificationReport.created_at.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
