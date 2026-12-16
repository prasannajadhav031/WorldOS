"""Pure-model tests (run from repo root: python -m pytest simulation/tests -q)."""

import pytest

from simulation.core.types import DataPoint
from simulation.models.economy.impact import compute_price_impact
from simulation.models.energy.demand import compute_demand
from simulation.models.energy.supply import compute_supply
from simulation.models.environment.emissions import compute_emissions


def _series(values):
    return [DataPoint(2000 + i, float(v)) for i, v in enumerate(values)]


GENERATION = _series([1000, 1100, 1210])
GDP = _series([100, 110, 121])
POPULATION = _series([1000, 1010, 1020])


def test_demand_baseline_year_equals_generation():
    results = compute_demand(GENERATION, GDP, POPULATION)
    total = results["electricity_demand_gwh"]
    assert total.points[0].value == pytest.approx(1000.0)
    assert total.points[-1].value > total.points[0].value


def test_demand_sector_splits_are_shares_of_total():
    results = compute_demand(GENERATION, GDP, POPULATION)
    total = results["electricity_demand_gwh"].points[-1].value
    industrial = results["industrial_electricity_consumption_gwh"].points[-1].value
    household = results["household_electricity_consumption_gwh"].points[-1].value
    assert industrial == pytest.approx(total * 0.42)
    assert household == pytest.approx(total * 0.33)
    assert industrial + household < total


def test_demand_aligns_on_common_years_only():
    shifted_gdp = [DataPoint(2001, 110.0), DataPoint(2002, 121.0), DataPoint(2003, 133.0)]
    results = compute_demand(GENERATION, shifted_gdp, POPULATION)
    years = [p.year for p in results["electricity_demand_gwh"].points]
    assert years == [2001, 2002]


def test_supply_compounds_at_growth_rate():
    results = compute_supply(GENERATION, params={"annual_growth_rate": 0.10})
    points = results["electricity_generation_gwh"].points
    assert points[0].value == pytest.approx(1000.0)
    assert points[1].value == pytest.approx(1100.0)
    assert points[2].value == pytest.approx(1210.0)


def test_supply_adequacy_ratio_when_demand_given():
    demand = _series([1000, 1000, 1000])
    results = compute_supply(GENERATION, demand=demand, params={"annual_growth_rate": 0.0})
    ratio = results["supply_demand_ratio"].points
    assert ratio[0].value == pytest.approx(1.0)
    assert ratio[-1].value == pytest.approx(1.21)


def test_emissions_conversion():
    results = compute_emissions(_series([1000]), params={"emission_factor_t_per_gwh": 700.0})
    point = results["energy_emissions_million_tonnes_co2e"].points[0]
    assert point.value == pytest.approx(0.7)  # 1000 GWh * 700 t/GWh = 0.7 Mt


def test_price_impact_direction_and_magnitude():
    results = compute_price_impact(-10.0, GENERATION, GDP)
    demand = results["electricity_demand_gwh"]
    # -10% price with elasticity -0.3 -> +3% demand vs generation baseline.
    assert demand.points[0].value == pytest.approx(1030.0)
    gdp_result = results["gdp_billion_usd"]
    assert gdp_result.points[0].value > GDP[0].value


def test_models_reject_empty_overlap():
    with pytest.raises(ValueError):
        compute_demand([], GDP, POPULATION)
    with pytest.raises(ValueError):
        compute_emissions([])
