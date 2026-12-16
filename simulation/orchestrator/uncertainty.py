"""Parameter-sweep uncertainty bands (WORLDOS.md §6.2 Phase 8).

Deterministic sensitivity ensemble — not a statistical Monte Carlo:
each registered v1 parameter that drives the target variable is varied
±20% one at a time (plus the base run), the full orchestrator is re-run,
and per-year min/median/max across the ensemble form the band. The band
therefore quantifies *parameter sensitivity of this model structure*,
not predictive uncertainty; callers must not present it as a confidence
interval.
"""

import copy
import statistics
from dataclasses import dataclass

from simulation.core.types import DataPoint
from simulation.dependencies.engine import DependencySpec
from simulation.orchestrator.engine import InterventionSpec, execute_simulation


@dataclass(frozen=True)
class BandPoint:
    year: int
    minimum: float
    median: float
    maximum: float


@dataclass(frozen=True)
class UncertaintyResult:
    variable_code: str
    runs: tuple[tuple[str, float | None], ...]  # (label, value at horizon year)
    band: tuple[BandPoint, ...]
    assumptions: tuple[str, ...]


def _param_variants(
    params_by_model: dict[str, dict],
) -> list[tuple[str, dict[str, dict]]]:
    """(label, {model_code: {param: value}}) overrides at ±20%."""
    variants: list[tuple[str, dict[str, dict]]] = [("base", {})]
    tracked = [
        ("electricity_demand_model", "gdp_elasticity"),
        ("electricity_demand_model", "population_elasticity"),
        ("electricity_supply_model", "annual_growth_rate"),
        ("electricity_emissions_model", "emission_factor_t_per_gwh"),
        ("electricity_economic_impact_model", "price_elasticity_of_demand"),
    ]
    for model_code, param in tracked:
        base_value = (params_by_model.get(model_code) or {}).get(param)
        if base_value is None:
            continue
        for label, factor in (("low", 0.8), ("high", 1.2)):
            variants.append(
                (f"{param}-{label}", {model_code: {param: float(base_value) * factor}})
            )
    return variants


def _price_dependency_variant(
    dependencies: list[DependencySpec], factor: float
) -> list[DependencySpec]:
    varied: list[DependencySpec] = []
    for dep in dependencies:
        if dep.source_code == "electricity_price_per_kwh" and dep.target_code == "electricity_demand_gwh":
            dep = DependencySpec(
                source_code=dep.source_code,
                target_code=dep.target_code,
                relationship_type=dep.relationship_type,
                influence_direction=dep.influence_direction,
                elasticity=dep.elasticity * factor,
                time_delay_years=dep.time_delay_years,
                confidence_level=dep.confidence_level,
                validation_status=dep.validation_status,
                dependency_id=dep.dependency_id,
            )
        varied.append(dep)
    return varied


def sweep_uncertainty(
    series_by_code: dict[str, list[DataPoint]],
    interventions: list[InterventionSpec],
    dependencies: list[DependencySpec],
    params_by_model: dict[str, dict] | None = None,
    target_code: str = "electricity_demand_gwh",
    duration_years: int = 10,
    start_year: int | None = None,
) -> UncertaintyResult:
    params_by_model = params_by_model or {}
    runs: list[tuple[str, dict[int, float]]] = []

    for label, overrides in _param_variants(params_by_model):
        merged = copy.deepcopy(params_by_model)
        for model_code, model_params in overrides.items():
            params = dict(merged.get(model_code) or {})
            params.update(model_params)
            merged[model_code] = params
        deps = dependencies
        if label.startswith("price_elasticity_of_demand"):
            factor = 0.8 if label.endswith("low") else 1.2
            deps = _price_dependency_variant(dependencies, factor)
            merged_params = params_by_model  # model override unused for graph path
        else:
            merged_params = merged
        outcome = execute_simulation(
            series_by_code,
            interventions,
            deps,
            params_by_model=merged_params,
            duration_years=duration_years,
            start_year=start_year,
        )
        values = {p.year: p.value for p in outcome.simulated.get(target_code, ())}
        runs.append((label, values))

    if not runs:
        raise ValueError("uncertainty sweep produced no runs")

    all_years = sorted({year for _, values in runs for year in values})
    band: list[BandPoint] = []
    for year in all_years:
        year_values = sorted(values[year] for _, values in runs if year in values)
        if not year_values:
            continue
        band.append(
            BandPoint(
                year=year,
                minimum=year_values[0],
                median=statistics.median(year_values),
                maximum=year_values[-1],
            )
        )

    horizon_year = all_years[-1] if all_years else None
    run_values = tuple(
        (label, values.get(horizon_year) if horizon_year is not None else None)
        for label, values in runs
    )
    return UncertaintyResult(
        variable_code=target_code,
        runs=run_values,
        band=tuple(band),
        assumptions=(
            "Deterministic ±20% one-at-a-time parameter sweep (plus base run); band is parameter sensitivity of this model structure, NOT a statistical confidence interval.",
            "Parameters swept: registry elasticities/growth/factor values (uncalibrated v1).",
        ),
    )
