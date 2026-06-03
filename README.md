# Background Verification System

High-performance, AI-powered Background Verification System built with **FastAPI** and **LangGraph**. Executing 16+ verification agents in parallel using fan-out/fan-in patterns, this system provides deterministic risk scoring and AI-enhanced reporting.

## 🚀 Key Features

- **Parallel Agent Execution**: Identity, Criminal, and Financial sub-graphs running simultaneously via LangGraph.
- **Selective Re-execution**: Intelligent feedback processing via OpenAI identifies affected agents and reruns ONLY those components.
- **Deterministic Risk Engine**: Rule-based scoring ensures reliability and transparency (no black-box AI scoring).
- **Auditability**: Complete audit trail for every action, from request creation to feedback processing.
- **AI Reports**: Structured JSON reports generated via GPT-4o with executive summaries and recommendations.

## 🏗️ Architecture

### LangGraph Flow
```mermaid
graph TD
    START --> Parallel["Parallel Verification Node"]
    subgraph Parallel Execution
        Parallel --> Identity["Identity Subgraph (5 Agents)"]
        Parallel --> Criminal["Criminal Subgraph (5 Agents)"]
        Parallel --> Financial["Financial Subgraph (6 Agents)"]
    end
    Identity --> Aggregate["Aggregate Results Node"]
    Criminal --> Aggregate
    Financial --> Aggregate
    Aggregate --> Risk["Deterministic Risk Scoring"]
    Risk --> Report["AI Report Generation"]
    Report --> Persist["Persistence Node"]
    Persist --> END
```

## 🛠️ Tech Stack

- **Backend**: FastAPI, Python 3.12
- **Orchestration**: LangGraph, LangChain
- **AI**: OpenAI SDK (GPT-4o)
- **Database**: PostgreSQL 16, SQLAlchemy 2.0 (Async), Alembic
- **Testing**: Pytest, Pytest-Asyncio, HTTPX

## 📂 Project Structure

```text
background_verification/
├── app/
│   ├── api/v1/          # Endpoints & Router
│   ├── agents/          # 16 Verification Agents
│   ├── graphs/          # LangGraph state & subgraphs
│   ├── services/        # OpenAI, Risk Engine, Verification Logic
│   ├── repositories/    # SQLAlchemy Repositories
│   ├── db/models/       # Database Models
│   ├── schemas/         # Pydantic V2 Schemas
│   └── core/            # Config, Logging, DI
├── alembic/             # Migrations
├── tests/               # Unit & Integration Tests
├── Dockerfile           # App Container
├── docker-compose.yml   # orchestration
└── main.py              # EntryPoint
```

## 🚦 Getting Started

### Prerequisites
- Docker & Docker Compose
- OpenAI API Key

### Installation

1. Clone the repository.
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Create a `.env` file based on `.env.example`:
4. Update `OPENAI_API_KEY` in `.env`.
5. Start the system:
   ```
   uvicorn main:app --host [IP_ADDRESS] --port 8000 --reload
   ```

The API will be available at `http://localhost:8000`. Swagger docs at `/docs`.

## 🧪 Testing

Run tests locally:
```
pip install -r requirements.txt
pytest
```

## 📖 API Usage Example

### 1. Create Verification
`POST /api/v1/verifications`
```json
{
  "candidate_name": "John Doe",
  "candidate_data": {
    "full_name": "John Doe",
    "date_of_birth": "1990-01-01",
    "ssn": "999-00-1234",
    "address": "123 Main St, NY",
    "nationality": "American"
  }
}
```

### 2. Execute Workflow
`POST /api/v1/verifications/{id}/execute`

### 3. Provide Feedback & Rerun
`POST /api/v1/verifications/{id}/feedback`
`POST /api/v1/verifications/{id}/rerun`

### RUN DEMO FILE FOR EXCUTION FLOW 
```
py run_demo.py
```

### ENV EXAMPLE 

# Database
DATABASE_URL=postgresql+asyncpg://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{host}:5432/{database name}
DATABASE_URL_SYNC=postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{host}:5432/{database name}

# PostgreSQL
POSTGRES_USER=
POSTGRES_PASSWORD=
POSTGRES_DB=

# OpenAI
OPENAI_API_KEY=
OPENAI_MODEL=

# Application
APP_NAME=
APP_VERSION=
DEBUG=false
LOG_LEVEL=INFO

# Server
HOST=0.0.0.0
PORT=8000
