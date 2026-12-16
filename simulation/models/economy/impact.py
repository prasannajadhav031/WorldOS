"""Electricity price / economic impact model (WORLDOS.md §1.8 experiment,
§6.2 Phase 5).

Transparent elasticity chain for a price intervention (e.g. the §1.8
reference experiment — reducing an electricity/fuel tax):

    demand_change_pct = price_elasticity * price_change_pct
    implied_gdp(t)    = GDP(base) * (demand(t)/demand(base))^(1/gdp_elasticity)

The GDP linkage inverts the demand model's GDP elasticity so the two
models stay consistent. Both elasticities are **uncalibrated v1
assumptions**; outputs are labelled SIMULATED with assumptions attached
and must not be presented as validated forecasts (§7.2.9).
Historical validation inverts observed generation changes into implied
GDP and compares against observed GDP.
"""

from simulation.core.types import DataPoint, ModelResult, aligned_years, series_to_map

MODEL_CODE = "electricity_economic_impact_model"

DEFAULT_PARAMS = {
    "price_elasticity_of_demand": -0.3,
    "gdp_electricity_elasticity": 0.8,
}


def compute_price_impact(
    price_change_percent: float,
    generation: list[DataPoint],
    gdp: list[DataPoint],
    params: dict | None = None,
) -> dict[str, ModelResult]:
    merged = {**DEFAULT_PARAMS, **(params or {})}
    price_e = float(merged["price_elasticity_of_demand"])
    gdp_e = float(merged["gdp_electricity_elasticity"])
    if gdp_e == 0:
        raise ValueError("gdp_electricity_elasticity must be non-zero")

    gen = series_to_map(generation)
    gdp_map = series_to_map(gdp)
    years = aligned_years(generation, gdp)
    if not years:
        raise ValueError("no overlapping years across generation/GDP series")

    demand_change_pct = price_e * price_change_percent
    factor = 1.0 + demand_change_pct / 100.0
    if factor <= 0:
        raise ValueError("price change implies non-positive demand factor")

    demand_points = tuple(DataPoint(y, gen[y] * factor) for y in years)
    base = years[0]
    base_gen = gen[base]
    gdp_points = tuple(
        DataPoint(y, gdp_map[base] * ((gen[y] * factor) / base_gen) ** (1.0 / gdp_e))
        for y in years
    )

    assumptions = (
        f"Price elasticity of demand {price_e:g} applied to {price_change_percent:g}% price change (uncalibrated v1 assumption).",
        f"Implied GDP uses inverse GDP-electricity elasticity {gdp_e:g} for consistency with the demand model.",
        "Single national price shock; no sectoral, fiscal-revenue, or behavioural feedbacks modelled.",
    )
    return {
        "electricity_demand_gwh": ModelResult(
            MODEL_CODE, "electricity_demand_gwh", "GWh", demand_points, assumptions
        ),
        "gdp_billion_usd": ModelResult(
            MODEL_CODE, "gdp_billion_usd", "billion_usd", gdp_points, assumptions
        ),
    }


def implied_gdp_from_generation(
    generation: list[DataPoint],
    gdp: list[DataPoint],
    params: dict | None = None,
) -> dict[str, ModelResult]:
    """Historical inversion used for validation: implied GDP from observed
    generation changes (price_change = 0)."""
    return compute_price_impact(0.0, generation, gdp, params)
