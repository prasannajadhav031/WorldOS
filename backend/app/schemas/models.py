"""Model-registry and validation schemas (WORLDOS.md §5.10, §2.6)."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SimulationModelCreate(BaseModel):
    model_code: str = Field(min_length=1, max_length=128)
    model_name: str = Field(min_length=1, max_length=255)
    model_category: str = Field(min_length=1, max_length=128)
    description: str | None = None
    domain: str | None = None
    owner: str | None = None
    status: str = "active"


class SimulationModelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    model_code: str
    model_name: str
    model_category: str
    description: str | None
    domain: str | None
    owner: str | None
    status: str
    created_at: datetime


class ModelParameterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    parameter_name: str
    default_value: Any
    unit: str | None
    constraints: dict | None
    description: str | None


class ModelParameterCreate(BaseModel):
    parameter_name: str = Field(min_length=1, max_length=128)
    default_value: Any
    unit: str | None = None
    constraints: dict | None = None
    description: str | None = None


class ModelVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    model_id: uuid.UUID
    version_number: str
    code_reference: str | None
    formulation: str | None
    assumptions: list | None
    input_schema: dict | None
    output_schema: dict | None
    calibration_metadata: dict | None
    validation_metrics: dict | None
    supported_resolution: str | None
    known_limitations: str | None
    parameters: list[ModelParameterOut] = []
    created_at: datetime


class ModelVersionCreate(BaseModel):
    version_number: str = Field(min_length=1, max_length=64)
    code_reference: str | None = None
    formulation: str | None = None
    assumptions: list | None = None
    input_schema: dict | None = None
    output_schema: dict | None = None
    calibration_metadata: dict | None = None
    supported_resolution: str | None = None
    known_limitations: str | None = None


class ValidationRequest(BaseModel):
    region_code: str = "IN"


class ComparisonPoint(BaseModel):
    year: int
    observed: float
    modeled: float
    error_percent: float


class ValidationOut(BaseModel):
    """Historical backtest outcome. Metrics compare a model's output
    against ingested observations — they are fit diagnostics for an
    uncalibrated v1 model, not evidence of predictive validity (§7.2.9)."""

    model_id: uuid.UUID
    model_code: str
    version_number: str
    region_code: str
    run_id: uuid.UUID
    status: str
    metrics: dict[str, Any] | None
    comparisons: list[ComparisonPoint]
    assumptions: list[str]
    warnings: list[str]
