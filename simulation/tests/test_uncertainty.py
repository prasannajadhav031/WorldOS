"""Uncertainty sweep tests (python -m pytest simulation/tests -q)."""

import pytest

from simulation.core.types import DataPoint
from simulation.dependencies.engine import DependencySpec
from simulation.orchestrator.engine import InterventionSpec
from simulation.orchestrator.uncertainty import sweep_uncertainty

SERIES = {
    "electricity_generation_gwh": [DataPoint(2020, 1500.0), DataPoint(2024, 1950.0)],
    "gdp_billion_usd": [DataPoint(2020, 2700.0), DataPoint(2024, 3320.0)],
    "population_count": [DataPoint(2020, 1380.0), DataPoint(2024, 1420.0)],
}
PARAMS = {
    "electricity_demand_model": {"gdp_elasticity": 0.8, "population_elasticity": 0.5, "industrial_share": 0.42, "household_share": 0.33},
    "electricity_supply_model": {"annual_growth_rate": 0.04},
    "electricity_emissions_model": {"emission_factor_t_per_gwh": 700.0},
}
DEPS = [
    DependencySpec("government_energy_tax_rate_percent", "electricity_price_per_kwh", "influences", "positive", 0.5, 1),
    DependencySpec("electricity_price_per_kwh", "electricity_demand_gwh", "influences", "negative", 0.3, 0),
]


def test_sweep_band_brackets_base_and_is_ordered():
    result = sweep_uncertainty(
        SERIES,
        [InterventionSpec("government_energy_tax_rate_percent", "percent_change", -20.0, None, 2025)],
        DEPS,
        PARAMS,
        target_code="electricity_demand_gwh",
        duration_years=3,
    )
    assert result.variable_code == "electricity_demand_gwh"
    assert result.band
    for point in result.band:
        assert point.minimum <= point.median <= point.maximum
    labels = {label for label, _ in result.runs}
    assert "base" in labels
    assert any(label.endswith("gdp_elasticity-high") for label in labels)
    # GDP elasticity sweep must actually move demand.
    values = dict(result.runs)
    assert values["gdp_elasticity-high"] > values["base"]


def test_emissions_sweep_responds_to_factor():
    result = sweep_uncertainty(
        SERIES, [], DEPS, PARAMS,
        target_code="energy_emissions_million_tonnes_co2e",
        duration_years=2,
    )
    values = dict(result.runs)
    assert values["emission_factor_t_per_gwh-high"] > values["base"] > values["emission_factor_t_per_gwh-low"]
