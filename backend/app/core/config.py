"""Application settings.

Values come from environment variables (prefix ``WORLDOS_``) or a local
``backend/.env`` file (never committed — see the root ``.env.example``).
Native local development defaults to SQLite so TASK 01 is verifiable without
Docker; Docker Compose overrides ``database_url`` to PostgreSQL/PostGIS.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="WORLDOS_", env_file=".env", extra="ignore")

    app_name: str = "WORLDOS API"
    # Development foundation build (TASK 01) — not a product release.
    app_version: str = "0.1.0"
    environment: str = "development"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./worldos_dev.db"
    # Idempotently seed ontology definitions (layers/types/variables) on startup.
    seed_on_startup: bool = True
    # Scenario execution backend: "background" (in-process FastAPI task) or
    # "celery" (distributed worker via Redis — see app/tasks/celery_app.py).
    execution_backend: str = "background"
    redis_url: str = "redis://localhost:6379/0"
    # Browser origins allowed to call the API (frontend dev server).
    cors_origins: tuple[str, ...] = (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
