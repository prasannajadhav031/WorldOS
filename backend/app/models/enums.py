"""Shared enumerations (WORLDOS.md §5.13 data-status classifications)."""

from enum import StrEnum


class DataStatus(StrEnum):
    """Standard classification for every world value (§4.10, §5.13).

    Estimated data must remain distinguishable from observed data, and
    simulated results must never be presented as observations.
    """

    OBSERVED = "OBSERVED"
    ESTIMATED = "ESTIMATED"
    SIMULATED = "SIMULATED"
    UNKNOWN = "UNKNOWN"


class OperationalStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    UNKNOWN = "unknown"
