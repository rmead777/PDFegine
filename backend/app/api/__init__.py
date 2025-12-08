"""API routes package."""
from fastapi import APIRouter

from app.api.routes_clients import router as clients_router
from app.api.routes_jobs import router as jobs_router
from app.api.routes_vendors import router as vendors_router
from app.api.routes_extraction import router as extraction_router
from app.api.routes_review import router as review_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(clients_router)
api_router.include_router(jobs_router)
api_router.include_router(vendors_router)
api_router.include_router(extraction_router)
api_router.include_router(review_router)

__all__ = ["api_router"]
