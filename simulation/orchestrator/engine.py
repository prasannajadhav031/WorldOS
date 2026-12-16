"""Simulation orchestrator (WORLDOS.md §6.2 Phase 7, §2.3 component 10/12).

Execution is a documented single-pass composition, not a coupled solver:

1. **Baseline trajectories** are built from observed annual series by the
   Phase 5 models (supply trend → generation; GDP/population drivers
   extrapolated at their recent CAGR → demand model; emissions identity).
2. **Interventions** transform baseline trajectories from their effective
   year (percent level-shift, or set-value with baseline growth preserved).
3. **Dependency propagation** (Phase 6 engine) spreads intervention deltas
   through the registered graph with delays/damped feedback; impacts are
   applied multiplicatively to the trajectories from their arrival year.
4. **Emissions identity** is recomputed last from final generation so the
   electricity-sector accounting stays consistent.

Everything returned is labelled with assumptions; outputs are SIMULATED
diagnostics over uncalibrated v1 parameters, never validated forecasts.
Scenario state isolation is the caller's DB concern: this module is pure
and never mutates its inputs.
"""

from dataclasses import dataclass

from simulation.core.types import DataPoint, series_to_map
from simulation.dependencies.engine import DependencySpec, propagate
from simulation.models.economy.impact import DEFAULT_PARAMS as IMPACT_PARAMS
from simulation.models.energy.demand import compute_demand
from simulation.models.energy.supply import compute_supply
from simulation.models.environment.emissions import compute_emissions


@dataclass(frozen=True)
class InterventionSpec:
    variable_code: str
    intervention_type: str  # "percent_change" | "set_value"
    change_percent: float | None = None
    modified_value: float | None = None
    effective_year: int | None = None


@dataclass(frozen=True)
class SimulationOutcome:
    start_year: int
    years: tuple[int, ...]
    baseline: dict[str, tuple[DataPoint, ...]]
    simulated: dict[str, tuple[DataPoint, ...]]
    impacts: tuple
    cycles_detected: tuple[tuple[str, ...], ...]
    assumptions: tuple[str, ...]
    warnings: tuple[str, ...]


def _growth_rate(points: list[DataPoint], window: int = 5) -> float:
    """Mean annual growth over the last `window` intervals; 0 if unknown."""
    ordered = sorted(points, key=lambda p: p.year)
    if len(ordered) < 2:
        return 0.0
    tail = ordered[-min(len(ordered), window + 1) :]
    first, last = tail[0], tail[-1]
    years = last.year - first.year
    if years <= 0 or first.value == 0:
        return 0.0
    return (last.value / first.value) ** (1.0 / years) - 1.0


def _extrapolate(
    points: list[DataPoint], years: list[int]
) -> dict[int, float]:
    """Observed values plus CAGR extrapolation beyond the last observation."""
    series = series_to_map(points)
    if not series:
        return {}
    growth = _growth_rate(points)
    last_year = max(series)
    last_value = series[last_year]
    result = dict(series)
    value = last_value
    for year in range(last_year + 1, max(years) + 1):
        value = value * (1.0 + growth)
        result[year] = value
    return result


def _points(years: list[int], values: dict[int, float]) -> tuple[DataPoint, ...]:
    return tuple(DataPoint(year, values[year]) for year in years if year in values)


def build_baseline_trajectories(
    series_by_code: dict[str, list[DataPoint]],
    params_by_model: dict[str, dict] | None = None,
    duration_years: int = 10,
    start_year: int | None = None,
) -> tuple[dict[str, tuple[DataPoint, ...]], int, list[str]]:
    """Baseline (no-intervention) trajectories for modeled variables."""
    params_by_model = params_by_model or {}
    warnings: list[str] = []

    generation = series_by_code.get("electricity_generation_gwh", [])
    gdp = series_by_code.get("gdp_billion_usd", [])
    population = series_by_code.get("population_count", [])
    if not generation:
        raise ValueError("baseline requires an electricity_generation_gwh series")

    if start_year is None:
        candidate_years = [
            max(p.year for p in series)
            for series in (generation, gdp, population)
            if series
        ]
        start_year = max(candidate_years) if candidate_years else max(p.year for p in generation)

    years = list(range(start_year, start_year + duration_years + 1))

    # Drivers extrapolated to the horizon (observed kept where present).
    gdp_map = _extrapolate(gdp, years) if gdp else {}
    pop_map = _extrapolate(population, years) if population else {}
    if not gdp_map or not pop_map:
        raise ValueError("baseline requires gdp_billion_usd and population_count series")

    gen_map = series_to_map(generation)
    base_year = min(gen_map)
    # Supply trajectory: dummy future points only carry their years.
    extended_generation = [DataPoint(y, gen_map.get(y, 0.0)) for y in sorted(set(gen_map) | set(years))]
    supply = compute_supply(
        extended_generation,
        params=params_by_model.get("electricity_supply_model"),
    )["electricity_generation_gwh"]
    supply_map = {p.year: p.value for p in supply.points}

    def series_points(mapping: dict[int, float]) -> list[DataPoint]:
        return [DataPoint(y, mapping[y]) for y in sorted(mapping)]

    demand_outputs = compute_demand(
        series_points(supply_map),
        series_points(gdp_map),
        series_points(pop_map),
        params=params_by_model.get("electricity_demand_model"),
    )
    emissions = compute_emissions(
        series_points(supply_map),
        params=params_by_model.get("electricity_emissions_model"),
    )

    trajectories: dict[str, tuple[DataPoint, ...]] = {
        "electricity_generation_gwh": _points(years, supply_map),
        "gdp_billion_usd": _points(years, gdp_map),
        "population_count": _points(years, pop_map),
        "electricity_demand_gwh": _points(
            years, {p.year: p.value for p in demand_outputs["electricity_demand_gwh"].points}
        ),
        "industrial_electricity_consumption_gwh": _points(
            years,
            {
                p.year: p.value
                for p in demand_outputs["industrial_electricity_consumption_gwh"].points
            },
        ),
        "household_electricity_consumption_gwh": _points(
            years,
            {
                p.year: p.value
                for p in demand_outputs["household_electricity_consumption_gwh"].points
            },
        ),
        "energy_emissions_million_tonnes_co2e": _points(
            years,
            {
                p.year: p.value
                for p in emissions["energy_emissions_million_tonnes_co2e"].points
            },
        ),
    }

    # Observed-only variables with a constant latest-value trajectory
    # (price/tax have no ingested baseline in the MVP slice; if a series
    # exists it is carried flat and explicitly warned about).
    for code in ("electricity_price_per_kwh", "government_energy_tax_rate_percent"):
        observed = series_to_map(series_by_code.get(code, []))
        if observed:
            latest_year = max(observed)
            trajectories[code] = _points(years, {y: observed[latest_year] for y in years})
            warnings.append(
                f"{code}: no projection model yet — carried flat at latest observed value ({latest_year})."
            )

    return trajectories, start_year, warnings


def _apply_interventions(
    trajectories: dict[str, tuple[DataPoint, ...]],
    interventions: list[InterventionSpec],
    default_effective_year: int,
) -> tuple[dict[str, list[DataPoint]], list[tuple[str, int, float]], list[str]]:
    """Returns (modified trajectories, [(code, effective_year, delta_pct)], warnings)."""
    current: dict[str, list[DataPoint]] = {
        code: list(points) for code, points in trajectories.items()
    }
    deltas: list[tuple[str, int, float]] = []
    warnings: list[str] = []

    for spec in interventions:
        effective = spec.effective_year or default_effective_year
        points = current.get(spec.variable_code)
        if spec.intervention_type == "percent_change":
            if spec.change_percent is None:
                warnings.append(f"{spec.variable_code}: percent_change without change_percent skipped.")
                continue
            deltas.append((spec.variable_code, effective, float(spec.change_percent)))
            if points is None:
                warnings.append(
                    f"{spec.variable_code}: no baseline trajectory; delta propagated via graph only."
                )
                continue
            factor = 1.0 + float(spec.change_percent) / 100.0
            current[spec.variable_code] = [
                DataPoint(p.year, p.value * factor if p.year >= effective else p.value)
                for p in points
            ]
        elif spec.intervention_type == "set_value":
            if spec.modified_value is None:
                warnings.append(f"{spec.variable_code}: set_value without modified_value skipped.")
                continue
            if points is None:
                warnings.append(f"{spec.variable_code}: set_value without baseline trajectory skipped.")
                continue
            by_year = {p.year: p.value for p in points}
            base_value = by_year.get(effective)
            if base_value is None:
                # Nearest available year at/after effective.
                later = [y for y in sorted(by_year) if y >= effective]
                if not later:
                    warnings.append(f"{spec.variable_code}: set_value effective year beyond baseline; skipped.")
                    continue
                effective = later[0]
                base_value = by_year[effective]
            if base_value == 0:
                warnings.append(f"{spec.variable_code}: baseline value is zero at effective year; skipped.")
                continue
            delta_pct = (float(spec.modified_value) / base_value - 1.0) * 100.0
            deltas.append((spec.variable_code, effective, delta_pct))
            current[spec.variable_code] = [
                DataPoint(
                    p.year,
                    float(spec.modified_value) * (p.value / base_value)
                    if p.year >= effective
                    else p.value,
                )
                for p in points
            ]
        else:
            warnings.append(f"{spec.variable_code}: unknown intervention_type {spec.intervention_type!r} skipped.")

    return current, deltas, warnings


def execute_simulation(
    series_by_code: dict[str, list[DataPoint]],
    interventions: list[InterventionSpec],
    dependencies: list[DependencySpec],
    params_by_model: dict[str, dict] | None = None,
    duration_years: int = 10,
    start_year: int | None = None,
    max_depth: int = 6,
) -> SimulationOutcome:
    """Run baseline → interventions → graph propagation → emissions identity."""
    params_by_model = params_by_model or {}
    baseline, resolved_start, warnings = build_baseline_trajectories(
        series_by_code, params_by_model, duration_years, start_year
    )
    years = [p.year for p in next(iter(baseline.values()))]
    assumptions: list[str] = [
        "Single-pass composition: Phase 5 models build baselines, interventions shift trajectories, Phase 6 graph propagates deltas with delays/damped feedback, emissions identity recomputed last.",
        "Drivers (GDP/population) extrapolate beyond observations at their recent CAGR; all projected values are SIMULATED.",
        "Intervention percent changes are permanent level shifts from their effective year.",
    ]
    assumptions.extend(warnings)

    simulated, deltas, apply_warnings = _apply_interventions(
        baseline, interventions, resolved_start + 1
    )
    warnings.extend(apply_warnings)

    all_impacts = []
    cycles: set[tuple[str, ...]] = set()
    for code, effective_year, delta_pct in deltas:
        if delta_pct == 0:
            continue
        result = propagate(dependencies, code, delta_pct, max_depth=max_depth)
        cycles.update(result.cycles_detected)
        for impact in result.impacts:
            all_impacts.append((effective_year, impact))

    # Apply graph impacts multiplicatively from their arrival year.
    for effective_year, impact in all_impacts:
        points = simulated.get(impact.variable_code)
        if points is None:
            continue
        arrival = effective_year + impact.arrival_offset_years
        factor = 1.0 + impact.effect_percent / 100.0
        if factor < 0:
            factor = 0.0
        simulated[impact.variable_code] = [
            DataPoint(p.year, p.value * factor if p.year >= arrival else p.value)
            for p in points
        ]

    # Emissions identity recomputed from final generation.
    if "electricity_generation_gwh" in simulated:
        emissions = compute_emissions(
            simulated["electricity_generation_gwh"],
            params=params_by_model.get("electricity_emissions_model"),
        )["energy_emissions_million_tonnes_co2e"]
        by_year = {p.year: p.value for p in emissions.points}
        if "energy_emissions_million_tonnes_co2e" in simulated:
            simulated["energy_emissions_million_tonnes_co2e"] = [
                DataPoint(p.year, by_year.get(p.year, p.value))
                for p in simulated["energy_emissions_million_tonnes_co2e"]
            ]

    return SimulationOutcome(
        start_year=resolved_start,
        years=tuple(years),
        baseline=baseline,
        simulated={code: tuple(points) for code, points in simulated.items()},
        impacts=tuple(all_impacts),
        cycles_detected=tuple(sorted(cycles)),
        assumptions=tuple(assumptions),
        warnings=tuple(warnings),
    )


__all__ = [
    "IMPACT_PARAMS",
    "InterventionSpec",
    "SimulationOutcome",
    "build_baseline_trajectories",
    "execute_simulation",
]
