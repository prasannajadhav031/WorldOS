"""Analytics schemas (WORLDOS.md §2.6, §4.7 indicator requirements).

Every indicator carries value, unit, observed date, data status
(OBSERVED/ESTIMATED/SIMULATED/UNKNOWN), and its provenance source — the
minimum §4.7 requires before a number may be shown in the UI.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas.data import DataSourceSummary


class IndicatorOut(BaseModel):
    variable_id: uuid.UUID
    variable_code: str
    name: str
    unit: str
    value: float
    status: str
    observed_at: datetime
    region_id: uuid.UUID | None
    data_source: DataSourceSummary | None


class SeriesPointOut(BaseModel):
    observed_at: datetime
    recorded_at: datetime
    value: float
    unit: str
    status: str
    data_source: DataSourceSummary | None


class SeriesOut(BaseModel):
    variable_id: uuid.UUID
    variable_code: str
    name: str
    unit: str | None
    points: list[SeriesPointOut]
