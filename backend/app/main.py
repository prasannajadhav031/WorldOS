"""WORLDOS API entry point (TASK 01 foundation).

Run locally:  uvicorn app.main:app --reload --port 8000
Health check: GET /api/v1/health
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.middleware.request_id import RequestIdMiddleware

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    if settings.seed_on_startup:
        # Seed ontology definitions only; failures (e.g. migrations not yet
        # run) are logged, not hidden — health stays up, registry APIs will
        # report the underlying DB error until `alembic upgrade head` runs.
        try:
            from app.db.seed import seed_ontology
            from app.db.session import SessionLocal

            with SessionLocal() as db:
                seed_ontology(db)
        except Exception:
            logger.exception("ontology seed failed; run alembic upgrade head")
    yield


app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)

app.add_middleware(RequestIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["root"])
def root() -> dict[str, str]:
    logger.info("root requested")
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "docs": "/docs",
        "health": f"{settings.api_v1_prefix}/health",
    }
