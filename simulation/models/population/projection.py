"""Population trend projection model (WORLDOS.md §6.2 Phase 10).

Exponential trend from the first observed year: growth is either the
registered ``growth_rate`` parameter or, when 0, the CAGR of the most
recent up-to-10-year window in the input series itself. This is a
demographic trend extrapolation — no fertility/mortality/migration
component model is implied.
"""

from simulation.core.types import DataPoint, ModelResult, series_to_map

MODEL_CODE = "population_projection_model"

DEFAULT_PARAMS = {
    # 0 = derive growth from the recent CAGR of the input series.
    "growth_rate": 0.0,
}


def _recent_cagr(points: list[DataPoint], window: int = 10) -> float:
    ordered = sorted(points, key=lambda p: p.year)
    if len(ordered) < 2:
        return 0.0
    tail = ordered[-min(len(ordered), window + 1) :]
    first, last = tail[0], tail[-1]
    years = last.year - first.year
    if years <= 0 or first.value <= 0:
        return 0.0
    return (last.value / first.value) ** (1.0 / years) - 1.0


def compute_population_projection(
    population: list[DataPoint],
    params: dict | None = None,
) -> dict[str, ModelResult]:
    merged = {**DEFAULT_PARAMS, **(params or {})}
    series = series_to_map(population)
    if not series:
        raise ValueError("population series is empty")
    years = sorted(series)
    base_year = years[0]
    growth = float(merged["growth_rate"])
    if growth == 0.0:
        growth = _recent_cagr(population)
        growth_source = "recent-window CAGR of the input series"
    else:
        growth_source = "registered growth_rate parameter"

    points = tuple(
        DataPoint(year, series[base_year] * (1.0 + growth) ** (year - base_year))
        for year in years
    )
    return {
        "population_count": ModelResult(
            MODEL_CODE,
            "population_count",
            "persons",
            points,
            (
                f"Exponential trend from {base_year} at growth {growth:g}/yr ({growth_source}).",
                "No fertility/mortality/migration components; national annual scale only.",
            ),
        )
    }
