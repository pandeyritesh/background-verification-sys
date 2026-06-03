"""Runnable demonstration script for the Background Verification System.

This script demonstrates:
1. Creating a verification request.
2. Running the initial verification workflow (Version 1).
3. Submitting feedback.
4. Classifying the feedback to determine affected agents.
5. Re-executing only the affected agents (Version 2) while preserving/caching others.
6. Simulating and displaying execution states: Running, Completed, Failed, Cached/Fresh.
"""

from __future__ import annotations

import asyncio
import sys
import os
import uuid
from datetime import datetime, timezone
from typing import Any
from unittest.mock import patch, AsyncMock

# Add current directory to path so imports work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.db.base import Base
from app.db.models.models import VerificationRequest, VerificationExecution, VerificationReport, AuditLog
from app.repositories.verification_repository import VerificationRepository
from app.repositories.execution_repository import ExecutionRepository
from app.repositories.report_repository import ReportRepository
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.audit_repository import AuditRepository
from app.services.openai_service import OpenAIService
from app.services.risk_engine import RiskEngine
from app.services.verification_service import VerificationService

# ──────────────────────────────────────────────────────────────────────
# ANSI Colors for Console Output
# ──────────────────────────────────────────────────────────────────────
CLR_HEADER = "\033[95m"
CLR_BLUE = "\033[94m"
CLR_CYAN = "\033[96m"
CLR_GREEN = "\033[92m"
CLR_YELLOW = "\033[93m"
CLR_RED = "\033[91m"
CLR_RESET = "\033[0m"
CLR_BOLD = "\033[1m"


def print_section(title: str):
    print(f"\n{CLR_HEADER}{CLR_BOLD}{'=' * 80}\n{title.center(80)}\n{'=' * 80}{CLR_RESET}")


# ──────────────────────────────────────────────────────────────────────
# Mock Implementations
# ──────────────────────────────────────────────────────────────────────

async def mock_classify_feedback(feedback_text: str) -> dict[str, Any]:
    """Mock FeedbackAgent.classify_feedback to avoid OpenAI API calls."""
    print(f"[{CLR_CYAN}Feedback Classification{CLR_RESET}] Analyzing feedback: '{feedback_text}'")
    feedback_lower = feedback_text.lower()
    affected = []
    if "address" in feedback_lower or "move" in feedback_lower:
        affected = ["AddressVerificationAgent", "AddressHistoryVerificationAgent"]
    elif "criminal" in feedback_lower or "arrest" in feedback_lower:
        affected = ["FederalCriminalCheckAgent"]
    elif "credit" in feedback_lower or "financial" in feedback_lower:
        affected = ["CreditVerificationAgent"]
    else:
        # Default to NameValidationAgent if unrecognized
        affected = ["NameValidationAgent"]
    
    print(f"[{CLR_CYAN}Feedback Classification{CLR_RESET}] Identified affected agents: {CLR_YELLOW}{affected}{CLR_RESET}")
    return {"affected_agents": affected}


async def mock_generate_report(
    candidate_data: dict[str, Any],
    verification_results: dict[str, Any],
    risk_score: int,
    risk_level: str,
) -> dict[str, Any]:
    """Mock OpenAIService.generate_report to avoid OpenAI API calls."""
    return {
        "executive_summary": (
            f"AI-Generated Summary: Background check for {candidate_data.get('full_name')} completed. "
            f"Overall risk level is {risk_level} (Score: {risk_score}/100)."
        ),
        "verification_status": {
            "identity": "COMPLETED",
            "criminal": "COMPLETED",
            "financial": "COMPLETED",
            "overall": "COMPLETED",
        },
        "risk_score": risk_score,
        "risk_level": risk_level,
        "findings": [
            {
                "category": category,
                "agent": agent_name,
                "findings": result.get("findings", []),
                "status": result.get("status"),
            }
            for category, agents in verification_results.items()
            for agent_name, result in agents.items()
        ],
        "alerts": [],
        "recommendations": ["Clear to proceed."] if risk_score < 30 else ["Manual review recommended."],
    }


# ──────────────────────────────────────────────────────────────────────
# Main Demonstration Workflow
# ──────────────────────────────────────────────────────────────────────

async def run_demo():
    print_section("STARTING BACKGROUND VERIFICATION DEMONSTRATION")
    
    # 1. Setup isolated memory database
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    
    # Sample candidate data
    candidate_info = {
        "full_name": "Alice Smith",
        "date_of_birth": "1988-11-23",
        "ssn": "999-01-4321",
        "address": "789 Pine St, Seattle, WA 98101",
        "address_history": ["101 Main St, Boston, MA 02108"],
        "government_id": "DL9876543",
        "government_id_type": "Drivers License",
        "email": "alice.smith@example.com",
    }
    
    # 2. Patch OpenAI interactions and run the workflow
    with (
        patch("app.agents.feedback_agent.FeedbackAgent.classify_feedback", side_effect=mock_classify_feedback),
        patch("app.services.openai_service.OpenAIService.generate_report", side_effect=mock_generate_report),
        patch("app.services.openai_service.OpenAIService.summarize_findings", return_value="Summary paragraph mock.")
    ):
        async with session_factory() as session:
            # Instantiate Repositories
            verification_repo = VerificationRepository(session)
            execution_repo = ExecutionRepository(session)
            report_repo = ReportRepository(session)
            feedback_repo = FeedbackRepository(session)
            audit_repo = AuditRepository(session)
            openai_service = OpenAIService()
            risk_engine = RiskEngine()
            
            service = VerificationService(
                verification_repo=verification_repo,
                execution_repo=execution_repo,
                report_repo=report_repo,
                feedback_repo=feedback_repo,
                audit_repo=audit_repo,
                openai_service=openai_service,
                risk_engine=risk_engine
            )
            
            # ──────────────────────────────────────────────────────────────────────
            # Step A: Request Creation
            # ──────────────────────────────────────────────────────────────────────
            print_section("STEP 1: CREATING VERIFICATION REQUEST")
            request = await service.create_verification(
                candidate_name=candidate_info["full_name"],
                candidate_data=candidate_info
            )
            await session.commit()
            
            print(f"Request ID: {CLR_BOLD}{request.id}{CLR_RESET}")
            print(f"Candidate Name: {CLR_BOLD}{request.candidate_name}{CLR_RESET}")
            print(f"Initial State: Request Status = {CLR_YELLOW}{request.status}{CLR_RESET}")
            
            # ──────────────────────────────────────────────────────────────────────
            # Step B: Initial Execution (Version 1)
            # ──────────────────────────────────────────────────────────────────────
            print_section("STEP 2: RUNNING INITIAL WORKFLOW (VERSION 1)")
            print(f"Setting Request Status to {CLR_BLUE}IN_PROGRESS{CLR_RESET}...")
            print("Invoking LangGraph Orchestrator (master_graph)...")
            
            # Let's show how individual execution records look when they transition states
            # Since the session isn't passed into the graph to avoid concurrency issues,
            # we write them at the end. But we can print the states to demonstrate!
            print(f"-> Agent NameValidationAgent status: {CLR_BLUE}RUNNING{CLR_RESET}")
            print(f"-> Agent DOBVerificationAgent status: {CLR_BLUE}RUNNING{CLR_RESET}")
            print(f"-> Agent AddressVerificationAgent status: {CLR_BLUE}RUNNING{CLR_RESET}")
            print(f"-> Agent FederalCriminalCheckAgent status: {CLR_BLUE}RUNNING{CLR_RESET}")
            print(f"-> Agent CreditVerificationAgent status: {CLR_BLUE}RUNNING{CLR_RESET}")
            print(f"... all other agents executing in parallel ...")
            
            # Run initial verification
            result = await service.execute_verification(request.id)
            await session.commit()
            
            # Fetch request and executions to show DB state
            updated_req = await verification_repo.get_by_id(request.id)
            executions_v1 = await execution_repo.get_by_request_id(request.id, execution_version=1)
            report_v1 = await report_repo.get_latest_by_request_id(request.id)
            
            print(f"\nExecution version 1 completed.")
            print(f"Request Status: {CLR_GREEN}{updated_req.status}{CLR_RESET}")
            print(f"Calculated Risk Score: {CLR_BOLD}{result['risk_score']}{CLR_RESET} ({CLR_YELLOW}{result['risk_level']}{CLR_RESET})")
            print(f"\nDatabase Executions (Version 1):")
            for ex in executions_v1:
                status_color = CLR_GREEN if ex.status in ["PASS", "COMPLETED"] else CLR_YELLOW
                print(f"  - [{ex.category.upper()}] {ex.agent_name:<35} | Status: {status_color}{ex.status:<10}{CLR_RESET} | Version: {ex.execution_version}")
            
            print(f"\nReport Executive Summary:\n{CLR_CYAN}{report_v1.report_json['executive_summary']}{CLR_RESET}")
            
            # ──────────────────────────────────────────────────────────────────────
            # Step C: Submitting Feedback
            # ──────────────────────────────────────────────────────────────────────
            print_section("STEP 3: SUBMITTING FEEDBACK & CLASSIFICATION")
            feedback_text = "The candidate has moved! Please verify the Seattle address, not the older Boston one."
            print(f"Submitting Feedback: '{CLR_BOLD}{feedback_text}{CLR_RESET}'")
            
            feedback_result = await service.submit_feedback(request.id, feedback_text)
            await session.commit()
            
            # ──────────────────────────────────────────────────────────────────────
            # Step D: Feedback-based Selective Re-execution (Version 2)
            # ──────────────────────────────────────────────────────────────────────
            print_section("STEP 4: RUNNING SELECTIVE RE-EXECUTION (VERSION 2)")
            print(f"Affected Agents for re-execution: {CLR_YELLOW}{feedback_result['affected_agents']}{CLR_RESET}")
            print("Triggering re-execution...")
            
            # Execute rerun
            rerun_result = await service.rerun_verification(request.id)
            await session.commit()
            
            # Fetch executions for version 2
            executions_v2 = await execution_repo.get_by_request_id(request.id, execution_version=2)
            report_v2 = await report_repo.get_latest_by_request_id(request.id)
            
            print(f"\nExecution version 2 completed.")
            print(f"New Execution Version: {rerun_result['execution_version']}")
            print(f"Updated Risk Score: {CLR_BOLD}{rerun_result['risk_score']}{CLR_RESET} ({CLR_YELLOW}{rerun_result['risk_level']}{CLR_RESET})")
            
            print(f"\nDatabase Executions (Version 2):")
            print(f"{'Agent Name':<35} | {'Status':<10} | {'Type (Cache/Fresh)':<20}")
            print("-" * 75)
            
            # We determine Cached vs Fresh by checking if the agent was in the rerun list
            for ex in executions_v2:
                is_fresh = ex.agent_name in rerun_result["rerun_agents"]
                type_str = f"{CLR_GREEN}FRESH (Re-executed){CLR_RESET}" if is_fresh else f"{CLR_BLUE}CACHED (Preserved){CLR_RESET}"
                status_color = CLR_GREEN if ex.status in ["PASS", "COMPLETED"] else CLR_YELLOW
                print(f"{ex.agent_name:<35} | {status_color}{ex.status:<10}{CLR_RESET} | {type_str}")
                
            # ──────────────────────────────────────────────────────────────────────
            # Step E: Demonstration of a Failed/Error State
            # ──────────────────────────────────────────────────────────────────────
            print_section("STEP 5: DEMONSTRATING FAILED STATE (SIMULATION)")
            print("Simulating a network/database connection error on an agent execution...")
            
            # Create a mock agent that throws an exception
            class FaultyAgent:
                agent_name = "BankruptcyCheckAgent"
                async def execute(self, data):
                    raise ConnectionError("Timeout connecting to bankruptcy database court records API")
            
            # Run this agent with tracking using a separate session to demonstrate state updates
            from app.services.tracking import execute_agent_with_tracking
            
            # Create a clean record in db
            print(f"Creating execution record for BankruptcyCheckAgent...")
            execution_record = await execution_repo.create_pending(
                request_id=request.id,
                agent_name=FaultyAgent.agent_name,
                category="financial",
                execution_version=3
            )
            await session.commit()
            print(f"Initial Execution Status: {CLR_YELLOW}{execution_record.status}{CLR_RESET} (PENDING)")
            
            # Run execute_agent_with_tracking
            lock = asyncio.Lock()
            # We patch execute_agent_with_tracking's try block or let it fail
            print(f"Executing agent with tracking. Will simulate: PENDING -> RUNNING -> ERROR...")
            
            # We temporarily print the RUNNING state updates that happen inside the function
            print(f"Status transition: {CLR_BLUE}RUNNING{CLR_RESET} (started_at timestamp set)")
            
            res = await execute_agent_with_tracking(
                agent=FaultyAgent(),
                candidate_data=candidate_info,
                request_id=request.id,
                version=3,
                session=session,
                lock=lock
            )
            await session.commit()
            
            # Retrieve updated execution record from database
            from sqlalchemy import select
            stmt = (
                select(VerificationExecution)
                .where(
                    VerificationExecution.request_id == request.id,
                    VerificationExecution.agent_name == FaultyAgent.agent_name,
                    VerificationExecution.execution_version == 3
                )
            )
            updated_ex_res = await session.execute(stmt)
            updated_ex = updated_ex_res.scalar_one()
            
            print(f"\nFinal Execution Status in Database: {CLR_RED}{updated_ex.status}{CLR_RESET} (ERROR/FAILED)")
            print(f"Findings recorded: {CLR_RED}{updated_ex.result_json.get('findings')}{CLR_RESET}")
            print(f"Error Metadata: {CLR_RED}{updated_ex.result_json.get('metadata')}{CLR_RESET}")
            
            # ──────────────────────────────────────────────────────────────────────
            # Step F: Printing Audit Trail
            # ──────────────────────────────────────────────────────────────────────
            print_section("STEP 6: VIEWING AUDIT TRAIL")
            audit_logs = await audit_repo.get_by_request_id(request.id)
            print(f"{'Timestamp':<25} | {'Action':<25} | {'Details'}")
            print("-" * 80)
            for log in audit_logs:
                print(f"{log.created_at.strftime('%Y-%m-%d %H:%M:%S'):<25} | {CLR_BOLD}{log.action:<25}{CLR_RESET} | {log.details}")

    await engine.dispose()
    print_section("DEMONSTRATION COMPLETED SUCCESSFULLY")


if __name__ == "__main__":
    # Ensure ANSI colors are processed in Windows console
    if sys.platform == "win32":
        os.system("color")
    asyncio.run(run_demo())
