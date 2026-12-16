"""Phase 9 pure validation tests (python -m pytest simulation/tests -q)."""

import pytest

from simulation.validation.calibration import grid_search_parameter
from simulation.validation.metrics import ComparisonPair, align_pairs, compute_metrics
from simulation.validation.sensitivity import sensitivity_table


def test_metrics_known_values():
    pairs = [
        ComparisonPair(2000, observed=100.0, modeled=110.0),
        ComparisonPair(2001, observed=200.0, modeled=190.0),
    ]
    metrics = compute_metrics(pairs)
    assert metrics["observations_compared"] == 2
    assert metrics["mae"] == pytest.approx(10.0)
    assert metrics["mape_percent"] == pytest.approx((10.0 + 5.0) / 2)
    assert metrics["bias_percent"] == pytest.approx((10.0 - 5.0) / 2)


def test_metrics_empty_pairs():
    metrics = compute_metrics([])
    assert metrics["observations_compared"] == 0
    assert metrics["mape_percent"] is None


def test_align_pairs_filters_years_and_zeros():
    pairs = align_pairs(
        {2000: 1.0, 2001: 2.0, 2002: 3.0},
        {2000: 1.0, 2001: 0.0, 2002: 2.0},
        years={2002},
    )
    assert [(p.year, p.observed, p.modeled) for p in pairs] == [(2002, 2.0, 3.0)]


def test_grid_search_finds_better_parameter():
    # True optimum at elasticity 1.2 when base is 1.0 (factor 1.2 not in grid
    # factors except 1.25 close) — evaluate MAPE = |value-1.2|*100.
    def evaluate(params):
        return abs(params["elasticity"] - 1.2) * 100.0

    best_value, best_mape, trials = grid_search_parameter(
        evaluate, {"elasticity": 1.0}, "elasticity"
    )
    assert best_value == pytest.approx(1.25)
    assert best_mape == pytest.approx(5.0)
    assert len(trials) == 7


def test_grid_search_skips_non_numeric():
    best_value, best_mape, trials = grid_search_parameter(
        lambda p: 1.0, {"label": "abc"}, "label"
    )
    assert best_value is None and best_mape is None and trials == []


def test_sensitivity_orders_by_impact():
    def evaluate(params):
        return params["a"] * 2.0 + params["b"] * 10.0

    base_value, rows = sensitivity_table(evaluate, {"a": 10.0, "b": 1.0, "label": "x"})
    assert base_value == pytest.approx(30.0)
    # b has larger leverage: +20% on b -> +6.67% output; a -> +13.3%? a contrib 20/30.
    assert rows[0]["parameter"] == "a"
    assert all(r["parameter"] != "label" for r in rows)
