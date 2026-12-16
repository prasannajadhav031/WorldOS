"""Scenario endpoints (WORLDOS.md §2.6, §5.11).

Execution is asynchronous: POST /run queues a run (202) and a background
task executes it; poll GET /status for progress.
"""

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import scenarios as scenario_repo
from app.schemas.scenarios import (
    ExplanationOut,
    GeoImpactOut,
    InterventionCreate,
    InterventionOut,
    ScenarioCompareOut,
    ScenarioCreate,
    ScenarioOut,
    ScenarioRunOut,
    ScenarioStatusOut,
    ScenarioUpdate,
    SimulationResultOut,
    StoredComparisonCreate,
    StoredComparisonOut,
    TimelineOut,
    UncertaintyOut,
    UncertaintyRequest,
)
from app.services import scenario_service

router = APIRouter(tags=["scenarios"])


def _get_scenario_or_404(db: Session, scenario_id: uuid.UUID):
    scenario = scenario_repo.get_scenario(db, scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="scenario not found")
    return scenario


@router.post(
    "/scenarios", response_model=ScenarioOut, status_code=status.HTTP_201_CREATED
)
def create_scenario(
    payload: ScenarioCreate, db: Session = Depends(get_db)
) -> ScenarioOut:
    return ScenarioOut.model_validate(scenario_service.create_scenario(db, payload))


@router.get("/scenarios", response_model=list[ScenarioOut])
def list_scenarios(
    status_filter: str | None = None, db: Session = Depends(get_db)
) -> list[ScenarioOut]:
    return [
        ScenarioOut.model_validate(s)
        for s in scenario_repo.list_scenarios(db, status_filter)
    ]


@router.get("/scenarios/{scenario_id}", response_model=ScenarioOut)
def get_scenario(
    scenario_id: uuid.UUID, db: Session = Depends(get_db)
) -> ScenarioOut:
    return ScenarioOut.model_validate(_get_scenario_or_404(db, scenario_id))


@router.patch("/scenarios/{scenario_id}", response_model=ScenarioOut)
def update_scenario(
    scenario_id: uuid.UUID,
    payload: ScenarioUpdate,
    db: Session = Depends(get_db),
) -> ScenarioOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    updated = scenario_service.update_scenario(db, scenario, payload)
    return ScenarioOut.model_validate(updated)


@router.post(
    "/scenarios/{scenario_id}/interventions",
    response_model=InterventionOut,
    status_code=status.HTTP_201_CREATED,
)
def add_intervention(
    scenario_id: uuid.UUID,
    payload: InterventionCreate,
    db: Session = Depends(get_db),
) -> InterventionOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    created = scenario_service.add_intervention(db, scenario, payload)
    return InterventionOut.model_validate(created)


@router.get(
    "/scenarios/{scenario_id}/interventions", response_model=list[InterventionOut]
)
def list_interventions(
    scenario_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[InterventionOut]:
    _get_scenario_or_404(db, scenario_id)
    return [
        InterventionOut.model_validate(i)
        for i in scenario_repo.list_interventions(db, scenario_id)
    ]


@router.post(
    "/scenarios/{scenario_id}/run",
    response_model=ScenarioRunOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def run_scenario(
    scenario_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> ScenarioRunOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    if scenario.simulation_status == "running":
        raise HTTPException(
            status_code=409, detail="scenario already has a run in progress"
        )
    run = scenario_service.queue_run(db, scenario)
    from app.core.config import get_settings

    if get_settings().execution_backend == "celery":
        from app.tasks.celery_app import execute_scenario_task

        execute_scenario_task.delay(str(scenario.id), str(run.id))
    else:
        background_tasks.add_task(scenario_service.run_in_background, scenario.id, run.id)
    return ScenarioRunOut(scenario_id=scenario.id, run_id=run.id, status=run.execution_status)


@router.get("/scenarios/{scenario_id}/status", response_model=ScenarioStatusOut)
def get_scenario_status(
    scenario_id: uuid.UUID, db: Session = Depends(get_db)
) -> ScenarioStatusOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    run = scenario_repo.latest_run(db, scenario_id)
    latest = None
    if run is not None:
        latest = {
            "run_id": str(run.id),
            "status": run.execution_status,
            "kind": run.execution_kind,
            "started_at": run.execution_started_at.isoformat() if run.execution_started_at else None,
            "completed_at": run.execution_completed_at.isoformat() if run.execution_completed_at else None,
            "duration_seconds": run.execution_duration,
            "checkpoint_reference": run.checkpoint_reference,
            "reproducibility_hash": run.reproducibility_hash,
            "error_message": run.error_message,
        }
    return ScenarioStatusOut(
        scenario_id=scenario.id,
        scenario_status=scenario.simulation_status,
        latest_run=latest,
    )


@router.get(
    "/scenarios/{scenario_id}/results", response_model=list[SimulationResultOut]
)
def get_scenario_results(
    scenario_id: uuid.UUID,
    run_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
) -> list[SimulationResultOut]:
    _get_scenario_or_404(db, scenario_id)
    if run_id is not None:
        from app.models.simulation import SimulationRun

        run = db.get(SimulationRun, run_id)
        if run is None or run.scenario_id != scenario_id:
            raise HTTPException(status_code=404, detail="run not found for this scenario")
    else:
        run = scenario_service.latest_completed_run(db, scenario_id)
    if run is None:
        raise HTTPException(
            status_code=404, detail="no completed run found for this scenario"
        )
    return [
        SimulationResultOut.model_validate(r)
        for r in scenario_repo.results_for_run(db, run.id)
    ]


@router.get("/scenarios/{scenario_id}/compare", response_model=ScenarioCompareOut)
def compare_scenario(
    scenario_id: uuid.UUID,
    baseline_scenario_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
) -> ScenarioCompareOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    if baseline_scenario_id is not None:
        _get_scenario_or_404(db, baseline_scenario_id)
    return scenario_service.compare_scenario(db, scenario, baseline_scenario_id)


@router.get("/scenarios/{scenario_id}/timeline", response_model=TimelineOut)
def get_scenario_timeline(
    scenario_id: uuid.UUID, db: Session = Depends(get_db)
) -> TimelineOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    return scenario_service.get_timeline(db, scenario)


@router.get("/scenarios/{scenario_id}/geo-impact", response_model=GeoImpactOut)
def get_scenario_geo_impact(
    scenario_id: uuid.UUID, db: Session = Depends(get_db)
) -> GeoImpactOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    return scenario_service.get_geo_impact(db, scenario)


@router.get("/scenarios/{scenario_id}/explanation", response_model=ExplanationOut)
def get_scenario_explanation(
    scenario_id: uuid.UUID,
    variable_code: str,
    db: Session = Depends(get_db),
) -> ExplanationOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    return scenario_service.get_explanation(db, scenario, variable_code)


@router.post("/scenarios/{scenario_id}/uncertainty", response_model=UncertaintyOut)
def get_scenario_uncertainty(
    scenario_id: uuid.UUID,
    payload: UncertaintyRequest,
    db: Session = Depends(get_db),
) -> UncertaintyOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    return scenario_service.get_uncertainty(db, scenario, payload.variable_code)


@router.post(
    "/scenarios/{scenario_id}/comparisons",
    response_model=StoredComparisonOut,
    status_code=status.HTTP_201_CREATED,
)
def create_stored_comparison(
    scenario_id: uuid.UUID,
    payload: StoredComparisonCreate,
    db: Session = Depends(get_db),
) -> StoredComparisonOut:
    scenario = _get_scenario_or_404(db, scenario_id)
    _get_scenario_or_404(db, payload.baseline_scenario_id)
    created = scenario_service.create_stored_comparison(
        db, scenario, payload.baseline_scenario_id
    )
    return StoredComparisonOut.model_validate(created)


@router.get(
    "/scenarios/{scenario_id}/comparisons", response_model=list[StoredComparisonOut]
)
def list_stored_comparisons(
    scenario_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[StoredComparisonOut]:
    _get_scenario_or_404(db, scenario_id)
    return [
        StoredComparisonOut.model_validate(c)
        for c in scenario_repo.list_comparisons(db, scenario_id)
    ]


@router.get("/scenarios/{scenario_id}/export")
def export_scenario(
    scenario_id: uuid.UUID,
    format: str = Query(default="json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
) -> Response:
    scenario = _get_scenario_or_404(db, scenario_id)
    if format == "csv":
        content = scenario_service.export_csv(db, scenario)
        return Response(
            content=content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="scenario-{scenario.id}.csv"'
            },
        )
    import json

    content = json.dumps(scenario_service.export_payload(db, scenario), indent=2, default=str)
    return Response(
        content=content,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="scenario-{scenario.id}.json"'
        },
    )


@router.get("/scenarios/{scenario_id}/report")
def scenario_report(
    scenario_id: uuid.UUID, db: Session = Depends(get_db)
) -> Response:
    scenario = _get_scenario_or_404(db, scenario_id)
    content = scenario_service.report_markdown(db, scenario)
    return Response(
        content=content,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="scenario-{scenario.id}-report.md"'
        },
    )
