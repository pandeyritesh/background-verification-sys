# Background Verification System Documentation

This document explains the architecture, execution flow, state management, selective re-execution logic, and execution states of the **Background Verification System**. 

A runnable demonstration script illustrating these concepts in detail is available at [run_demo.py]---

## 1. System Architecture

The Background Verification System is built on a modular, event-driven architecture using **FastAPI** for HTTP endpoints, **LangGraph** for fanned-out parallel workflow orchestration, **OpenAI (GPT-4o)** for intelligent feedback classification and report generation, and **SQLAlchemy** for database mapping.

### Component Relationship Diagram
```mermaid
graph TD
    Client["HTTP Client"] <--> API["FastAPI Endpoints"]
    API <--> Service["VerificationService"]

    subgraph "Execution Orchestration"
        Service -->|Execute V1| MasterGraph["Master LangGraph"]
        MasterGraph -->|Parallel Fan-Out| SubGraphs["Identity, Criminal, Financial Graphs"]
        SubGraphs -->|Execute in Parallel| Agents["15 Verification Agents"]
    end

    subgraph "Selective Re-Execution"
        Service -->|Feedback Text| FeedbackAgent["FeedbackAgent"]
        FeedbackAgent -->|Classification| Service
        Service -->|Rerun Affected| RerunAgents["Selected Agents"]
    end

    subgraph "Intelligence & Scoring"
        Agents -->|Findings| RiskEngine["RiskEngine"]
        RerunAgents -->|Findings| RiskEngine

        Agents -->|Results| OpenAIService["OpenAIService"]
        RerunAgents -->|Results| OpenAIService

        OpenAIService -->|Generate Report| Service
    end

    subgraph "Data Layer"
        Service <--> DB[("Database")]
        DB --- Models["SQLAlchemy Models"]
    end

    classDef main fill:#e1f5fe,stroke:#01579b,stroke-width:2px;
    classDef graphClass fill:#f3e5f5,stroke:#4a148c,stroke-width:2px;
    classDef data fill:#efebe9,stroke:#3e2723,stroke-width:2px;

    class Client,API,Service main;
    class MasterGraph,SubGraphs,Agents,RerunAgents,FeedbackAgent graphClass;
    class DB,Models data;
 ```

### Core Architecture Components

1. **API Router ([verification.py]**: Handles inbound HTTP requests. Exposes routes for creating verification requests, running/rerunning executions, submitting feedback, and viewing reports or audit trails.
2. **Verification Service ([verification_service.py]**: The orchestrator of the business logic. It manages database transactions, initiates the LangGraph workflow, processes user feedback, and coordinates the selective re-execution process.
3. **Master Graph ([master_graph.py]**: A LangGraph `StateGraph` that manages the overall DAG.
   - **Parallel Verification Node**: Concurrently triggers sub-graphs for `identity`, `criminal`, and `financial` categories using `asyncio.gather`.
   - **Aggregate Results Node**: Combines sub-graph outputs into a single aggregated results dictionary.
   - **Risk Scoring Node**: Invokes the `RiskEngine` to compute an overall risk score and category.
   - **Report Generation Node**: Generates the final Markdown-formatted report using OpenAI.
   - **Persistence Node**: Marks the workflow as complete and logs the final event.
4. **Verification Agents ([base.py]**: 15 distinct, specialized agents subclassing `BaseAgent`. Each agent simulates network latency, retries on failures, and validates a specific candidate attribute (e.g. `NameValidationAgent`, `FederalCriminalCheckAgent`, `CreditVerificationAgent`).
5. **Feedback Agent ([feedback_agent.py]**: An LLM-powered classifier that maps natural-language user feedback (e.g., *"Alice Smith has moved, please verify her Seattle address"*) to specific agents whose outputs are affected (e.g., `["AddressVerificationAgent", "AddressHistoryVerificationAgent"]`).
6. **Risk Engine ([risk_engine.py]**: Deterministically aggregates findings from all executed agents and applies a rule-based algorithm to assign a final score (0–100+) and risk level (`LOW`, `MEDIUM`, `HIGH`).
7. **Database Models ([models.py]**: Map the system state to the database schema:
   - `VerificationRequest`: Holds the candidate profile and current process status.
   - `VerificationExecution`: Records the results, status, and timestamps of individual agent executions per version.
   - `VerificationReport`: Stores generated markdown summaries, risk scores, and version numbers.
   - `VerificationFeedback`: Captures user-submitted feedback texts.
   - `AuditLog`: Maintains a detailed record of actions taken for tracking and compliance.

---

## 2. Execution Flow

The system exhibits two distinct execution flows: **Initial Workflow (Version 1)** and **Feedback-based Selective Re-execution (Version 2+)**.

### A. Initial Execution Flow (Version 1)
The initial flow runs the entire verification DAG to establish a baseline check:

1. **Creation**: The client calls `/verifications` to create a `VerificationRequest` (initial status `PENDING`).
2. **Trigger**: The client triggers execution via `/verifications/{id}/execute`.
3. **Initialization**: The `VerificationService` updates the request status to `IN_PROGRESS` and sets the version to `1`.
4. **Master Graph Execution**:
   - The compiled LangGraph is invoked.
   - The graph fans-out in parallel to run all 15 agents in the three sub-graphs (`identity`, `criminal`, `financial`).
   - Results are fanned-in and aggregated.
   - The `RiskEngine` calculates a risk score.
   - `OpenAIService` compiles an executive summary.
5. **Finalization**: The service writes all results to the database, updates the request status to `COMPLETED`, logs the actions in the audit trail, and returns a summary to the client.

### B. Feedback-Based Selective Re-Execution Flow (Version 2+)
If a user submits feedback about incorrect data or changes, the system reruns only the affected subset of agents:

```mermaid
sequenceDiagram
    autonumber
    actor User as User/Client
    participant Service as VerificationService
    participant FA as FeedbackAgent (OpenAI)
    participant DB as Database
    
    User->>Service: Post Feedback (request_id, feedback_text)
    Service->>FA: classify_feedback(feedback_text)
    FA-->>Service: Return JSON: {"affected_agents": ["AddressVerificationAgent"]}
    Service->>DB: Save Feedback & AuditLog
    
    User->>Service: Post Rerun (request_id)
    Service->>DB: Load previous executions (latest version)
    Service->>DB: Get latest classified feedback (affected agents)
    Service->>Service: Increment version (V1 -> V2)
    
    par Run Affected Agents (Fresh)
        Service->>Service: AddressVerificationAgent.execute()
    end
    
    Note over Service: Merge results: New output from rerun agents +<br/>cached outputs from unaffected agents
    
    Service->>Service: Recompute Risk Score & Risk Level
    Service->>Service: OpenAI: Regenerate Report
    Service->>DB: Save V2 executions (Fresh + Cached)
    Service->>DB: Save V2 Report & AuditLog
    Service-->>User: Return updated risk and execution results
```

1. **Submit Feedback**: The user calls `/verifications/{id}/feedback`. The `FeedbackAgent` parses the message and identifies which agents should run again. This is saved as a feedback record.
2. **Trigger Rerun**: The user calls `/verifications/{id}/rerun`.
3. **Identify & Load**: The `VerificationService` retrieves the previous execution version records (v1) and the target agents from the feedback classification.
4. **Version Increment**: The service prepares execution version `2`.
5. **Selective Run**: The service triggers *only* the affected agents in parallel.
6. **Merge**: Results are merged. For fanned-out rerun agents, new results are saved. For unaffected agents, results from version 1 are copied forward under version 2 (cached/preserved).
7. **Recompute & Publish**: The `RiskEngine` recalculates the risk, OpenAI regenerates the report, and the database commits the updated version 2 state.

---

## 3. State Management

The system maintains two distinct state layers: memory-based state for execution flow and database-based state for persistence.

### A. LangGraph Memory State (`VerificationState`)
`VerificationState` flows through nodes during initial execution as a strongly typed dictionary:
* `request_id`: Identifies the current verification run.
* `candidate_data`: Immutable input profile of the candidate.
* `identity_results` / `criminal_results` / `financial_results`: Dicts accumulating results from sub-graphs.
* `aggregated_results`: Merged dictionary containing all agent findings.
* `risk_score` / `risk_level`: Deterministic threat metrics calculated by the `RiskEngine`.
* `report`: AI-generated report content.
* `execution_version`: The sequential identifier for the execution version.

### B. Database State (SQLAlchemy)
Persistent states are tracked across several tables with specific status values:

* **`VerificationRequest.status`**:
  - `PENDING`: Created, ready to run.
  - `IN_PROGRESS`: Currently executing.
  - `COMPLETED`: Completed successfully, results and reports are saved.
  - `FAILED`: Fatal workflow failure.

* **`VerificationExecution.status`**:
  - `PENDING`: Record created, agent queued.
  - `RUNNING`: Agent is currently calling its target external API.
  - `COMPLETED` / `PASS` / `FAIL` / `FLAG`: Agent completed successfully.
  - `ERROR`: Agent failed due to connection timeouts or exceptions.

---

## 4. Agent Execution States

Individual agents flow through distinct execution states during a run. The system handles success, failures, retries, and caching:

```mermaid
stateDiagram-v2
    [*] --> PENDING : Create Execution Record
    PENDING --> RUNNING : Start Execution (Set started_at)
    
    state RUNNING {
        [*] --> Attempt_1 : Execute check
        Attempt_1 --> Success : Pass / Flag / Fail
        Attempt_1 --> Attempt_2 : Exception (Retry after delay)
        Attempt_2 --> Success : Pass / Flag / Fail
        Attempt_2 --> Attempt_3 : Exception (Retry after delay)
        Attempt_3 --> Success : Pass / Flag / Fail
        Attempt_3 --> Exhausted : Exception (3 Retries Failed)
    }
    
    Success --> COMPLETED : Save Result (Set completed_at)
    Exhausted --> FAILED_ERROR : Set status = ERROR, save error log
    
    COMPLETED --> [*]
    FAILED_ERROR --> [*]
```

### Execution State Glossary

| State | DB `status` | Description |
| :--- | :--- | :--- |
| **Running** | `RUNNING` | The agent is currently active. The database marks the start time (`started_at`), and the agent executes its validation logic (with a simulated network latency of 100-500ms). |
| **Completed** | `PASS` / `FAIL` / `FLAG` | The agent successfully executed its check without unhandled errors. Findings are compiled, a local risk score is generated, and `completed_at` is updated. |
| **Failed** | `ERROR` | The agent threw an exception (e.g. database disconnect, API timeout) and exhausted all 3 retries (using exponential backoff). The system records the traceback in the findings and sets the status to `ERROR`. |
| **Cached / Preserved** | *Varies (e.g. `PASS`)* | During a feedback rerun, this agent was *not* identified as affected. The service copies the result from the previous version's database entry and saves it under the new version. No APIs are hit. |
| **Fresh / Re-executed** | *Varies (e.g. `PASS`)* | During a feedback rerun, this agent *was* identified as affected. The agent runs again, hits the live API, and writes the brand new result under the new version. |

---

## 5. Demonstration Walkthrough

The script `run_demo.py` demonstrates this entire workflow using an in-memory SQLite database and mocked OpenAI LLM interfaces (so it runs instantly without requiring keys).

### Executing the Demonstration
To run the demonstration yourself, navigate to the `background_verification` directory and run:
```bash
# Ensure you are in background_verification
cd background_verification

# Run using the local virtual environment
.\env\Scripts\python run_demo.py
```

### Demonstration Log Output
Below is the output log captured from a successful run of `run_demo.py`:

```text
================================================================================
                    STARTING BACKGROUND VERIFICATION DEMONSTRATION                    
================================================================================

================================================================================
                          STEP 1: CREATING VERIFICATION REQUEST                          
================================================================================
Request ID: 3b7e14d2-4a0f-40fe-b4bc-e23d2e9a2482
Candidate Name: Alice Smith
Initial State: Request Status = PENDING

================================================================================
                  STEP 2: RUNNING INITIAL WORKFLOW (VERSION 1)                  
================================================================================
Setting Request Status to IN_PROGRESS...
Invoking LangGraph Orchestrator (master_graph)...
-> Agent NameValidationAgent status: RUNNING
-> Agent DOBVerificationAgent status: RUNNING
-> Agent AddressVerificationAgent status: RUNNING
-> Agent FederalCriminalCheckAgent status: RUNNING
-> Agent CreditVerificationAgent status: RUNNING
... all other agents executing in parallel ...
{"timestamp": "2026-06-03T18:07:20.120150+00:00", "level": "INFO", "name": "bgverify", "message": "Workflow Started", "taskName": "Task-1", "event": "Workflow Started", "request_id": "3b7e14d2-4a0f-40fe-b4bc-e23d2e9a2482", "service": "Background Verification System", "logger": "bgverify"}
{"timestamp": "2026-06-03T18:07:20.122390+00:00", "level": "INFO", "name": "bgverify", "message": "Agent Started", "taskName": "Task-2", "event": "Agent Started", "agent_name": "NameValidationAgent", "service": "Background Verification System", "logger": "bgverify"}
{"timestamp": "2026-06-03T18:07:20.122450+00:00", "level": "INFO", "name": "bgverify", "message": "Agent Started", "taskName": "Task-3", "event": "Agent Started", "agent_name": "DOBVerificationAgent", "service": "Background Verification System", "logger": "bgverify"}
{"timestamp": "2026-06-03T18:07:20.122450+00:00", "level": "INFO", "name": "bgverify", "message": "Agent Started", "taskName": "Task-4", "event": "Agent Started", "agent_name": "AddressVerificationAgent", "service": "Background Verification System", "logger": "bgverify"}
...
{"timestamp": "2026-06-03T18:07:21.494389+00:00", "level": "INFO", "name": "bgverify", "message": "Workflow Completed", "taskName": "Task-1", "event": "Workflow Completed", "request_id": "3b7e14d2-4a0f-40fe-b4bc-e23d2e9a2482", "version": 1, "service": "Background Verification System", "logger": "bgverify"}

Execution version 1 completed.
Request Status: COMPLETED
Calculated Risk Score: 45 (MEDIUM)

Database Executions (Version 1):
  - [IDENTITY] NameValidationAgent                 | Status: PASS       | Version: 1
  - [IDENTITY] DOBVerificationAgent                | Status: PASS       | Version: 1
  - [IDENTITY] AddressVerificationAgent            | Status: FLAG       | Version: 1
  - [IDENTITY] GovernmentIDValidationAgent         | Status: PASS       | Version: 1
  - [IDENTITY] AddressHistoryVerificationAgent     | Status: PASS       | Version: 1
  - [CRIMINAL] FederalCriminalCheckAgent           | Status: PASS       | Version: 1
  - [CRIMINAL] StateCriminalCheckAgent             | Status: PASS       | Version: 1
  - [CRIMINAL] CountyRecordsCheckAgent             | Status: PASS       | Version: 1
  - [CRIMINAL] InterpolVerificationAgent           | Status: PASS       | Version: 1
  - [FINANCIAL] CreditVerificationAgent             | Status: PASS       | Version: 1
  - [FINANCIAL] FraudDetectionAgent                 | Status: PASS       | Version: 1
  - [FINANCIAL] SanctionsScreeningAgent             | Status: PASS       | Version: 1
  - [FINANCIAL] BankruptcyCheckAgent                | Status: FLAG       | Version: 1
  - [FINANCIAL] PEPScreeningAgent                   | Status: PASS       | Version: 1
  - [FINANCIAL] AdverseMediaAgent                   | Status: PASS       | Version: 1

Report Executive Summary:
AI-Generated Summary: Background check for Alice Smith completed. Overall risk level is MEDIUM (Score: 45/100).

================================================================================
                  STEP 3: SUBMITTING FEEDBACK & CLASSIFICATION                  
================================================================================
Submitting Feedback: 'The candidate has moved! Please verify the Seattle address, not the older Boston one.'
[Feedback Classification] Analyzing feedback: 'The candidate has moved! Please verify the Seattle address, not the older Boston one.'
[Feedback Classification] Identified affected agents: ['AddressVerificationAgent', 'AddressHistoryVerificationAgent']

================================================================================
               STEP 4: RUNNING SELECTIVE RE-EXECUTION (VERSION 2)               
================================================================================
Affected Agents for re-execution: ['AddressVerificationAgent', 'AddressHistoryVerificationAgent']
Triggering re-execution...
{"timestamp": "2026-06-03T18:07:22.731347+00:00", "level": "INFO", "name": "bgverify", "message": "Reexecution Started", "taskName": "Task-1", "event": "Reexecution Started", "request_id": "3b7e14d2-4a0f-40fe-b4bc-e23d2e9a2482", "affected_agents": ["AddressVerificationAgent", "AddressHistoryVerificationAgent"], "service": "Background Verification System", "logger": "bgverify"}
{"timestamp": "2026-06-03T18:07:22.740259+00:00", "level": "INFO", "name": "bgverify", "message": "Agent Started", "taskName": "Task-61", "event": "Agent Started", "agent_name": "AddressVerificationAgent", "service": "Background Verification System", "logger": "bgverify"}
{"timestamp": "2026-06-03T18:07:22.740259+00:00", "level": "INFO", "name": "bgverify", "message": "Agent Started", "taskName": "Task-62", "event": "Agent Started", "agent_name": "AddressHistoryVerificationAgent", "service": "Background Verification System", "logger": "bgverify"}
{"timestamp": "2026-06-03T18:07:22.897221+00:00", "level": "INFO", "name": "bgverify", "message": "Agent Completed", "taskName": "Task-62", "event": "Agent Completed", "agent_name": "AddressHistoryVerificationAgent", "status": "PASS", "service": "Background Verification System", "logger": "bgverify"}
{"timestamp": "2026-06-03T18:07:23.213285+00:00", "level": "INFO", "name": "bgverify", "message": "Agent Completed", "taskName": "Task-61", "event": "Agent Completed", "agent_name": "AddressVerificationAgent", "status": "PASS", "service": "Background Verification System", "logger": "bgverify"}

Execution version 2 completed.
New Execution Version: 2
Updated Risk Score: 15 (LOW)

Database Executions (Version 2):
Agent Name                          | Status     | Type (Cache/Fresh)  
---------------------------------------------------------------------------
NameValidationAgent                 | PASS       | CACHED (Preserved)
DOBVerificationAgent                | PASS       | CACHED (Preserved)
AddressVerificationAgent            | PASS       | FRESH (Re-executed)
GovernmentIDValidationAgent         | PASS       | CACHED (Preserved)
AddressHistoryVerificationAgent     | PASS       | FRESH (Re-executed)
FederalCriminalCheckAgent           | PASS       | CACHED (Preserved)
StateCriminalCheckAgent             | PASS       | CACHED (Preserved)
CountyRecordsCheckAgent             | PASS       | CACHED (Preserved)
InterpolVerificationAgent           | PASS       | CACHED (Preserved)
CreditVerificationAgent             | PASS       | CACHED (Preserved)
FraudDetectionAgent                 | PASS       | CACHED (Preserved)
SanctionsScreeningAgent             | PASS       | CACHED (Preserved)
BankruptcyCheckAgent                | FLAG       | CACHED (Preserved)
PEPScreeningAgent                   | PASS       | CACHED (Preserved)
AdverseMediaAgent                   | PASS       | CACHED (Preserved)

================================================================================
                STEP 5: DEMONSTRATING FAILED STATE (SIMULATION)                 
================================================================================
Simulating a network/database connection error on an agent execution...
Creating execution record for BankruptcyCheckAgent...
Initial Execution Status: PENDING (PENDING)
Executing agent with tracking. Will simulate: PENDING -> RUNNING -> ERROR...
Status transition: RUNNING (started_at timestamp set)

Final Execution Status in Database: ERROR (ERROR/FAILED)
Findings recorded: ['Execution error: Timeout connecting to bankruptcy database court records API']
Error Metadata: {'error': 'Timeout connecting to bankruptcy database court records API'}

================================================================================
                          STEP 6: VIEWING AUDIT TRAIL                           
================================================================================
Timestamp                 | Action                    | Details
--------------------------------------------------------------------------------
2026-06-03 18:07:23       | REEXECUTION_COMPLETED     | {'execution_version': 2, 'rerun_agents': ['AddressVerificationAgent', 'AddressHistoryVerificationAgent'], 'risk_score': 15, 'risk_level': 'LOW'}
2026-06-03 18:07:22       | FEEDBACK_SUBMITTED        | {'feedback': 'The candidate has moved! Please verify the Seattle address, not the older Boston one.', 'affected_agents': ['AddressVerificationAgent', 'AddressHistoryVerificationAgent']}
2026-06-03 18:07:21       | VERIFICATION_COMPLETED    | {'execution_version': 1, 'risk_score': 45, 'risk_level': 'MEDIUM'}
2026-06-03 18:07:20       | VERIFICATION_CREATED      | {'candidate_name': 'Alice Smith'}

================================================================================
                      DEMONSTRATION COMPLETED SUCCESSFULLY                      
================================================================================
```
