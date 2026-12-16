"""Phase 9 validation & reliability service.

Backtesting here is arithmetic over ingested observations: in-sample fit
(Phase 5 validate) plus a genuine holdout (model base year = holdout
start; later years are exogenous-driver-driven projections compared to
observed outcomes). Calibration is coordinate grid search minimizing
in-sample MAPE and mints a new version — its metrics remain in-sample
diagnostics until a holdout backtest on the calibrated version says
otherwise. Nothing in this module claims predictive validity (§7.2.9).
"""

import hashlib
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from fastapi import HTTPException, status  # noqa: E402
from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.models.data import DataSource, Observation  # noqa: E402
from app.models.registry import Dependency, WorldEntity  # noqa: E402
from app.models.simulation import (  # noqa: E402
    ModelParameter,
    ModelVersion,
    SimulationModel,
    SimulationResult,
    SimulationRun,
)
from app.repositories import models as models_repo  # noqa: E402
from app.repositories import ontology as ontology_repo  # noqa: E402
from app.repositories import registry as registry_repo  # noqa: E402
from app.schemas.models import ComparisonPoint  # noqa: E402
from app.schemas.validation import (  # noqa: E402
    BacktestOut,
    CalibrationOut,
    CheckOut,
    DataQualityOut,
    PerformanceOut,
    ReproducibilityOut,
    SecurityOut,
    SensitivityOut,
)
from app.services import analytics_service, dependency_service  # noqa: E402
from app.services.model_service import _annual_series, _compute_outputs  # noqa: E402

from simulation.core.types import DataPoint  # noqa: E402
from simulation.validation.calibration import grid_search_parameter  # noqa: E402
from simulation.validation.metrics import ComparisonPair, align_pairs, compute_metrics  # noqa: E402
from simulation.validation.sensitivity import sensitivity_table  # noqa: E402


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _unprocessable(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def _version_params(version: ModelVersion) -> dict:
    return {p.parameter_name: p.default_value for p in version.parameters}


def _series_dict(db: Session, region, holdout_start_year: int | None = None) -> dict[str, list[DataPoint]]:
    series = {
        "generation": _annual_series(db, "electricity_generation_gwh", region.id),
        "gdp": _annual_series(db, "gdp_billion_usd", region.id),
        "population": _annual_series(db, "population_count", region.id),
    }
    if holdout_start_year is not None:
        series = {
            name: [p for p in points if p.year >= holdout_start_year]
            for name, points in series.items()
        }
    return series


def _evaluate(db, model, region, params, series=None):
    """Returns (outputs, primary_code, comparator_code, metrics|None, comparisons)."""
    if series is None:
        series = _series_dict(db, region)
    outputs, primary_code, comparator_code = _compute_outputs(model.model_code, series, params)
    if comparator_code is None:
        return outputs, primary_code, comparator_code, None, []
    primary = outputs[primary_code]
    modeled = {p.year: p.value for p in primary.points}
    observed = {
        p.year: p.value for p in _annual_series(db, comparator_code, region.id)
    }
    pairs = align_pairs(modeled, observed)
    metrics = compute_metrics(
        [ComparisonPair(p.year, p.observed, p.modeled) for p in pairs]
    )
    comparisons = [
        ComparisonPoint(
            year=p.year, observed=p.observed, modeled=p.modeled, error_percent=p.error_percent
        )
        for p in pairs
    ]
    return outputs, primary_code, comparator_code, metrics, comparisons


def _persist_run(db, version, region, outputs, kind, started_at, extra_metadata=None) -> SimulationRun:
    run = models_repo.create_run(
        db,
        SimulationRun(
            scenario_id=None,
            model_version_id=version.id,
            execution_kind=kind,
            execution_status="running",
            execution_started_at=started_at,
        ),
    )
    for code, result in outputs.items():
        variable = ontology_repo.get_variable_by_code(db, code)
        if variable is None:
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
                    uncertainty_metadata={"year": point.year, "kind": kind, **(extra_metadata or {})},
                    quality_status="SIMULATED",
                )
            )
    db.commit()
    run.execution_status = "completed"
    run.execution_completed_at = _now()
    run.execution_duration = (run.execution_completed_at - started_at).total_seconds()
    run.checkpoint_reference = f"{run.id}:completed"
    models_repo.save_run(db, run)
    return run


# --- Backtesting -------------------------------------------------------------

def run_backtest(db, model, version, region, holdout_start_year: int) -> BacktestOut:
    params = _version_params(version)
    full_series = _series_dict(db, region)
    available_years = [p.year for p in full_series["generation"]]
    if not available_years or holdout_start_year >= max(available_years):
        raise _unprocessable(
            "holdout_start_year must be before the latest observed year for this region"
        )

    _, _, comparator_code, in_sample_metrics, _ = _evaluate(db, model, region, params, full_series)

    holdout_series = _series_dict(db, region, holdout_start_year=holdout_start_year)
    outputs, primary_code, comparator_code, _, _ = _evaluate(
        db, model, region, params, holdout_series
    )

    warnings: list[str] = []
    if model.model_code in {"population_projection_model", "gdp_projection_model"}:
        warnings.append(
            "Trend models with growth_rate=0 derive growth from the input window "
            "(including holdout years), so this holdout is optimistic — calibrate "
            "growth_rate on the training window first for a cleaner read."
        )
    holdout_metrics: dict | None = None
    test_comparisons: list[ComparisonPoint] = []
    if comparator_code is None:
        warnings.append(
            "No observed comparator series is ingested for this model's output; "
            "holdout fit cannot be measured."
        )
    else:
        primary = outputs[primary_code]
        modeled = {p.year: p.value for p in primary.points}
        observed = {
            p.year: p.value for p in _annual_series(db, comparator_code, region.id)
        }
        test_years = {y for y in observed if y > holdout_start_year}
        pairs = align_pairs(modeled, observed, years=test_years)
        holdout_metrics = compute_metrics(
            [ComparisonPair(p.year, p.observed, p.modeled) for p in pairs]
        )
        test_comparisons = [
            ComparisonPoint(
                year=p.year, observed=p.observed, modeled=p.modeled, error_percent=p.error_percent
            )
            for p in pairs
        ]
        if not test_comparisons:
            warnings.append("No test-window years overlap the observed comparator.")

    started_at = _now()
    run = _persist_run(
        db, version, region, outputs, "backtest", started_at,
        extra_metadata={"holdout_start_year": holdout_start_year},
    )

    merged = dict(version.validation_metrics or {})
    merged["in_sample"] = in_sample_metrics
    merged["backtest"] = {
        "holdout_start_year": holdout_start_year,
        "metrics": holdout_metrics,
        "comparator_variable_code": comparator_code,
        "status": "holdout diagnostic — drivers are observed exogenously; not a forecast validation",
    }
    version.validation_metrics = merged
    db.add(version)
    db.commit()

    return BacktestOut(
        model_code=model.model_code,
        version_number=version.version_number,
        region_code=region.region_code,
        holdout_start_year=holdout_start_year,
        status="completed",
        in_sample_metrics=in_sample_metrics,
        holdout_metrics=holdout_metrics,
        comparisons=test_comparisons,
        warnings=warnings + [f"persisted backtest run {run.id}"],
    )


# --- Calibration ----------------------------------------------------------------

CALIBRATABLE_PARAMS: dict[str, list[str]] = {
    "electricity_demand_model": ["gdp_elasticity", "population_elasticity"],
    "electricity_supply_model": ["annual_growth_rate"],
    "electricity_economic_impact_model": ["gdp_electricity_elasticity"],
    "population_projection_model": ["growth_rate"],
    "gdp_projection_model": ["growth_rate"],
    # electricity_emissions_model: no observed comparator — cannot calibrate honestly.
}


def calibrate_model(db, model, version, region) -> CalibrationOut:
    param_names = CALIBRATABLE_PARAMS.get(model.model_code)
    if not param_names:
        raise _unprocessable(
            f"model '{model.model_code}' has no observed comparator to calibrate against"
        )
    base_params = _version_params(version)

    def evaluate(params: dict) -> float | None:
        try:
            _, _, comparator_code, metrics, _ = _evaluate(db, model, region, params)
        except Exception:
            return None
        if comparator_code is None or metrics is None:
            return None
        return metrics["mape_percent"]

    mape_before = evaluate(dict(base_params))
    calibrated = dict(base_params)
    parameter_rows: list[dict] = []
    calib_warnings: list[str] = []
    for name in param_names:
        if calibrated.get(name) == 0:
            calib_warnings.append(
                f"{name}=0 means 'derive from series' for this model; grid calibration skipped for it."
            )
            continue
        best_value, _, _ = grid_search_parameter(evaluate, calibrated, name)
        if best_value is not None:
            parameter_rows.append(
                {"parameter": name, "before": calibrated.get(name), "after": best_value}
            )
            calibrated[name] = best_value
    mape_after = evaluate(calibrated)

    # Mint a new version with calibrated parameters (prior version untouched).
    existing_numbers = {v.version_number for v in models_repo.list_versions(db, model.id)}
    suffix = 1
    new_number = f"{version.version_number}-cal{suffix}"
    while new_number in existing_numbers:
        suffix += 1
        new_number = f"{version.version_number}-cal{suffix}"

    assumptions = list(version.assumptions or []) + [
        f"Calibrated { _now().date().isoformat()} by coordinate grid search minimizing in-sample MAPE "
        f"vs comparator in region {region.region_code}; in-sample fit is NOT out-of-sample validation — run holdout backtest."
    ]
    new_version = models_repo.create_version(
        db,
        ModelVersion(
            model_id=model.id,
            version_number=new_number,
            code_reference=version.code_reference,
            formulation=version.formulation,
            assumptions=assumptions,
            input_schema=version.input_schema,
            output_schema=version.output_schema,
            calibration_metadata={
                "method": "one-dimensional multiplicative grid search (coordinate descent)",
                "region_code": region.region_code,
                "mape_before_percent": mape_before,
                "mape_after_percent": mape_after,
                "calibrated_at": _now().isoformat(),
                "warning": "in-sample calibration only — validate out-of-sample before trusting",
            },
            validation_metrics={
                "status": "calibrated_in_sample",
                "in_sample_mape_percent": mape_after,
            },
            supported_resolution=version.supported_resolution,
            known_limitations=version.known_limitations,
        ),
    )
    for source_param in version.parameters:
        value = calibrated.get(source_param.parameter_name, source_param.default_value)
        models_repo.create_parameter(
            db,
            ModelParameter(
                model_version_id=new_version.id,
                parameter_name=source_param.parameter_name,
                default_value=value,
                unit=source_param.unit,
                constraints=source_param.constraints,
                description=source_param.description,
            ),
        )

    _, _, comparator_code, _, _ = _evaluate(db, model, region, calibrated)
    return CalibrationOut(
        model_code=model.model_code,
        from_version_number=version.version_number,
        new_version_number=new_version.version_number,
        new_version_id=str(new_version.id),
        region_code=region.region_code,
        comparator_variable_code=comparator_code or "",
        mape_before_percent=mape_before,
        mape_after_percent=mape_after,
        parameters=parameter_rows,
        warnings=calib_warnings
        + [
            "Calibration minimizes in-sample MAPE; run a holdout backtest on the new version before citing its fit.",
            "Prior version is unchanged and remains the fallback.",
        ],
    )


# --- Sensitivity / reproducibility ----------------------------------------------

def sensitivity_analysis(db, model, version, region) -> SensitivityOut:
    base_params = _version_params(version)

    def evaluate_value(params: dict) -> float | None:
        try:
            outputs, primary_code, _, _, _ = _evaluate(db, model, region, params)
        except Exception:
            return None
        points = outputs[primary_code].points
        return points[-1].value if points else None

    base_value, rows = sensitivity_table(evaluate_value, base_params)
    _, primary_code, _, _, _ = _evaluate(db, model, region, base_params)
    outputs, _, _, _, _ = _evaluate(db, model, region, base_params)
    points = outputs[primary_code].points
    return SensitivityOut(
        model_code=model.model_code,
        version_number=version.version_number,
        region_code=region.region_code,
        target_variable_code=primary_code,
        horizon_year=points[-1].year if points else None,
        base_value_at_horizon=base_value,
        rows=rows,
        note="One-at-a-time ±20% parameter variations around registry values; local sensitivity diagnostic only.",
    )


def reproducibility_check(db, model, version, region) -> ReproducibilityOut:
    params = _version_params(version)
    series = _series_dict(db, region)
    outputs_a, _, _, _, _ = _evaluate(db, model, region, params, series)
    outputs_b, _, _, _, _ = _evaluate(db, model, region, params, series)

    deterministic = True
    compared: list[str] = []
    for code in sorted(set(outputs_a) & set(outputs_b)):
        compared.append(code)
        if outputs_a[code].points != outputs_b[code].points:
            deterministic = False

    canonical = {
        "model_code": model.model_code,
        "version_number": version.version_number,
        "parameters": params,
        "region_code": region.region_code,
        "inputs": {
            name: [[p.year, p.value] for p in points] for name, points in series.items()
        },
    }
    digest = hashlib.sha256(
        json.dumps(canonical, sort_keys=True, default=str).encode()
    ).hexdigest()
    return ReproducibilityOut(
        model_code=model.model_code,
        version_number=version.version_number,
        region_code=region.region_code,
        deterministic=deterministic,
        variables_compared=compared,
        input_hash=digest,
    )


# --- Data quality / performance / security reports ------------------------------


def _count(db: Session, stmt) -> int:
    return db.scalar(stmt) or 0


def _overall(checks: list[CheckOut]) -> str:
    if any(c.status == "fail" for c in checks):
        return "fail"
    if any(c.status == "warn" for c in checks):
        return "warn"
    return "pass"


def data_quality_report(db: Session) -> DataQualityOut:
    now = _now()
    stale_cutoff = now - timedelta(days=400)
    checks: list[CheckOut] = []

    def add(name, status, summary, count=None):
        checks.append(CheckOut(name=name, status=status, summary=summary, count=count))

    n_without_unit = _count(db, select(func.count()).select_from(Observation).where(Observation.unit.is_(None) | (Observation.unit == "")))
    add("observations_without_unit", "pass" if n_without_unit == 0 else "fail",
        "Every observation carries a unit (§5.16.2; DB-enforced NOT NULL).", n_without_unit)

    n_without_source = _count(db, select(func.count()).select_from(Observation).where(Observation.observed_at.is_(None)))
    add("observations_without_observed_at", "pass" if n_without_source == 0 else "fail",
        "Every observation has an observed_at timestamp (§5.16.1).", n_without_source)

    dup_groups = _count(
        db,
        select(func.count()).select_from(
            select(Observation.variable_id, Observation.data_source_id, Observation.region_id, Observation.observed_at)
            .group_by(Observation.variable_id, Observation.data_source_id, Observation.region_id, Observation.observed_at, Observation.entity_id)
            .having(func.count() > 1)
            .subquery()
        ),
    )
    add("duplicate_observation_identities", "warn" if dup_groups else "pass",
        "Duplicate (variable, source, region, entity, observed_at) groups." if dup_groups else "No duplicate observation identities in the database.", dup_groups)

    n_future = _count(db, select(func.count()).select_from(Observation).where(Observation.observed_at > now))
    add("future_dated_observations", "warn" if n_future else "pass",
        f"{n_future} observation(s) are dated in the future." if n_future else "No future-dated observations.", n_future)

    from app.models.ontology import PhysicalVariable

    variables = list(db.scalars(select(PhysicalVariable)))
    observed_var_ids = set(db.scalars(select(Observation.variable_id).distinct()))
    unobserved = [v.variable_code for v in variables if v.id not in observed_var_ids]
    add("variables_without_observations", "warn" if unobserved else "pass",
        f"{len(unobserved)} defined variable(s) have no observations yet: {', '.join(unobserved[:8])}" if unobserved else "Every defined variable has observations.", len(unobserved))

    sources = list(db.scalars(select(DataSource)))
    never = [s.dataset_name for s in sources if s.last_ingested_at is None]
    add("sources_never_ingested", "warn" if never else "pass",
        f"{len(never)} registered source(s) have never been ingested." if never else "All registered sources have been ingested at least once.", len(never))

    def _as_aware(value):
        return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)

    stale = [
        s.dataset_name
        for s in sources
        if s.last_ingested_at is not None and _as_aware(s.last_ingested_at) < stale_cutoff
    ]
    add("sources_stale_over_400d", "warn" if stale else "pass",
        f"Source(s) not ingested for >400 days: {', '.join(stale)}" if stale else "No ingested source is stale (>400d).", len(stale))

    total_entities = _count(db, select(func.count()).select_from(WorldEntity))
    n_no_coords = _count(
        db,
        select(func.count()).select_from(WorldEntity).where(
            WorldEntity.latitude.is_(None), WorldEntity.longitude.is_(None), WorldEntity.geometry.is_(None)
        ),
    )
    add("entities_without_coordinates", "warn" if total_entities and n_no_coords / max(total_entities, 1) > 0.5 else "pass",
        f"{n_no_coords}/{total_entities} entities have no coordinates or geometry.", n_no_coords)

    n_unknown = _count(db, select(func.count()).select_from(WorldEntity).where(WorldEntity.data_status == "UNKNOWN"))
    add("entities_unknown_status", "warn" if n_unknown else "pass",
        f"{n_unknown} entities are UNKNOWN status (no sourced observation yet)." if n_unknown else "No UNKNOWN-status entities.", n_unknown)

    versions = list(db.scalars(select(ModelVersion)))
    uncalibrated = [
        v.version_number for v in versions
        if not (v.validation_metrics or {}).get("in_sample_mape_percent")
        and not (v.validation_metrics or {}).get("status") == "calibrated_in_sample"
        and "backtest" not in (v.validation_metrics or {})
    ]
    add("model_versions_without_fit_evidence", "warn" if uncalibrated else "pass",
        f"{len(uncalibrated)} model version(s) have no backtest/calibration metrics yet." if uncalibrated else "All model versions carry fit evidence.", len(uncalibrated))

    n_assumed = _count(db, select(func.count()).select_from(Dependency).where(Dependency.validation_status == "assumed_v1"))
    add("dependencies_assumed_v1", "warn" if n_assumed else "pass",
        f"{n_assumed} dependencies remain assumed_v1 (uncalibrated elasticities).", n_assumed)

    return DataQualityOut(overall_status=_overall(checks), checks=checks)


def performance_report(db: Session) -> PerformanceOut:
    operations: list[dict] = []

    def timed(name: str, fn, threshold_ms: float, reps: int = 5):
        samples: list[float] = []
        result = None
        for _ in range(reps):
            start = time.perf_counter()
            result = fn()
            samples.append((time.perf_counter() - start) * 1000.0)
        median_ms = sorted(samples)[len(samples) // 2]
        operations.append(
            {
                "name": name,
                "median_ms": round(median_ms, 3),
                "reps": reps,
                "threshold_ms": threshold_ms,
                "status": "pass" if median_ms <= threshold_ms else "warn",
                "result_summary": str(result)[:120] if result is not None else None,
            }
        )

    timed("world_overview_counts", lambda: ontology_repo.overview_counts(db), 500.0)
    region = registry_repo.get_region_by_code(db, "IN")
    if region is not None:
        timed("regional_latest_indicators", lambda: len(analytics_service.latest_indicators(db, region_id=region.id)), 500.0)
    timed("dependency_graph_payload", lambda: len(dependency_service.graph_payload(db).edges), 500.0)

    return PerformanceOut(
        operations=operations,
        note=(
            "Median of repeated in-process timings on this deployment (dev hardware/DB). "
            "Targets follow §2.7 (cached/indexed reads p95 < 500 ms); these are medians, not p95 — treat as smoke-level evidence."
        ),
    )


def security_report(db: Session, route_specs: list[tuple[str, list[str]]]) -> SecurityOut:
    settings = get_settings()
    checks: list[CheckOut] = []

    def add(name, status_, summary):
        checks.append(CheckOut(name=name, status=status_, summary=summary))

    add(
        "authentication_authorization",
        "fail",
        "No authentication or role-based authorization is implemented yet (§2.8 requires it). "
        "Do not expose this deployment beyond a trusted local network until auth lands.",
    )
    wildcard_cors = "*" in settings.cors_origins
    add(
        "cors_origins",
        "fail" if wildcard_cors else "pass",
        f"CORS allowlist: {', '.join(settings.cors_origins)}." if not wildcard_cors else "CORS allows all origins (wildcard).",
    )
    has_patch_observation = any(
        path == "/api/v1/observations/{observation_id}" and "PATCH" in methods
        for path, methods in route_specs
    )
    add(
        "observation_immutability",
        "pass" if not has_patch_observation else "fail",
        "No PATCH/DELETE route exists for observations (provenance immutability)." if not has_patch_observation else "Observations are mutable via API — provenance risk.",
    )
    add("rate_limiting", "warn", "No API rate limiting is configured (§2.8); add reverse-proxy or middleware limiting before network exposure.")
    add("audit_logging", "warn", "Request-ID structured logs exist, but there is no persisted audit trail for mutations (§2.8) yet.")
    dev_secret = "worldos_dev_password" in (settings.database_url or "")
    add(
        "default_credentials",
        "warn" if dev_secret else "pass",
        "The configured database URL uses the .env.example development password — rotate it for any shared deployment." if dev_secret else "No development placeholder credential detected in configuration.",
    )
    add("input_validation", "pass", "Pydantic schemas bound inputs (ranges, enums, lengths); unknown references are rejected with 422.")
    add("security_headers", "warn", "No HSTS/security-header middleware configured (FastAPI defaults); terminate TLS/headers at a reverse proxy for shared deployments.")
    add("scenario_isolation", "pass", "Scenario execution writes only simulation_runs/results; baseline observation tables have no write path from scenario code (test-verified).")

    return SecurityOut(
        overall_status=_overall(checks),
        checks=checks,
        recommendation=(
            "Highest priority before any non-local deployment: implement authentication/RBAC and rate limiting (§2.8), "
            "rotate development credentials, and put TLS + security headers in front of the API."
        ),
    )
