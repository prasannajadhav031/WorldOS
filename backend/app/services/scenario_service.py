"""Scenario management + orchestrator execution service (Phase 7).

Isolation (§2.5): scenario runs read baseline observations but only ever
write simulation_runs/results — baseline tables are never mutated here.
Execution is queued (202) and runs in a background task against its own
session; per-year checkpoints are recorded on the run as it progresses.
"""

import hashlib
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from fastapi import HTTPException, status  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.logging import get_logger  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.simulation import (  # noqa: E402
    Scenario,
    ScenarioIntervention,
    SimulationResult,
    SimulationRun,
)
from app.repositories import models as models_repo  # noqa: E402
from app.repositories import ontology as ontology_repo  # noqa: E402
from app.repositories import registry as registry_repo  # noqa: E402
from app.repositories import scenarios as scenario_repo  # noqa: E402
from app.schemas.scenarios import (  # noqa: E402
    ComparePointOut,
    CompareVariableOut,
    InterventionCreate,
    ScenarioCreate,
    ScenarioCompareOut,
    ScenarioUpdate,
)
from app.services import dependency_service  # noqa: E402
from app.services.model_service import _annual_series  # noqa: E402

from simulation.core.types import DataPoint  # noqa: E402
from simulation.orchestrator.engine import InterventionSpec, execute_simulation  # noqa: E402

logger = get_logger(__name__)

BASELINE_VARIABLES = [
    "electricity_generation_gwh",
    "gdp_billion_usd",
    "population_count",
    "electricity_price_per_kwh",
    "government_energy_tax_rate_percent",
]
MODEL_CODES = [
    "electricity_demand_model",
    "electricity_supply_model",
    "electricity_emissions_model",
    "electricity_economic_impact_model",
]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _unprocessable(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def _require_region(db: Session, region_code: str):
    region = registry_repo.get_region_by_code(db, region_code)
    if region is None:
        raise _unprocessable(f"geographic_scope region '{region_code}' not found")
    return region


# --- Scenario / intervention CRUD -----------------------------------------

def create_scenario(db: Session, payload: ScenarioCreate) -> Scenario:
    _require_region(db, payload.geographic_scope)
    data = payload.model_dump()
    duration = data.pop("simulation_duration_years")
    scenario = Scenario(**data, simulation_duration=duration, simulation_status="draft")
    return scenario_repo.create_scenario(db, scenario)


def update_scenario(
    db: Session, scenario: Scenario, payload: ScenarioUpdate
) -> Scenario:
    if scenario.simulation_status == "running":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="cannot edit a scenario while a run is executing",
        )
    changes = payload.model_dump(exclude_unset=True)
    if "simulation_duration_years" in changes:
        scenario.simulation_duration = changes.pop("simulation_duration_years")
    if "geographic_scope" in changes and changes["geographic_scope"] is not None:
        _require_region(db, changes["geographic_scope"])
    for field, value in changes.items():
        setattr(scenario, field, value)
    return scenario_repo.save_scenario(db, scenario)


def add_intervention(
    db: Session, scenario: Scenario, payload: InterventionCreate
) -> ScenarioIntervention:
    if scenario.simulation_status == "running":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="cannot add interventions while a run is executing",
        )
    if ontology_repo.get_variable(db, payload.target_variable_id) is None:
        raise _unprocessable("target_variable_id not found")
    if payload.target_entity_id is not None and registry_repo.get_entity(db, payload.target_entity_id) is None:
        raise _unprocessable("target_entity_id not found")
    if payload.target_region_id is not None and registry_repo.get_region(db, payload.target_region_id) is None:
        raise _unprocessable("target_region_id not found")

    intervention = ScenarioIntervention(
        scenario_id=scenario.id, **payload.model_dump()
    )
    created = scenario_repo.create_intervention(db, intervention)
    if scenario.simulation_status in {"completed", "failed"}:
        # Editing interventions invalidates the previous outcome.
        scenario.simulation_status = "draft"
        scenario_repo.save_scenario(db, scenario)
    return created


# --- Execution --------------------------------------------------------------

def _params_by_model(db: Session) -> dict[str, dict]:
    params: dict[str, dict] = {}
    for code in MODEL_CODES:
        model = models_repo.get_model_by_code(db, code)
        if model is None:
            continue
        version = models_repo.latest_version(db, model.id)
        if version is not None:
            params[code] = {
                p.parameter_name: p.default_value for p in version.parameters
            }
    return params


def _baseline_series(db: Session, region) -> dict[str, list[DataPoint]]:
    return {
        code: _annual_series(db, code, region.id) for code in BASELINE_VARIABLES
    }


def _effective_year(raw: str | None, fallback: int) -> int:
    if raw:
        prefix = raw.strip()[:4]
        if prefix.isdigit():
            return int(prefix)
    return fallback


def _intervention_specs(
    db: Session, scenario: Scenario, series_by_code: dict, start_year: int
) -> list[InterventionSpec]:
    specs: list[InterventionSpec] = []
    interventions = scenario_repo.list_interventions(db, scenario.id)
    for intervention in interventions:
        code = intervention.target_variable.variable_code if intervention.target_variable else None
        if code is None:
            continue
        effective_year = _effective_year(
            intervention.effective_start, start_year + 1
        )
        if intervention.original_value is None and code in series_by_code:
            observed = {
                p.year: p.value for p in series_by_code[code]
            }
            candidates = [y for y in observed if y <= effective_year]
            if candidates:
                intervention.original_value = observed[max(candidates)]
                scenario_repo.save_intervention(db, intervention)
        specs.append(
            InterventionSpec(
                variable_code=code,
                intervention_type=intervention.intervention_type,
                change_percent=intervention.change_percentage,
                modified_value=intervention.modified_value,
                effective_year=effective_year,
            )
        )
    return specs


def _load_inputs(db: Session, scenario: Scenario) -> dict:
    """Shared execution inputs: region, baseline series, model parameters,
    dependency specs and intervention specs (originals captured on rows)."""
    region = _require_region(db, scenario.geographic_scope or "IN")
    series_by_code = _baseline_series(db, region)
    if not series_by_code.get("electricity_generation_gwh"):
        raise ValueError(
            f"no baseline observations for region {region.region_code}; ingest a catalogue dataset first"
        )
    params_by_model = _params_by_model(db)
    specs, dep_warnings = dependency_service._specs(db)
    start_year = scenario.start_time.year if scenario.start_time else None
    provisional_start = start_year or max(
        max(p.year for p in s) for s in series_by_code.values() if s
    )
    intervention_specs = _intervention_specs(db, scenario, series_by_code, provisional_start)
    return {
        "region": region,
        "series_by_code": series_by_code,
        "params_by_model": params_by_model,
        "dependency_specs": specs,
        "dep_warnings": dep_warnings,
        "start_year": start_year,
        "intervention_specs": intervention_specs,
    }


def queue_run(db: Session, scenario: Scenario) -> SimulationRun:
    run = models_repo.create_run(
        db,
        SimulationRun(
            scenario_id=scenario.id,
            model_version_id=None,
            execution_kind="scenario",
            execution_status="queued",
        ),
    )
    scenario.simulation_status = "queued"
    scenario_repo.save_scenario(db, scenario)
    return run


def execute_run(db: Session, scenario: Scenario, run: SimulationRun) -> SimulationRun:
    """Execute one queued scenario run (also used directly by tests)."""
    started_at = _now()
    run.execution_status = "running"
    run.execution_started_at = started_at
    run.checkpoint_reference = f"{run.id}:baseline"
    models_repo.save_run(db, run)
    scenario.simulation_status = "running"
    scenario_repo.save_scenario(db, scenario)

    try:
        inputs = _load_inputs(db, scenario)
        region = inputs["region"]
        series_by_code = inputs["series_by_code"]
        params_by_model = inputs["params_by_model"]
        specs = inputs["dependency_specs"]
        dep_warnings = inputs["dep_warnings"]
        start_year = inputs["start_year"]
        intervention_specs = inputs["intervention_specs"]

        # Bind the run to the demand model version for traceability when present.
        demand_model = models_repo.get_model_by_code(db, "electricity_demand_model")
        if demand_model is not None:
            demand_version = models_repo.latest_version(db, demand_model.id)
            if demand_version is not None:
                run.model_version_id = demand_version.id

        outcome = execute_simulation(
            series_by_code,
            intervention_specs,
            specs,
            params_by_model=params_by_model,
            duration_years=scenario.simulation_duration or 10,
            start_year=start_year,
        )
        run.checkpoint_reference = f"{run.id}:interventions-applied"
        models_repo.save_run(db, run)

        warnings = list(dep_warnings) + list(outcome.warnings)
        baseline_maps = {
            code: {p.year: p.value for p in points}
            for code, points in outcome.baseline.items()
        }
        written = 0
        for code, points in outcome.simulated.items():
            variable = ontology_repo.get_variable_by_code(db, code)
            if variable is None:
                continue
            for point in points:
                baseline_value = baseline_maps.get(code, {}).get(point.year)
                delta_pct = (
                    (point.value / baseline_value - 1.0) * 100.0
                    if baseline_value not in (None, 0)
                    else None
                )
                db.add(
                    SimulationResult(
                        simulation_run_id=run.id,
                        variable_id=variable.id,
                        region_id=region.id,
                        simulated_value=point.value,
                        unit=variable.unit or "unitless",
                        simulation_timestamp=_now(),
                        uncertainty_metadata={
                            "year": point.year,
                            "orchestrator": "phase7-single-pass-v1",
                            "delta_vs_baseline_percent": delta_pct,
                            "warnings": warnings,
                        },
                        quality_status="SIMULATED",
                    )
                )
                written += 1
        db.commit()
        run.checkpoint_reference = f"{run.id}:results-written:{written}"
        models_repo.save_run(db, run)

        completed_at = _now()
        run.execution_status = "completed"
        run.execution_completed_at = completed_at
        run.execution_duration = (completed_at - started_at).total_seconds()
        hash_input = {
            "scenario_id": str(scenario.id),
            "region_code": region.region_code,
            "duration_years": scenario.simulation_duration,
            "interventions": [
                {
                    "variable_code": s.variable_code,
                    "type": s.intervention_type,
                    "change_percent": s.change_percent,
                    "modified_value": s.modified_value,
                    "effective_year": s.effective_year,
                }
                for s in intervention_specs
            ],
            "parameters": params_by_model,
            "inputs": {
                code: [[p.year, p.value] for p in points]
                for code, points in series_by_code.items()
            },
            "dependencies": len(specs),
        }
        run.reproducibility_hash = hashlib.sha256(
            json.dumps(hash_input, sort_keys=True, default=str).encode()
        ).hexdigest()
        run.checkpoint_reference = f"{run.id}:completed-year-{outcome.years[-1]}"
        models_repo.save_run(db, run)
        scenario.simulation_status = "completed"
        scenario_repo.save_scenario(db, scenario)
        return run
    except Exception as exc:
        run.execution_status = "failed"
        run.execution_completed_at = _now()
        run.execution_duration = (run.execution_completed_at - started_at).total_seconds()
        run.error_message = str(exc)
        models_repo.save_run(db, run)
        scenario.simulation_status = "failed"
        scenario_repo.save_scenario(db, scenario)
        raise


def _run_with_own_session(scenario_id, run_id) -> None:
    """Shared executor for both execution modes (in-process background task
    and Celery worker): opens its own session via this module's SessionLocal,
    converts broker string IDs to UUIDs, failures logged not raised."""
    import uuid as _uuid

    scenario_uuid = scenario_id if isinstance(scenario_id, _uuid.UUID) else _uuid.UUID(str(scenario_id))
    run_uuid = run_id if isinstance(run_id, _uuid.UUID) else _uuid.UUID(str(run_id))
    with SessionLocal() as db:
        scenario = scenario_repo.get_scenario(db, scenario_uuid)
        run = db.get(SimulationRun, run_uuid)
        if scenario is None or run is None:
            logger.error(
                "background run missing scenario/run",
                extra={"scenario_id": str(scenario_id), "run_id": str(run_id)},
            )
            return
        try:
            execute_run(db, scenario, run)
        except Exception:
            logger.exception(
                "scenario execution failed",
                extra={"scenario_id": str(scenario_id), "run_id": str(run_id)},
            )


def run_in_background(scenario_id, run_id) -> None:
    """FastAPI BackgroundTasks entry point (default execution backend)."""
    _run_with_own_session(scenario_id, run_id)


# --- Results / compare --------------------------------------------------------

def latest_completed_run(db: Session, scenario_id) -> SimulationRun | None:
    return scenario_repo.latest_run(db, scenario_id, statuses=("completed",))


def compare_scenario(
    db: Session, scenario: Scenario, baseline_scenario_id=None
) -> ScenarioCompareOut:
    region = _require_region(db, scenario.geographic_scope or "IN")
    run = latest_completed_run(db, scenario.id)
    if run is None:
        raise _unprocessable("scenario has no completed run to compare")

    warnings: list[str] = []
    if baseline_scenario_id is not None:
        baseline_run = latest_completed_run(db, baseline_scenario_id)
        if baseline_run is None:
            raise _unprocessable("baseline scenario has no completed run")
        baseline_series = _results_by_variable_year(db, baseline_run.id)
        warnings.append("Baseline taken from the specified scenario's latest completed run.")
    else:
        series_by_code = _baseline_series(db, region)
        specs, dep_warnings = dependency_service._specs(db)
        outcome = execute_simulation(
            series_by_code,
            [],
            specs,
            params_by_model=_params_by_model(db),
            duration_years=scenario.simulation_duration or 10,
            start_year=scenario.start_time.year if scenario.start_time else None,
        )
        baseline_series = {
            code: {p.year: p.value for p in points}
            for code, points in outcome.baseline.items()
        }
        warnings.extend(dep_warnings)
        warnings.extend(outcome.warnings)

    simulated_series = _results_by_variable_year(db, run.id)
    variables: list[CompareVariableOut] = []
    for code in sorted(set(baseline_series) | set(simulated_series)):
        years = sorted(set(baseline_series.get(code, {})) | set(simulated_series.get(code, {})))
        points: list[ComparePointOut] = []
        for year in years:
            baseline_value = baseline_series.get(code, {}).get(year)
            simulated_value = simulated_series.get(code, {}).get(year)
            if baseline_value is not None and simulated_value is not None:
                absolute = simulated_value - baseline_value
                percent = (
                    absolute / baseline_value * 100.0 if baseline_value != 0 else None
                )
            else:
                absolute = percent = None
            points.append(
                ComparePointOut(
                    year=year,
                    baseline=baseline_value,
                    simulated=simulated_value,
                    absolute_diff=absolute,
                    percent_diff=percent,
                )
            )
        variable = ontology_repo.get_variable_by_code(db, code)
        variables.append(
            CompareVariableOut(
                variable_code=code,
                unit=variable.unit if variable else None,
                years=points,
            )
        )

    return ScenarioCompareOut(
        scenario_id=scenario.id,
        baseline_scenario_id=baseline_scenario_id,
        variables=variables,
        assumptions=[
            "Baseline is the no-intervention orchestrator trajectory (or the specified baseline scenario's latest completed run).",
            "Differences are simulated-minus-baseline; all values are SIMULATED diagnostics over assumed v1 parameters.",
        ],
        warnings=warnings,
    )


def _results_by_variable_year(db: Session, run_id) -> dict[str, dict[int, float]]:
    results = scenario_repo.results_for_run(db, run_id)
    by_variable: dict[str, dict[int, float]] = {}
    for result in results:
        variable = ontology_repo.get_variable(db, result.variable_id)
        if variable is None:
            continue
        year = (result.uncertainty_metadata or {}).get("year")
        if not isinstance(year, int):
            continue
        by_variable.setdefault(variable.variable_code, {})[year] = result.simulated_value
    return by_variable


# --- Phase 8: timeline / geo / explanation / uncertainty / export ----------


def _peak_and_first(variable) -> tuple[int | None, int | None, float | None]:
    first_year: int | None = None
    peak_year: int | None = None
    peak_diff: float | None = None
    for point in variable.years:
        if point.percent_diff is None:
            continue
        if first_year is None and abs(point.percent_diff) > 0.01:
            first_year = point.year
        if peak_diff is None or abs(point.percent_diff) > abs(peak_diff):
            peak_diff = point.percent_diff
            peak_year = point.year
    return first_year, peak_year, peak_diff


def get_timeline(db: Session, scenario: Scenario):
    from app.schemas.scenarios import (
        TimelineEventOut,
        TimelineOut,
        TimelineVariableOut,
    )

    compare = compare_scenario(db, scenario, None)
    run = latest_completed_run(db, scenario.id)
    region = _require_region(db, scenario.geographic_scope or "IN")
    start_fallback = run.execution_started_at.year if run and run.execution_started_at else 2026

    events: list[TimelineEventOut] = []
    for intervention in scenario_repo.list_interventions(db, scenario.id):
        year = _effective_year(intervention.effective_start, start_fallback)
        code = intervention.target_variable_code or "variable"
        detail = (
            f"{intervention.change_percentage}%"
            if intervention.change_percentage is not None
            else f"set to {intervention.modified_value}"
        )
        events.append(
            TimelineEventOut(
                year=year,
                kind="intervention",
                variable_code=code,
                description=f"Intervention on {code}: {intervention.intervention_type} {detail}",
            )
        )

    variables: list[TimelineVariableOut] = []
    horizon_year: int | None = None
    for variable in compare.variables:
        if variable.years:
            horizon_year = max(horizon_year or 0, variable.years[-1].year)
        first_year, peak_year, peak_diff = _peak_and_first(variable)
        variables.append(
            TimelineVariableOut(
                variable_code=variable.variable_code,
                first_deviation_year=first_year,
                peak_year=peak_year,
                peak_percent_diff=peak_diff,
            )
        )
        if first_year is not None:
            events.append(
                TimelineEventOut(
                    year=first_year,
                    kind="first_deviation",
                    variable_code=variable.variable_code,
                    description=f"{variable.variable_code} first deviates from baseline",
                )
            )
        if peak_year is not None and peak_diff is not None and abs(peak_diff) > 0.01:
            events.append(
                TimelineEventOut(
                    year=peak_year,
                    kind="peak_deviation",
                    variable_code=variable.variable_code,
                    description=(
                        f"{variable.variable_code} peaks at {peak_diff:+.2f}% vs baseline"
                    ),
                )
            )

    if run is not None and horizon_year is not None:
        events.append(
            TimelineEventOut(
                year=horizon_year,
                kind="run_completed",
                description=f"Run completed (checkpoint {run.checkpoint_reference or 'n/a'})",
            )
        )

    kind_order = {"intervention": 0, "first_deviation": 1, "peak_deviation": 2, "run_completed": 3}
    events.sort(key=lambda e: (e.year, kind_order.get(e.kind, 9), e.variable_code or ""))
    return TimelineOut(
        scenario_id=scenario.id,
        run_id=run.id,  # compare_scenario above requires a completed run
        events=events,
        variables=variables,
    )


def get_geo_impact(db: Session, scenario: Scenario):
    from app.schemas.scenarios import (
        GeoImpactOut,
        GeoImpactRegionOut,
        GeoImpactVariableOut,
    )

    compare = compare_scenario(db, scenario, None)
    region = _require_region(db, scenario.geographic_scope or "IN")
    impacted: list[GeoImpactVariableOut] = []
    for variable in compare.variables:
        first_year, peak_year, peak_diff = _peak_and_first(variable)
        if peak_diff is None or abs(peak_diff) <= 0.01:
            continue
        var = ontology_repo.get_variable_by_code(db, variable.variable_code)
        impacted.append(
            GeoImpactVariableOut(
                variable_code=variable.variable_code,
                name=var.name if var else variable.variable_code,
                peak_percent_diff=peak_diff,
                peak_year=peak_year,
                first_deviation_year=first_year,
            )
        )
    regions = [
        GeoImpactRegionOut(
            region_code=r.region_code,
            region_name=r.region_name,
            region_type=r.region_type,
            is_scenario_region=r.id == region.id,
        )
        for r in registry_repo.list_regions(db)
    ]
    return GeoImpactOut(
        scenario_id=scenario.id,
        region_code=region.region_code,
        region_name=region.region_name,
        note=(
            "Simulation scope is a single region; other regions are listed for "
            "context and are NOT simulated (no impact is claimed for them)."
        ),
        impacted_variables=impacted,
        regions=regions,
    )


def get_explanation(db: Session, scenario: Scenario, variable_code: str):
    from app.schemas.scenarios import ExplanationChainOut, ExplanationOut

    if ontology_repo.get_variable_by_code(db, variable_code) is None:
        raise HTTPException(status_code=404, detail="variable not found")
    inputs = _load_inputs(db, scenario)
    outcome = execute_simulation(
        inputs["series_by_code"],
        inputs["intervention_specs"],
        inputs["dependency_specs"],
        params_by_model=inputs["params_by_model"],
        duration_years=scenario.simulation_duration or 10,
        start_year=inputs["start_year"],
    )
    chains: list[ExplanationChainOut] = []
    for effective_year, impact in outcome.impacts:
        if impact.variable_code != variable_code:
            continue
        explanation = (
            f"{' → '.join(impact.path)}: {impact.effect_percent:+.2f}% on "
            f"{variable_code} arriving +{impact.arrival_offset_years}y after the "
            f"{effective_year} intervention (elasticities/delays from the "
            "dependency registry; assumed v1 unless marked structural)."
        )
        chains.append(
            ExplanationChainOut(
                path=list(impact.path),
                effect_percent=impact.effect_percent,
                arrival_offset_years=impact.arrival_offset_years,
                explanation=explanation,
            )
        )
    chains.sort(key=lambda c: (c.arrival_offset_years, -abs(c.effect_percent)))
    if chains:
        summary = (
            f"{variable_code} is affected by {len(chains)} propagated chain(s) "
            f"in this scenario; largest effect {chains[0].effect_percent:+.2f}% "
            f"({' → '.join(chains[0].path)})."
        )
    else:
        summary = (
            f"No propagated chain reaches {variable_code} from this scenario's "
            "interventions in the current registry."
        )
    return ExplanationOut(
        scenario_id=scenario.id,
        variable_code=variable_code,
        summary=summary,
        chains=chains,
        assumptions=list(outcome.assumptions),
        warnings=list(inputs["dep_warnings"]) + list(outcome.warnings),
    )


def get_uncertainty(db: Session, scenario: Scenario, variable_code: str):
    from app.schemas.scenarios import UncertaintyBandPointOut, UncertaintyOut

    from simulation.orchestrator.uncertainty import sweep_uncertainty

    if ontology_repo.get_variable_by_code(db, variable_code) is None:
        raise HTTPException(status_code=404, detail="variable not found")
    inputs = _load_inputs(db, scenario)
    result = sweep_uncertainty(
        inputs["series_by_code"],
        inputs["intervention_specs"],
        inputs["dependency_specs"],
        params_by_model=inputs["params_by_model"],
        target_code=variable_code,
        duration_years=scenario.simulation_duration or 10,
        start_year=inputs["start_year"],
    )
    return UncertaintyOut(
        scenario_id=scenario.id,
        variable_code=variable_code,
        band=[
            UncertaintyBandPointOut(
                year=p.year, minimum=p.minimum, median=p.median, maximum=p.maximum
            )
            for p in result.band
        ],
        runs=[{"label": label, "value_at_horizon": value} for label, value in result.runs],
        assumptions=list(result.assumptions),
        note=(
            "Parameter-sensitivity band (deterministic ±20% sweep), NOT a "
            "statistical confidence interval; parameters are uncalibrated v1."
        ),
    )


def create_stored_comparison(db: Session, scenario: Scenario, baseline_scenario_id):
    from app.models.simulation import ScenarioComparison

    compare = compare_scenario(db, scenario, baseline_scenario_id)
    peaks = {}
    for variable in compare.variables:
        _, _, peak_diff = _peak_and_first(variable)
        if peak_diff is not None:
            peaks[variable.variable_code] = peak_diff
    metadata = {
        "variable_codes": [v.variable_code for v in compare.variables],
        "peak_percent_diff_by_variable": peaks,
        "computed_at": _now().isoformat(),
        "kind": "scenario_vs_scenario",
        "assumptions": compare.assumptions,
    }
    return scenario_repo.create_comparison(
        db,
        ScenarioComparison(
            baseline_scenario_id=baseline_scenario_id,
            alternative_scenario_id=scenario.id,
            comparison_metadata=metadata,
        ),
    )


def _compare_or_empty(db: Session, scenario: Scenario):
    try:
        return compare_scenario(db, scenario, None), None
    except HTTPException as exc:
        return None, str(exc.detail)


def export_payload(db: Session, scenario: Scenario) -> dict:
    from app.schemas.scenarios import ScenarioOut

    compare, compare_error = _compare_or_empty(db, scenario)
    run = scenario_repo.latest_run(db, scenario.id)
    return {
        "exported_at": _now().isoformat(),
        "disclaimer": (
            "SIMULATED diagnostics over uncalibrated v1 model parameters. "
            "Not observed data and not validated forecasts."
        ),
        "scenario": ScenarioOut.model_validate(scenario).model_dump(mode="json"),
        "interventions": [
            {
                "target_variable_code": i.target_variable_code,
                "intervention_type": i.intervention_type,
                "change_percentage": i.change_percentage,
                "modified_value": i.modified_value,
                "original_value": i.original_value,
                "effective_start": i.effective_start,
                "assumptions": i.assumptions,
            }
            for i in scenario_repo.list_interventions(db, scenario.id)
        ],
        "latest_run": (
            {
                "run_id": str(run.id),
                "status": run.execution_status,
                "kind": run.execution_kind,
                "checkpoint_reference": run.checkpoint_reference,
                "reproducibility_hash": run.reproducibility_hash,
                "error_message": run.error_message,
            }
            if run
            else None
        ),
        "compare": compare.model_dump(mode="json") if compare else None,
        "compare_unavailable_reason": compare_error,
    }


def export_csv(db: Session, scenario: Scenario) -> str:
    import csv
    import io

    compare, _ = _compare_or_empty(db, scenario)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["year", "variable_code", "unit", "baseline", "simulated", "absolute_diff", "percent_diff", "quality_status"]
    )
    if compare is not None:
        for variable in compare.variables:
            for point in variable.years:
                writer.writerow(
                    [
                        point.year,
                        variable.variable_code,
                        variable.unit or "",
                        point.baseline,
                        point.simulated,
                        point.absolute_diff,
                        point.percent_diff,
                        "SIMULATED",
                    ]
                )
    return buffer.getvalue()


def report_markdown(db: Session, scenario: Scenario) -> str:
    from app.repositories import data as data_repo

    payload = export_payload(db, scenario)
    compare = payload["compare"]
    lines: list[str] = [
        f"# Scenario report: {scenario.scenario_name}",
        "",
        f"- Generated: {payload['exported_at']}",
        f"- Status: {scenario.simulation_status}",
        f"- Region: {scenario.geographic_scope} · Duration: {scenario.simulation_duration} years",
        f"- Latest run: {payload['latest_run']}",
        "",
        "> SIMULATED diagnostics over uncalibrated v1 parameters — not observed data, not validated forecasts.",
        "",
        "## Interventions",
        "",
    ]
    if payload["interventions"]:
        for item in payload["interventions"]:
            value = (
                f"{item['change_percentage']}%"
                if item["change_percentage"] is not None
                else f"set to {item['modified_value']}"
            )
            lines.append(
                f"- {item['target_variable_code']}: {item['intervention_type']} {value}"
                f" from {item['effective_start'] or 'scenario start'}"
            )
    else:
        lines.append("- None (baseline reproduction)")

    lines += ["", "## Key impacts (peak simulated-vs-baseline)", ""]
    if compare:
        for variable in compare["variables"]:
            peak_year, peak_diff = None, None
            for point in variable["years"]:
                if point["percent_diff"] is not None and (
                    peak_diff is None or abs(point["percent_diff"]) > abs(peak_diff)
                ):
                    peak_diff = point["percent_diff"]
                    peak_year = point["year"]
            if peak_diff is not None:
                lines.append(
                    f"- {variable['variable_code']}: {peak_diff:+.2f}% in {peak_year} ({variable['unit'] or 'unitless'})"
                )
    else:
        lines.append(f"- Unavailable: {payload['compare_unavailable_reason']}")

    lines += ["", "## Assumptions", ""]
    if compare:
        for assumption in compare["assumptions"]:
            lines.append(f"- {assumption}")

    lines += ["", "## Data sources (provenance)", ""]
    for source in data_repo.list_data_sources(db):
        lines.append(
            f"- {source.provider_name} — {source.dataset_name} ({source.licence or 'licence unspecified'})"
        )

    lines += [
        "",
        "## Uncertainty note",
        "",
        "Parameter sensitivity is available via POST /scenarios/{id}/uncertainty "
        "(deterministic ±20% sweep band — not a confidence interval).",
        "",
    ]
    return "\n".join(lines)
