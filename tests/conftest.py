"""Pytest configuration and fixtures."""

import asyncio
import uuid
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.core.app_factory import create_app
from main import app as fastapi_app

# SQLite for fast, isolated tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def db_engine():
    """Create a database engine for testing."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Provide an async session for testing, with transaction rollback."""
    Session = async_sessionmaker(db_engine, expire_on_commit=False, class_=AsyncSession)
    async with Session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    """Provide an AsyncClient for testing the FastAPI application."""
    from app.core.dependencies import get_db_session
    
    async def override_get_db_session():
        yield db_session
        
    fastapi_app.dependency_overrides[get_db_session] = override_get_db_session
    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app), base_url="http://test"
    ) as client:
        yield client
    fastapi_app.dependency_overrides.clear()


@pytest.fixture
def sample_candidate_data() -> dict:
    """Provide sample candidate data for tests."""
    return {
        "full_name": "John Doe",
        "date_of_birth": "1990-01-01",
        "ssn": "999-00-1234",
        "address": "123 Main St, New York, NY 10001",
        "address_history": ["456 Elm St, San Francisco, CA 94101"],
        "government_id": "DL12345678",
        "government_id_type": "Drivers License",
        "email": "john.doe@example.com",
        "nationality": "American",
    }

