"""Grid-search calibration helpers (Phase 9).

Calibration here is deliberately modest: one-dimensional multiplicative
grid search per parameter (coordinate descent), minimizing in-sample MAPE
against an observed comparator. The result is a new *versioned* parameter
set with its in-sample fit recorded — calibration on the same data used
for fitting is not validation (that is what holdout backtesting is for).
"""

from collections.abc import Callable

DEFAULT_FACTORS = (0.6, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5)


def grid_search_parameter(
    evaluate_mape: Callable[[dict], float | None],
    base_params: dict,
    parameter_name: str,
    factors: tuple[float, ...] = DEFAULT_FACTORS,
) -> tuple[float | None, float | None, list[dict]]:
    """Try factor × current value for one parameter; return (best_value, best_mape, trials).

    ``evaluate_mape(params)`` returns MAPE percent or None when the
    parameter set cannot be evaluated. The incumbent (factor 1.0) is
    always among the candidates, so the result is never worse in-sample.
    """
    current = base_params.get(parameter_name)
    if current is None or not isinstance(current, (int, float)):
        return None, None, []
    trials: list[dict] = []
    best_value: float | None = None
    best_mape: float | None = None
    for factor in factors:
        candidate = float(current) * factor
        trial_params = {**base_params, parameter_name: candidate}
        mape = evaluate_mape(trial_params)
        trials.append({"factor": factor, "value": candidate, "mape_percent": mape})
        if mape is not None and (best_mape is None or mape < best_mape):
            best_mape = mape
            best_value = candidate
    return best_value, best_mape, trials
