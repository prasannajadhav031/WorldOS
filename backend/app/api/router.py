from fastapi import APIRouter

from app.api.analytics import router as analytics_router
from app.api.data_sources import router as data_sources_router
from app.api.dependencies import router as dependencies_router
from app.api.entities import router as entities_router
from app.api.health import router as health_router
from app.api.models import router as models_router
from app.api.observations import router as observations_router
from app.api.scenarios import router as scenarios_router
from app.api.validation import router as validation_router
from app.api.variables import router as variables_router
from app.api.world import router as world_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(world_router)
api_router.include_router(entities_router)
api_router.include_router(variables_router)
api_router.include_router(data_sources_router)
api_router.include_router(observations_router)
api_router.include_router(analytics_router)
api_router.include_router(models_router)
api_router.include_router(dependencies_router)
api_router.include_router(scenarios_router)
api_router.include_router(validation_router)
# Later-phase routers (dependencies, scenarios, models, analytics —
# WORLDOS.md §2.6, Phases 6–8) are included here as they land.
