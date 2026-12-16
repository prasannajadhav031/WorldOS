"""Analytics schemas (WORLDOS.md §2.6, §4.7 indicator requirements).

Every indicator carries value, unit, observed date, data status
(OBSERVED/ESTIMATED/SIMULATED/UNKNOWN), and its provenance source — the
minimum §4.7 requires before a number may be shown in the UI.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, model_validator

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


class DependencyImpactRequest(BaseModel):
    variable_code: str | None = None
    variable_id: uuid.UUID | None = None
    change_percent: float = Field(description="Percent change at the start variable, e.g. 10 = +10%")
    region_code: str | None = "IN"
    max_depth: int = Field(default=6, ge=1, le=10)

    @model_validator(mode="after")
    def _exactly_one_variable_ref(self):
        if self.variable_code is None and self.variable_id is None:
            raise ValueError("one of variable_code or variable_id is required")
        return self


class DependencyImpactOut(BaseModel):
    variable_code: str
    variable_name: str
    change_percent: float
    region_code: str | None
    impacts: list[dict]
    cycles_detected: list[list[str]]
    assumptions: list[str]
    warnings: list[str]


class SeriesOut(BaseModel):
    variable_id: uuid.UUID
    variable_code: str
    name: str
    unit: str | None
    points: list[SeriesPointOut]
