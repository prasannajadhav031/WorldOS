"""Electricity emissions model (WORLDOS.md §1.8 emissions, §6.2 Phase 5).

    emissions_mt(t) = generation_gwh(t) * emission_factor_t_per_gwh / 1e6

The emission factor is a single grid-average assumption (uncalibrated v1
parameter in the model registry, order 700 tCO2/GWh for a coal-heavy grid).
It does not model fuel mix, plant efficiency, or non-CO2 pollutants, and
its output is an electricity-sector estimate — not total national emissions.
"""

from simulation.core.types import DataPoint, ModelResult, series_to_map

MODEL_CODE = "electricity_emissions_model"

DEFAULT_PARAMS = {
    "emission_factor_t_per_gwh": 700.0,
}


def compute_emissions(
    generation: list[DataPoint],
    params: dict | None = None,
) -> dict[str, ModelResult]:
    merged = {**DEFAULT_PARAMS, **(params or {})}
    factor = float(merged["emission_factor_t_per_gwh"])
    gen = series_to_map(generation)
    if not gen:
        raise ValueError("generation series is empty")

    points = tuple(
        DataPoint(year, gen[year] * factor / 1_000_000.0) for year in sorted(gen)
    )
    assumptions = (
        f"Grid-average emission factor {factor:g} tCO2/GWh applied uniformly (uncalibrated v1 assumption).",
        "Electricity-sector CO2 only; fuel mix and plant efficiency are not modelled.",
    )
    return {
        "energy_emissions_million_tonnes_co2e": ModelResult(
            MODEL_CODE,
            "energy_emissions_million_tonnes_co2e",
            "million_tonnes_co2e",
            points,
            assumptions,
        )
    }
