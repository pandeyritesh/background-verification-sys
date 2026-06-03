"""Repository for AuditLog CRUD operations."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.models import AuditLog


class AuditRepository:
    """Async repository for managing AuditLog records."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize with an async database session."""
        self._session = session

    async def log(
        self,
        request_id: uuid.UUID,
        action: str,
        details: dict[str, Any] | None = None,
    ) -> AuditLog:
        """Create a new audit log entry."""
        entry = AuditLog(
            id=uuid.uuid4(),
            request_id=request_id,
            action=action,
            details=details or {},
        )
        self._session.add(entry)
        await self._session.flush()
        return entry

    async def get_by_request_id(
        self,
        request_id: uuid.UUID,
    ) -> list[AuditLog]:
        """Return all audit log entries for a verification request."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.request_id == request_id)
            .order_by(AuditLog.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
