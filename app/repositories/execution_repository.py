"""Repository for VerificationExecution CRUD operations."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.models import VerificationExecution


class ExecutionRepository:
    """Async repository for managing VerificationExecution records."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize with an async database session."""
        self._session = session

    async def create(
        self,
        request_id: uuid.UUID,
        agent_name: str,
        category: str,
        result_json: dict[str, Any] | None,
        status: str = "COMPLETED",
        execution_version: int = 1,
        dependencies: list[str] | None = None,
    ) -> VerificationExecution:
        """Create a new execution record."""
        execution = VerificationExecution(
            id=uuid.uuid4(),
            request_id=request_id,
            agent_name=agent_name,
            category=category,
            status=status,
            result_json=result_json,
            started_at=datetime.now(timezone.utc) if status != "PENDING" else None,
            completed_at=datetime.now(timezone.utc) if status != "PENDING" else None,
            execution_version=execution_version,
            dependencies=dependencies or [],
        )
        self._session.add(execution)
        await self._session.flush()
        return execution

    async def create_pending(
        self,
        request_id: uuid.UUID,
        agent_name: str,
        category: str,
        execution_version: int,
        dependencies: list[str] | None = None,
    ) -> VerificationExecution:
        """Create a pending execution record before running the agent."""
        return await self.create(
            request_id=request_id,
            agent_name=agent_name,
            category=category,
            result_json=None,
            status="PENDING",
            execution_version=execution_version,
            dependencies=dependencies,
        )

    async def update_status_and_result(
        self,
        request_id: uuid.UUID,
        agent_name: str,
        execution_version: int,
        status: str,
        started_at: datetime | None = None,
        completed_at: datetime | None = None,
        result_json: dict[str, Any] | None = None,
    ) -> None:
        """Update status, timestamps, and results of an execution record."""
        from sqlalchemy import update
        stmt = (
            update(VerificationExecution)
            .where(
                VerificationExecution.request_id == request_id,
                VerificationExecution.agent_name == agent_name,
                VerificationExecution.execution_version == execution_version,
            )
            .values(
                status=status,
                **({"started_at": started_at} if started_at is not None else {}),
                **({"completed_at": completed_at} if completed_at is not None else {}),
                **({"result_json": result_json} if result_json is not None else {}),
            )
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def get_by_request_id(
        self,
        request_id: uuid.UUID,
        execution_version: int | None = None,
    ) -> list[VerificationExecution]:
        """Return all executions for a request, optionally filtered by version."""
        stmt = select(VerificationExecution).where(
            VerificationExecution.request_id == request_id
        )
        if execution_version is not None:
            stmt = stmt.where(VerificationExecution.execution_version == execution_version)
        stmt = stmt.order_by(VerificationExecution.started_at)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_latest_version(self, request_id: uuid.UUID) -> int:
        """Return the latest execution version number for a request."""
        stmt = (
            select(VerificationExecution.execution_version)
            .where(VerificationExecution.request_id == request_id)
            .order_by(VerificationExecution.execution_version.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        version = result.scalar_one_or_none()
        return version if version is not None else 0

    async def get_latest_executions(
        self,
        request_id: uuid.UUID,
    ) -> list[VerificationExecution]:
        """Return all executions for the latest version."""
        latest_version = await self.get_latest_version(request_id)
        if latest_version == 0:
            return []
        return await self.get_by_request_id(request_id, latest_version)
