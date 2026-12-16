"""Pure dependency-engine tests (python -m pytest simulation/tests -q)."""

import pytest

from simulation.dependencies.engine import (
    DependencySpec,
    find_cycles,
    propagate,
)


def _dep(source, target, elasticity=1.0, direction="positive", delay=0, rel="drives"):
    return DependencySpec(
        source_code=source,
        target_code=target,
        relationship_type=rel,
        influence_direction=direction,
        elasticity=elasticity,
        time_delay_years=delay,
    )


CHAIN = [
    _dep("gdp", "demand", elasticity=0.8, delay=1),
    _dep("demand", "generation", elasticity=1.0, delay=2),
    _dep("generation", "emissions", elasticity=1.0, delay=0, rel="emits"),
]


def test_chain_propagation_accumulates_delays():
    result = propagate(CHAIN, "gdp", 10.0)
    by_code = {i.variable_code: i for i in result.impacts}
    assert by_code["demand"].effect_percent == pytest.approx(8.0)
    assert by_code["demand"].arrival_offset_years == 1
    assert by_code["emissions"].arrival_offset_years == 3
    assert by_code["emissions"].path == ("gdp", "demand", "generation", "emissions")


def test_negative_direction_flips_sign():
    deps = [_dep("price", "demand", elasticity=0.3, direction="negative")]
    result = propagate(deps, "price", 10.0)
    assert result.impacts[0].effect_percent == pytest.approx(-3.0)


def test_feedback_cycle_is_detected_and_damped():
    deps = CHAIN + [_dep("generation", "gdp", elasticity=1.25, delay=1, rel="enables")]
    result = propagate(deps, "gdp", 10.0)
    assert result.cycles_detected, "expected the gdp->demand->generation->gdp loop"
    # Terminates despite the cycle, and the start variable reappears damped.
    gdp_impacts = [i for i in result.impacts if i.variable_code == "gdp"]
    assert gdp_impacts
    assert all(abs(i.effect_percent) < 10.0 for i in gdp_impacts)


def test_find_cycles_simple_ring():
    deps = [_dep("a", "b"), _dep("b", "c"), _dep("c", "a"), _dep("c", "d")]
    cycles = find_cycles(deps)
    assert cycles == [("a", "b", "c")]


def test_multiple_paths_superpose():
    deps = [
        _dep("a", "c", elasticity=0.5),
        _dep("a", "b", elasticity=1.0),
        _dep("b", "c", elasticity=0.5),
    ]
    result = propagate(deps, "a", 10.0)
    c_impacts = [i for i in result.impacts if i.variable_code == "c"]
    total = sum(i.effect_percent for i in c_impacts)
    assert total == pytest.approx(10.0)  # direct 5 + via b 5


def test_unknown_start_variable_raises():
    with pytest.raises(ValueError):
        propagate(CHAIN, "nope", 5.0)
