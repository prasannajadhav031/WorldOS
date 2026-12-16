"""One-at-a-time sensitivity sweeps (Phase 9).

Varies each numeric parameter ±20% around its registered value and
measures the relative change in a target output at the horizon year.
This is a local sensitivity diagnostic of the model structure — not a
global uncertainty quantification.
"""

from collections.abc import Callable


def sensitivity_table(
    evaluate_value: Callable[[dict], float | None],
    base_params: dict,
    factors: tuple[float, ...] = (0.8, 1.2),
) -> tuple[float | None, list[dict]]:
    """Returns (base_value, rows sorted by |delta_percent| desc).

    Each row: {parameter, factor, parameter_value, output_value, delta_percent}
    where delta is vs the base run's output value.
    """
    base_value = evaluate_value(dict(base_params))
    if base_value is None or base_value == 0:
        return base_value, []
    rows: list[dict] = []
    for name, current in base_params.items():
        if not isinstance(current, (int, float)):
            continue
        for factor in factors:
            trial = {**base_params, name: float(current) * factor}
            value = evaluate_value(trial)
            if value is None:
                continue
            rows.append(
                {
                    "parameter": name,
                    "factor": factor,
                    "parameter_value": float(current) * factor,
                    "output_value": value,
                    "delta_percent": (value / base_value - 1.0) * 100.0,
                }
            )
    rows.sort(key=lambda r: abs(r["delta_percent"]), reverse=True)
    return base_value, rows
