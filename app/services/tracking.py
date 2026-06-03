"""Helper function for agent execution tracking with database updates."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.execution_repository import ExecutionRepository


async def execute_agent_with_tracking(
    agent: Any,
    candidate_data: dict[str, Any],
    request_id: uuid.UUID,
    version: int,
    session: AsyncSession | None = None,
    lock: asyncio.Lock | None = None,
) -> dict[str, Any]:
    """Execute a verification agent while tracking status and timestamps in the DB."""
    # 1. Update status to RUNNING and set started_at if session is available
    if session:
        async with (lock or asyncio.Lock()):
            repo = ExecutionRepository(session)
            await repo.update_status_and_result(
                request_id=request_id,
                agent_name=agent.agent_name,
                execution_version=version,
                status="RUNNING",
                started_at=datetime.now(timezone.utc),
            )

    # 2. Run agent execution
    try:
        result = await agent.execute(candidate_data)
        status = result.get("status", "COMPLETED")
    except Exception as exc:
        status = "ERROR"
        result = {
            "agent_name": agent.agent_name,
            "status": "ERROR",
            "risk_score": 0,
            "findings": [f"Execution error: {exc}"],
            "metadata": {"error": str(exc)},
        }

    # 3. Update status to COMPLETED / ERROR / FAIL, set completed_at and result_json
    if session:
        async with (lock or asyncio.Lock()):
            repo = ExecutionRepository(session)
            await repo.update_status_and_result(
                request_id=request_id,
                agent_name=agent.agent_name,
                execution_version=version,
                status=status,
                completed_at=datetime.now(timezone.utc),
                result_json=result,
            )

    return result
