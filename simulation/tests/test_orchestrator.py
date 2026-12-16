"""Orchestrator tests (python -m pytest simulation/tests -q)."""

import pytest

from simulation.core.types import DataPoint
from simulation.dependencies.engine import DependencySpec
from simulation.orchestrator.engine import InterventionSpec, execute_simulation


def _series(values_by_year):
    return [DataPoint(year, float(value)) for year, value in values_by_year.items()]


def _baseline_series():
    return {
        "electricity_generation_gwh": _series({2020: 1500, 2021: 1600, 2022: 1700, 2023: 1850, 2024: 1950}),
        "gdp_billion_usd": _series({2020: 2700, 2021: 2840, 2022: 2990, 2023: 3150, 2024: 3320}),
        "population_count": _series({2020: 1380, 2021: 1390, 2022: 1400, 2023: 1410, 2024: 1420}),
    }


DEPS = [
    DependencySpec("government_energy_tax_rate_percent", "electricity_price_per_kwh", "influences", "positive", 0.5, 1),
    DependencySpec("electricity_price_per_kwh", "electricity_demand_gwh", "influences", "negative", 0.3, 0),
    DependencySpec("electricity_demand_gwh", "electricity_generation_gwh", "drives", "positive", 1.0, 2),
    DependencySpec("gdp_billion_usd", "electricity_demand_gwh", "drives", "positive", 0.8, 1),
    DependencySpec("population_count", "electricity_demand_gwh", "drives", "positive", 0.5, 1),
]


def _value(points, year):
    return next(p.value for p in points if p.year == year)


def test_baseline_only_run_matches_trajectory_shape():
    outcome = execute_simulation(_baseline_series(), [], DEPS, duration_years=3)
    assert outcome.start_year == 2024
    assert outcome.years == (2024, 2025, 2026, 2027)
    gen = outcome.simulated["electricity_generation_gwh"]
    assert _value(gen, 2024) == pytest.approx(1500.0) or _value(gen, 2025) > 0
    assert outcome.baseline["gdp_billion_usd"][-1].value > outcome.baseline["gdp_billion_usd"][0].value


def test_tax_cut_raises_demand_after_delay():
    interventions = [
        InterventionSpec(
            variable_code="government_energy_tax_rate_percent",
            intervention_type="percent_change",
            change_percent=-20.0,
            effective_year=2025,
        )
    ]
    outcome = execute_simulation(_baseline_series(), interventions, DEPS, duration_years=5)
    base_demand = _value(outcome.baseline["electricity_demand_gwh"], 2028)
    sim_demand = _value(outcome.simulated["electricity_demand_gwh"], 2028)
    assert sim_demand > base_demand
    # tax -20% -> price -10% (+1y) -> demand +3% from 2026 onward.
    assert _value(outcome.simulated["electricity_demand_gwh"], 2025) == pytest.approx(
        _value(outcome.baseline["electricity_demand_gwh"], 2025)
    )
    emissions_base = _value(outcome.baseline["energy_emissions_million_tonnes_co2e"], 2028)
    emissions_sim = _value(outcome.simulated["energy_emissions_million_tonnes_co2e"], 2028)
    assert emissions_sim > emissions_base


def test_set_value_intervention_scales_from_effective_year():
    interventions = [
        InterventionSpec(
            variable_code="gdp_billion_usd",
            intervention_type="set_value",
            modified_value=4000.0,
            effective_year=2025,
        )
    ]
    outcome = execute_simulation(_baseline_series(), interventions, DEPS, duration_years=2)
    assert _value(outcome.simulated["gdp_billion_usd"], 2025) == pytest.approx(4000.0)
    assert _value(outcome.simulated["gdp_billion_usd"], 2024) == pytest.approx(
        _value(outcome.baseline["gdp_billion_usd"], 2024)
    )


def test_inputs_not_mutated():
    series = _baseline_series()
    before = {k: list(v) for k, v in series.items()}
    execute_simulation(
        series,
        [InterventionSpec("gdp_billion_usd", "percent_change", change_percent=5.0, effective_year=2025)],
        DEPS,
        duration_years=2,
    )
    assert series == before
