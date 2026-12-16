"""Model execution + historical validation service (Phase 5).

Compute implementations live in the top-level ``simulation`` package
(WORLDOS.md §6.3); this service adapts them to registry parameters and
ingested observations, backtests them, and persists runs/results (§5.11)
with SIMULATED labelling and reproducibility hashes. Validation here is a
fit diagnostic for uncalibrated v1 parameters — not a claim of predictive
validity (§6.2 Phase 9 does calibration/backtesting properly).
"""

import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

# The simulation package sits at the repo root (§6.3), outside backend/.
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from sqlalchemy.orm import Session  # noqa: E402

from app.models.simulation import (  # noqa: E402
    ModelParameter,
    ModelVersion,
    SimulationModel,
    SimulationResult,
    SimulationRun,
)
from app.repositories import data as data_repo  # noqa: E402
from app.repositories import models as models_repo  # noqa: E402
from app.repositories import ontology as ontology_repo  # noqa: E402
from app.schemas.models import (  # noqa: E402
    ComparisonPoint,
    ModelParameterCreate,
    ModelVersionCreate,
    SimulationModelCreate,
    ValidationOut,
)
from fastapi import HTTPException, status  # noqa: E402

from simulation.core.types import DataPoint  # noqa: E402
from simulation.models.economy.gdp import compute_gdp_projection  # noqa: E402
from simulation.models.economy.impact import implied_gdp_from_generation  # noqa: E402
from simulation.models.population.projection import compute_population_projection  # noqa: E402
from simulation.models.energy.demand import compute_demand  # noqa: E402
from simulation.models.energy.supply import compute_supply  # noqa: E402
from simulation.models.environment.emissions import compute_emissions  # noqa: E402


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


# --- Registry writes ------------------------------------------------------

def create_model(db: Session, payload: SimulationModelCreate) -> SimulationModel:
    if models_repo.get_model_by_code(db, payload.model_code) is not None:
        raise _conflict(f"model_code '{payload.model_code}' already exists")
    return models_repo.create_model(db, SimulationModel(**payload.model_dump()))


def create_version(
    db: Session, model: SimulationModel, payload: ModelVersionCreate
) -> ModelVersion:
    existing = [
        v.version_number for v in models_repo.list_versions(db, model.id)
    ]
    if payload.version_number in existing:
        raise _conflict(
            f"version '{payload.version_number}' already exists for this model"
        )
    version = ModelVersion(model_id=model.id, **payload.model_dump())
    return models_repo.create_version(db, version)


def create_parameter(
    db: Session, version: ModelVersion, payload: ModelParameterCreate
) -> ModelParameter:
    names = {p.parameter_name for p in version.parameters}
    if payload.parameter_name in names:
        raise _conflict(
            f"parameter '{payload.parameter_name}' already exists on this version"
        )
    parameter = ModelParameter(model_version_id=version.id, **payload.model_dump())
    return models_repo.create_parameter(db, parameter)


# --- Validation execution -------------------------------------------------

def _annual_series(db: Session, variable_code: str, region_id) -> list[DataPoint]:
    variable = ontology_repo.get_variable_by_code(db, variable_code)
    if variable is None:
        return []
    observations = data_repo.list_observations(
        db, variable_id=variable.id, region_id=region_id, limit=5000
    )
    by_year: dict[int, float] = {}
    for obs in observations:  # ascending; last per year wins
        by_year[obs.observed_at.year] = obs.value
    return [DataPoint(year, by_year[year]) for year in sorted(by_year)]


def _compute_outputs(model_code: str, series: dict[str, list[DataPoint]], params: dict):
    """Returns (outputs, primary_output_code, comparator_variable_code|None)."""
    if model_code == "electricity_demand_model":
        outputs = compute_demand(
            series["generation"], series["gdp"], series["population"], params
        )
        return outputs, "electricity_demand_gwh", "electricity_generation_gwh"
    if model_code == "electricity_supply_model":
        outputs = compute_supply(series["generation"], params=params)
        return outputs, "electricity_generation_gwh", "electricity_generation_gwh"
    if model_code == "electricity_emissions_model":
        outputs = compute_emissions(series["generation"], params=params)
        return outputs, "energy_emissions_million_tonnes_co2e", None
    if model_code == "electricity_economic_impact_model":
        outputs = implied_gdp_from_generation(
            series["generation"], series["gdp"], params
        )
        return outputs, "gdp_billion_usd", "gdp_billion_usd"
    if model_code == "population_projection_model":
        outputs = compute_population_projection(series["population"], params)
        return outputs, "population_count", "population_count"
    if model_code == "gdp_projection_model":
        outputs = compute_gdp_projection(series["gdp"], params)
        return outputs, "gdp_billion_usd", "gdp_billion_usd"
    raise ValueError(f"no compute implementation registered for model_code '{model_code}'")


def run_validation(
    db: Session,
    model: SimulationModel,
    version: ModelVersion,
    region,
) -> ValidationOut:
    params = {p.parameter_name: p.default_value for p in version.parameters}
    series = {
        "generation": _annual_series(db, "electricity_generation_gwh", region.id),
        "gdp": _annual_series(db, "gdp_billion_usd", region.id),
        "population": _annual_series(db, "population_count", region.id),
    }

    started_at = _now()
    run = models_repo.create_run(
        db,
        SimulationRun(
            scenario_id=None,
            model_version_id=version.id,
            execution_kind="validation",
            execution_status="running",
            execution_started_at=started_at,
        ),
    )

    try:
        outputs, primary_code, comparator_code = _compute_outputs(
            model.model_code, series, params
        )
    except Exception as exc:
        run.execution_status = "failed"
        run.execution_completed_at = _now()
        run.execution_duration = (
            run.execution_completed_at - started_at
        ).total_seconds()
        run.error_message = str(exc)
        models_repo.save_run(db, run)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"validation could not run: {exc}",
        ) from exc

    primary = outputs[primary_code]
    warnings: list[str] = list(primary.warnings)

    comparisons: list[ComparisonPoint] = []
    metrics: dict | None = None
    if comparator_code is None:
        warnings.append(
            "No observed comparator series is ingested for this model's output "
            "yet; results are persisted as SIMULATED without fit metrics."
        )
    else:
        observed_by_year = {
            p.year: p.value
            for p in _annual_series(db, comparator_code, region.id)
        }
        for point in primary.points:
            observed = observed_by_year.get(point.year)
            if observed is None or observed == 0:
                continue
            comparisons.append(
                ComparisonPoint(
                    year=point.year,
                    observed=observed,
                    modeled=point.value,
                    error_percent=(point.value - observed) / observed * 100.0,
                )
            )
        if comparisons:
            errors = [c.modeled - c.observed for c in comparisons]
            metrics = {
                "observations_compared": len(comparisons),
                "mape_percent": sum(abs(c.error_percent) for c in comparisons)
                / len(comparisons),
                "mae": sum(abs(e) for e in errors) / len(errors),
                "rmse": math.sqrt(sum(e * e for e in errors) / len(errors)),
                "bias_percent": sum(c.error_percent for c in comparisons)
                / len(comparisons),
                "comparator_variable_code": comparator_code,
                "status": "backtest diagnostic for uncalibrated v1 parameters — not predictive validation",
            }
        else:
            warnings.append(
                f"No overlapping observed years for comparator '{comparator_code}' in region {region.region_code}."
            )

    # Persist simulated results for every mapped output variable.
    uncertainty = {"validation_metrics": metrics} if metrics else {
        "validation_metrics": None,
        "note": "no observed comparator ingested yet",
    }
    persisted_outputs = 0
    for output_code, result in outputs.items():
        variable = ontology_repo.get_variable_by_code(db, output_code)
        if variable is None:
            warnings.append(
                f"output '{output_code}' has no registered variable; not persisted"
            )
            continue
        for point in result.points:
            db.add(
                SimulationResult(
                    simulation_run_id=run.id,
                    variable_id=variable.id,
                    region_id=region.id,
                    simulated_value=point.value,
                    unit=result.unit,
                    simulation_timestamp=_now(),
                    uncertainty_metadata=uncertainty,
                    quality_status="SIMULATED",
                )
            )
        persisted_outputs += 1
    db.commit()

    completed_at = _now()
    run.execution_status = "completed"
    run.execution_completed_at = completed_at
    run.execution_duration = (completed_at - started_at).total_seconds()
    hash_input = {
        "model_code": model.model_code,
        "version_number": version.version_number,
        "parameters": params,
        "region_code": region.region_code,
        "inputs": {
            name: [[p.year, p.value] for p in points]
            for name, points in series.items()
        },
    }
    run.reproducibility_hash = hashlib.sha256(
        json.dumps(hash_input, sort_keys=True, default=str).encode()
    ).hexdigest()
    models_repo.save_run(db, run)

    version.validation_metrics = metrics
    db.add(version)
    db.commit()

    return ValidationOut(
        model_id=model.id,
        model_code=model.model_code,
        version_number=version.version_number,
        region_code=region.region_code,
        run_id=run.id,
        status="completed",
        metrics=metrics,
        comparisons=comparisons,
        assumptions=list(primary.assumptions),
        warnings=warnings,
    )
