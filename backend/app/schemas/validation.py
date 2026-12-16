"""Phase 9 validation/reliability schemas (WORLDOS.md §6.2 Phase 9)."""

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.models import ComparisonPoint


class BacktestRequest(BaseModel):
    region_code: str = "IN"
    holdout_start_year: int = Field(description="Model base year; years after this are the test window")


class BacktestOut(BaseModel):
    model_code: str
    version_number: str
    region_code: str
    holdout_start_year: int
    status: str
    in_sample_metrics: dict[str, Any] | None
    holdout_metrics: dict[str, Any] | None
    comparisons: list[ComparisonPoint]  # test-window only
    warnings: list[str]


class CalibrateRequest(BaseModel):
    region_code: str = "IN"


class CalibrationOut(BaseModel):
    model_code: str
    from_version_number: str
    new_version_number: str
    new_version_id: str
    region_code: str
    comparator_variable_code: str
    mape_before_percent: float | None
    mape_after_percent: float | None
    parameters: list[dict[str, Any]]
    warnings: list[str]


class SensitivityRequest(BaseModel):
    region_code: str = "IN"


class SensitivityOut(BaseModel):
    model_code: str
    version_number: str
    region_code: str
    target_variable_code: str | None
    horizon_year: int | None
    base_value_at_horizon: float | None
    rows: list[dict[str, Any]]
    note: str


class ReproducibilityOut(BaseModel):
    model_code: str
    version_number: str
    region_code: str
    deterministic: bool
    variables_compared: list[str]
    input_hash: str


class CheckOut(BaseModel):
    name: str
    status: str  # pass | warn | fail
    summary: str
    count: int | None = None


class DataQualityOut(BaseModel):
    overall_status: str
    checks: list[CheckOut]


class PerformanceOut(BaseModel):
    operations: list[dict[str, Any]]
    note: str


class SecurityOut(BaseModel):
    overall_status: str
    checks: list[CheckOut]
    recommendation: str
