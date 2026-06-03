"""Test individual verification agents."""

import pytest
from app.agents.identity.name_validation import NameValidationAgent
from app.agents.identity.dob_verification import DOBVerificationAgent
from app.agents.criminal.federal_criminal_check import FederalCriminalCheckAgent
from app.agents.financial.credit_verification import CreditVerificationAgent


@pytest.mark.asyncio
async def test_name_validation_agent(sample_candidate_data):
    agent = NameValidationAgent()
    result = await agent.execute(sample_candidate_data)
    
    assert result["agent_name"] == "NameValidationAgent"
    assert result["status"] in ["PASS", "FLAG"]
    assert "risk_score" in result
    assert isinstance(result["findings"], list)
    assert len(result["findings"]) > 0


@pytest.mark.asyncio
async def test_dob_verification_agent(sample_candidate_data):
    agent = DOBVerificationAgent()
    result = await agent.execute(sample_candidate_data)
    
    assert result["agent_name"] == "DOBVerificationAgent"
    assert result["status"] in ["PASS", "FLAG"]
    assert result["metadata"]["dob_checked"] == "1990-01-01"


@pytest.mark.asyncio
async def test_federal_criminal_check_agent(sample_candidate_data):
    agent = FederalCriminalCheckAgent()
    result = await agent.execute(sample_candidate_data)
    
    assert result["agent_name"] == "FederalCriminalCheckAgent"
    assert result["status"] in ["PASS", "FAIL"]


@pytest.mark.asyncio
async def test_credit_verification_agent(sample_candidate_data):
    agent = CreditVerificationAgent()
    result = await agent.execute(sample_candidate_data)
    
    assert result["agent_name"] == "CreditVerificationAgent"
    assert "credit_score" in result["metadata"]
