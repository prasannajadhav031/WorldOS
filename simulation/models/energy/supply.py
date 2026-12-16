"""Electricity supply model (WORLDOS.md §6.2 Phase 5).

Trend-compounding supply projection from a base year:

    supply(t) = generation(base) * (1 + growth_rate)^(t - base)

Optionally compared against a demand series to report adequacy
(supply/demand ratio per year). The growth rate is an **uncalibrated v1
assumption** in the registry; validation backtests the trend against
observed generation history.
"""

from simulation.core.types import DataPoint, ModelResult, series_to_map

MODEL_CODE = "electricity_supply_model"

DEFAULT_PARAMS = {
    "annual_growth_rate": 0.04,
    "reserve_margin": 0.10,
}


def compute_supply(
    generation: list[DataPoint],
    demand: list[DataPoint] | None = None,
    params: dict | None = None,
) -> dict[str, ModelResult]:
    merged = {**DEFAULT_PARAMS, **(params or {})}
    gen = series_to_map(generation)
    if not gen:
        raise ValueError("generation series is empty")
    years = sorted(gen)
    base = years[0]
    growth = float(merged["annual_growth_rate"])
    reserve_margin = float(merged["reserve_margin"])

    points = tuple(
        DataPoint(year, gen[base] * (1.0 + growth) ** (year - base)) for year in years
    )
    assumptions = (
        f"Base-year generation {gen[base]:g} GWh in {base} compounded at {growth:g}/yr (uncalibrated v1 assumption).",
        f"Reserve margin parameter {reserve_margin:g} recorded for adequacy checks (not added to energy).",
    )
    results: dict[str, ModelResult] = {
        "electricity_generation_gwh": ModelResult(
            MODEL_CODE, "electricity_generation_gwh", "GWh", points, assumptions
        )
    }

    if demand:
        demand_map = series_to_map(demand)
        ratios = tuple(
            DataPoint(year, gen[year] / demand_map[year])
            for year in years
            if year in demand_map and demand_map[year] != 0
        )
        if ratios:
            results["supply_demand_ratio"] = ModelResult(
                MODEL_CODE,
                "supply_demand_ratio",
                "ratio",
                ratios,
                assumptions
                + ("Adequacy > 1 means modelled supply exceeds modelled demand that year.",),
            )
    return results
