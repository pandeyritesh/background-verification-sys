"""FastAPI application factory."""

from fastapi import FastAPI

from app.core.config import settings
from app.api.v1.router import api_v1_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-powered Background Verification System with parallel agent execution via LangGraph.",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.include_router(api_v1_router, prefix="/api/v1")

    return app
