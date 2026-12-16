from fastapi import APIRouter

from app.api.health import router as health_router

api_router = APIRouter()
api_router.include_router(health_router)
# TASK 02+ routers (world, entities, variables, dependencies, scenarios,
# models, analytics — WORLDOS.md §2.6) are included here as they land.
