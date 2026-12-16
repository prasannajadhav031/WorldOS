"""Core simulation types (WORLDOS.md §6.3 simulation/core).

Models are pure functions over annual time series: inputs are DataPoint
lists, outputs are ModelResult objects carrying their assumptions and
warnings so callers (backend validation service, Phase 7 orchestrator) can
persist and display them instead of presenting bare numbers (§7.2.9).
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DataPoint:
    year: int
    value: float


@dataclass(frozen=True)
class ModelResult:
    model_code: str
    output_code: str
    unit: str
    points: tuple[DataPoint, ...]
    assumptions: tuple[str, ...] = ()
    warnings: tuple[str, ...] = field(default_factory=tuple)


def series_to_map(points: list[DataPoint]) -> dict[int, float]:
    """Last value per year (annual extraction from possibly denser series)."""
    return {point.year: point.value for point in sorted(points, key=lambda p: p.year)}


def aligned_years(*series: list[DataPoint]) -> list[int]:
    """Years present in every given series, ascending."""
    maps = [series_to_map(s) for s in series]
    if not maps:
        return []
    common = set(maps[0])
    for mapping in maps[1:]:
        common.intersection_update(mapping)
    return sorted(common)
