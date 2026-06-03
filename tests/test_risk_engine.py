"""Test the deterministic risk scoring engine."""

import pytest
from app.services.risk_engine import RiskEngine


def test_risk_engine_logic():
    engine = RiskEngine()
    
    # Empty results should be LOW
    assert engine.compute([])["risk_level"] == "LOW"
    
    # Test high risk
    results = [
        {"agent_name": "FederalCriminalCheckAgent", "status": "FAIL"},
        {"agent_name": "SanctionsScreeningAgent", "status": "FAIL"},
    ]
    # criminal (50) + sanctions (40) = 90
    risk = engine.compute(results)
    assert risk["risk_score"] == 90
    assert risk["risk_level"] == "HIGH"
    
    # Test medium risk
    results = [
        {"agent_name": "NameValidationAgent", "status": "FLAG"},
    ]
    # identity (30)
    risk = engine.compute(results)
    assert risk["risk_score"] == 30
    assert risk["risk_level"] == "MEDIUM"


def test_rule_mapping():
    engine = RiskEngine()
    # Check that all agents are mapped
    from app.agents.feedback_agent import ALL_AGENT_NAMES
    for name in ALL_AGENT_NAMES:
        assert name in engine.AGENT_RULE_MAP
