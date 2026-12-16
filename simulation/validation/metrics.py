"""Fit metrics for model/observed comparison pairs (Phase 9).

Shared by backtesting and calibration so every reported number is computed
one way. Metrics are diagnostics over historical fit — a low MAPE on
in-sample data is not evidence of predictive validity.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ComparisonPair:
    year: int
    observed: float
    modeled: float

    @property
    def error_percent(self) -> float:
        return (self.modeled - self.observed) / self.observed * 100.0


def compute_metrics(pairs: list[ComparisonPair]) -> dict:
    usable = [p for p in pairs if p.observed != 0]
    if not usable:
        return {
            "observations_compared": 0,
            "mae": None,
            "rmse": None,
            "mape_percent": None,
            "bias_percent": None,
        }
    errors = [p.modeled - p.observed for p in usable]
    return {
        "observations_compared": len(usable),
        "mae": sum(abs(e) for e in errors) / len(errors),
        "rmse": math.sqrt(sum(e * e for e in errors) / len(errors)),
        "mape_percent": sum(abs(p.error_percent) for p in usable) / len(usable),
        "bias_percent": sum(p.error_percent for p in usable) / len(usable),
    }


def align_pairs(
    modeled: dict[int, float],
    observed: dict[int, float],
    years: set[int] | None = None,
) -> list[ComparisonPair]:
    common = sorted(set(modeled) & set(observed))
    if years is not None:
        common = [y for y in common if y in years]
    return [
        ComparisonPair(year=y, observed=observed[y], modeled=modeled[y])
        for y in common
        if observed[y] != 0
    ]
