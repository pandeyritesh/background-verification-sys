"""API V1 Router."""

from fastapi import APIRouter
from app.api.v1.routes.verification import router as verification_router

api_v1_router = APIRouter()
api_v1_router.include_router(verification_router, tags=["verification"])
