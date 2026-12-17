"""API v1 router aggregating modular endpoints."""

from fastapi import APIRouter

from app.api.v1.ai_workspace import router as ai_workspace_router
from app.api.v1.audit import router as audit_router
from app.api.v1.auth import router as auth_router
from app.api.v1.cases import router as cases_router
from app.api.v1.correlation import router as correlation_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.detection import router as detection_router
from app.api.v1.events import router as events_router
from app.api.v1.health import router as health_router
from app.api.v1.investigations import router as investigations_router
from app.api.v1.llm import router as llm_router
from app.api.v1.memory import router as memory_router
from app.api.v1.reports import router as reports_router
from app.api.v1.users import router as users_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(events_router)
api_v1_router.include_router(detection_router)
api_v1_router.include_router(memory_router)
api_v1_router.include_router(llm_router)
api_v1_router.include_router(correlation_router)
api_v1_router.include_router(investigations_router)
api_v1_router.include_router(ai_workspace_router)
api_v1_router.include_router(cases_router)
api_v1_router.include_router(dashboard_router)
api_v1_router.include_router(reports_router)
