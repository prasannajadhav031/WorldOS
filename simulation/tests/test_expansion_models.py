"""Phase 10 trend-model tests (python -m pytest simulation/tests -q)."""

import pytest

from simulation.core.types import DataPoint
from simulation.models.economy.gdp import compute_gdp_projection
from simulation.models.population.projection import compute_population_projection


def _series(values_by_year):
    return [DataPoint(year, float(v)) for year, v in values_by_year.items()]


def test_population_trend_cagr_fallback():
    pop = _series({2020: 1000, 2021: 1010, 2022: 1020, 2023: 1030, 2024: 1041})
    result = compute_population_projection(pop)["population_count"]
    assert result.points[0].value == pytest.approx(1000.0)
    assert result.points[-1].value == pytest.approx(1041.0, rel=0.02)
    assert all(
        b.value > a.value for a, b in zip(result.points, result.points[1:])
    )


def test_population_growth_override():
    pop = _series({2020: 1000, 2024: 1100})
    result = compute_population_projection(pop, {"growth_rate": 0.05})["population_count"]
    assert result.points[-1].value == pytest.approx(1000 * 1.05**4)


def test_gdp_trend_and_empty_guard():
    gdp = _series({2020: 100, 2024: 146})
    result = compute_gdp_projection(gdp)["gdp_billion_usd"]
    assert result.points[0].value == pytest.approx(100.0)
    assert result.points[-1].value == pytest.approx(146.0, rel=0.02)
    with pytest.raises(ValueError):
        compute_gdp_projection([])
    with pytest.raises(ValueError):
        compute_population_projection([])
