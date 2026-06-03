"""Repository for VerificationRequest CRUD operations."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.models import VerificationRequest


class VerificationRepository:
    """Async repository for managing VerificationRequest records."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize with an async database session."""
        self._session = session

    async def create(
        self,
        candidate_name: str,
        candidate_data: dict[str, Any],
        data_hash: str | None = None,
    ) -> VerificationRequest:
        """Create a new verification request."""
        request = VerificationRequest(
            id=uuid.uuid4(),
            candidate_name=candidate_name,
            candidate_data=candidate_data,
            status="PENDING",
            data_hash=data_hash,
        )
        self._session.add(request)
        await self._session.flush()
        return request

    async def get_by_id(self, request_id: uuid.UUID) -> VerificationRequest | None:
        """Retrieve a verification request by its ID."""
        stmt = select(VerificationRequest).where(VerificationRequest.id == request_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_status(self, request_id: uuid.UUID, status: str) -> None:
        """Update the status of a verification request."""
        stmt = (
            update(VerificationRequest)
            .where(VerificationRequest.id == request_id)
            .values(status=status)
        )
        await self._session.execute(stmt)
        await self._session.flush()

