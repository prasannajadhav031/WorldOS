"""GDP trend projection model (WORLDOS.md §6.2 Phase 10).

Exponential trend companion to the electricity-linked economic impact
model: growth is the registered ``growth_rate`` parameter or, when 0,
the CAGR of the most recent up-to-10-year window. This is a baseline
trend path for backtesting/orchestration drivers — not a macroeconomic
forecast model.
"""

from simulation.core.types import DataPoint, ModelResult, series_to_map
from simulation.models.population.projection import _recent_cagr

MODEL_CODE = "gdp_projection_model"

DEFAULT_PARAMS = {
    # 0 = derive growth from the recent CAGR of the input series.
    "growth_rate": 0.0,
}


def compute_gdp_projection(
    gdp: list[DataPoint],
    params: dict | None = None,
) -> dict[str, ModelResult]:
    merged = {**DEFAULT_PARAMS, **(params or {})}
    series = series_to_map(gdp)
    if not series:
        raise ValueError("gdp series is empty")
    years = sorted(series)
    base_year = years[0]
    growth = float(merged["growth_rate"])
    if growth == 0.0:
        growth = _recent_cagr(gdp)
        growth_source = "recent-window CAGR of the input series"
    else:
        growth_source = "registered growth_rate parameter"

    points = tuple(
        DataPoint(year, series[base_year] * (1.0 + growth) ** (year - base_year))
        for year in years
    )
    return {
        "gdp_billion_usd": ModelResult(
            MODEL_CODE,
            "gdp_billion_usd",
            "billion_usd",
            points,
            (
                f"Exponential trend from {base_year} at growth {growth:g}/yr ({growth_source}).",
                "Trend baseline only; no sectoral, fiscal, or shock modeling.",
            ),
        )
    }
