"""Test API endpoints."""

import pytest
import uuid


@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_create_verification(client, sample_candidate_data):
    payload = {
        "candidate_name": "John Doe",
        "candidate_data": sample_candidate_data
    }
    response = await client.post("/api/v1/verifications", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["candidate_name"] == "John Doe"
    assert "id" in data


@pytest.mark.asyncio
async def test_get_verification_not_found(client):
    fake_id = str(uuid.uuid4())
    response = await client.get(f"/api/v1/verifications/{fake_id}")
    assert response.status_code == 404
