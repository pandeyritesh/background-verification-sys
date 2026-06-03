"""Test repository layer."""

import pytest
import uuid
from app.repositories.verification_repository import VerificationRepository
from app.repositories.execution_repository import ExecutionRepository


@pytest.mark.asyncio
async def test_verification_repository_create(db_session):
    repo = VerificationRepository(db_session)
    request = await repo.create("Jane Doe", {"email": "jane@example.com"})
    
    assert request.candidate_name == "Jane Doe"
    assert isinstance(request.id, uuid.UUID)
    
    fetched = await repo.get_by_id(request.id)
    assert fetched.candidate_name == "Jane Doe"


@pytest.mark.asyncio
async def test_execution_repository_versioning(db_session):
    repo = ExecutionRepository(db_session)
    req_id = uuid.uuid4()
    
    await repo.create(req_id, "AgentA", "identity", {"res": 1}, execution_version=1)
    await repo.create(req_id, "AgentB", "criminal", {"res": 2}, execution_version=2)
    
    latest_v = await repo.get_latest_version(req_id)
    assert latest_v == 2
    
    latest_execs = await repo.get_latest_executions(req_id)
    assert len(latest_execs) == 1
    assert latest_execs[0].agent_name == "AgentB"
