"""Electricity demand model (WORLDOS.md §1.8, §6.2 Phase 5).

Accounting/elasticity model, deliberately transparent:

    demand(t) = demand(base) * (GDP(t)/GDP(base))^gdp_elasticity
                             * (POP(t)/POP(base))^pop_elasticity

The baseline demand is proxied by observed generation in the base year
(losses, imports/exports, and unmet demand are ignored — recorded in the
result assumptions). Industrial/household splits apply fixed share
parameters to the total; the residual is other sectors (agriculture,
commercial, transport, losses).

Parameters are **uncalibrated v1 assumptions** (see docs/architecture.md);
the backend validation service backtests this model against history and
reports fit metrics rather than claiming validated accuracy.
"""

from simulation.core.types import DataPoint, ModelResult, aligned_years, series_to_map

MODEL_CODE = "electricity_demand_model"

DEFAULT_PARAMS = {
    "gdp_elasticity": 0.8,
    "population_elasticity": 0.5,
    "industrial_share": 0.42,
    "household_share": 0.33,
}


def compute_demand(
    generation: list[DataPoint],
    gdp: list[DataPoint],
    population: list[DataPoint],
    params: dict | None = None,
) -> dict[str, ModelResult]:
    merged = {**DEFAULT_PARAMS, **(params or {})}
    years = aligned_years(generation, gdp, population)
    if not years:
        raise ValueError("no overlapping years across generation/GDP/population series")

    gen = series_to_map(generation)
    gdp_map = series_to_map(gdp)
    pop_map = series_to_map(population)
    base = years[0]
    base_demand = gen[base]
    gdp_e = float(merged["gdp_elasticity"])
    pop_e = float(merged["population_elasticity"])
    industrial_share = float(merged["industrial_share"])
    household_share = float(merged["household_share"])

    total: list[DataPoint] = []
    industrial: list[DataPoint] = []
    household: list[DataPoint] = []
    for year in years:
        factor = (gdp_map[year] / gdp_map[base]) ** gdp_e * (pop_map[year] / pop_map[base]) ** pop_e
        demand = base_demand * factor
        total.append(DataPoint(year, demand))
        industrial.append(DataPoint(year, demand * industrial_share))
        household.append(DataPoint(year, demand * household_share))

    assumptions = (
        f"Baseline demand proxied by observed generation in {base} ({base_demand:g} GWh); losses/trade ignored.",
        f"GDP elasticity {gdp_e:g}, population elasticity {pop_e:g} (uncalibrated v1 assumptions).",
        f"Industrial share {industrial_share:g}, household share {household_share:g} of total demand; remainder is other sectors.",
    )
    return {
        "electricity_demand_gwh": ModelResult(
            MODEL_CODE, "electricity_demand_gwh", "GWh", tuple(total), assumptions
        ),
        "industrial_electricity_consumption_gwh": ModelResult(
            MODEL_CODE,
            "industrial_electricity_consumption_gwh",
            "GWh",
            tuple(industrial),
            assumptions,
        ),
        "household_electricity_consumption_gwh": ModelResult(
            MODEL_CODE,
            "household_electricity_consumption_gwh",
            "GWh",
            tuple(household),
            assumptions,
        ),
    }
