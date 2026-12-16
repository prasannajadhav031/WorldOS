"""Celery application for distributed scenario execution (Phase 10).

Enabled only when ``WORLDOS_EXECUTION_BACKEND=celery`` (compose profile
``celery`` runs a worker). The task body is the same tested execution path
as the in-process background mode — broker/transport is the only change.
Run locally: ``celery -A app.tasks.celery_app worker --loglevel=INFO``
with ``WORLDOS_REDIS_URL`` pointing at a reachable Redis.
"""

from celery import Celery

from app.core.config import get_settings
from app.core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)

celery_app = Celery("worldos", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.task_serializer = "json"
celery_app.conf.result_serializer = "json"
celery_app.conf.accept_content = ["json"]


@celery_app.task(name="worldos.execute_scenario_run")
def execute_scenario_task(scenario_id: str, run_id: str) -> None:
    # One shared implementation with the in-process background mode; the
    # service owns session handling and string->UUID ID conversion.
    from app.services.scenario_service import _run_with_own_session

    _run_with_own_session(scenario_id, run_id)
