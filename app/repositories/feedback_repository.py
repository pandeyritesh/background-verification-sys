"""Repository for VerificationFeedback CRUD operations."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.models import VerificationFeedback


class FeedbackRepository:
    """Async repository for managing VerificationFeedback records."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize with an async database session."""
        self._session = session

    async def create(
        self,
        request_id: uuid.UUID,
        feedback: str,
    ) -> VerificationFeedback:
        """Create a new feedback record."""
        record = VerificationFeedback(
            id=uuid.uuid4(),
            request_id=request_id,
            feedback=feedback,
        )
        self._session.add(record)
        await self._session.flush()
        return record

    async def get_by_request_id(
        self,
        request_id: uuid.UUID,
    ) -> list[VerificationFeedback]:
        """Return all feedback entries for a verification request."""
        stmt = (
            select(VerificationFeedback)
            .where(VerificationFeedback.request_id == request_id)
            .order_by(VerificationFeedback.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
