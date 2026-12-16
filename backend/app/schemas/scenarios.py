"""Scenario / intervention / run / comparison schemas (WORLDOS.md §5.11, §2.6)."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ScenarioCreate(BaseModel):
    scenario_name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    baseline_reference: dict | None = None
    geographic_scope: str = Field(default="IN", max_length=128, description="Region code, e.g. IN")
    start_time: datetime | None = None
    simulation_duration_years: int = Field(default=10, ge=1, le=50)


class ScenarioUpdate(BaseModel):
    scenario_name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    baseline_reference: dict | None = None
    geographic_scope: str | None = Field(default=None, max_length=128)
    start_time: datetime | None = None
    simulation_duration_years: int | None = Field(default=None, ge=1, le=50)


class ScenarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID | None
    created_by: uuid.UUID | None
    scenario_name: str
    description: str | None
    baseline_reference: dict | None
    geographic_scope: str | None
    start_time: datetime | None
    simulation_duration: int | None
    simulation_status: str
    created_at: datetime
    updated_at: datetime


class InterventionCreate(BaseModel):
    target_variable_id: uuid.UUID
    target_entity_id: uuid.UUID | None = None
    target_region_id: uuid.UUID | None = None
    intervention_type: Literal["percent_change", "set_value"]
    modified_value: float | None = None
    change_percentage: float | None = None
    effective_start: str | None = Field(
        default=None, description="ISO date/datetime or year, e.g. 2030 or 2030-01-01"
    )
    effective_end: str | None = None
    assumptions: str | None = None

    @model_validator(mode="after")
    def _required_value_by_type(self):
        if self.intervention_type == "percent_change" and self.change_percentage is None:
            raise ValueError("change_percentage is required for percent_change interventions")
        if self.intervention_type == "set_value" and self.modified_value is None:
            raise ValueError("modified_value is required for set_value interventions")
        return self


class InterventionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scenario_id: uuid.UUID
    target_variable_id: uuid.UUID
    target_variable_code: str | None = None
    target_entity_id: uuid.UUID | None
    target_region_id: uuid.UUID | None
    intervention_type: str
    original_value: float | None
    modified_value: float | None
    change_percentage: float | None
    effective_start: str | None
    effective_end: str | None
    assumptions: str | None
    created_at: datetime


class ScenarioRunOut(BaseModel):
    """Run acceptance/status payload (POST /run returns 202 with this)."""

    scenario_id: uuid.UUID
    run_id: uuid.UUID
    status: str


class ScenarioStatusOut(BaseModel):
    scenario_id: uuid.UUID
    scenario_status: str
    latest_run: dict[str, Any] | None


class SimulationResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    simulation_run_id: uuid.UUID
    variable_id: uuid.UUID
    region_id: uuid.UUID | None
    simulated_value: float
    unit: str
    simulation_timestamp: datetime
    uncertainty_metadata: dict | None
    quality_status: str


class ComparePointOut(BaseModel):
    year: int
    baseline: float | None
    simulated: float | None
    absolute_diff: float | None
    percent_diff: float | None


class CompareVariableOut(BaseModel):
    variable_code: str
    unit: str | None
    years: list[ComparePointOut]


class TimelineEventOut(BaseModel):
    year: int
    kind: str  # intervention | first_deviation | peak_deviation | run_completed
    variable_code: str | None = None
    description: str


class TimelineVariableOut(BaseModel):
    variable_code: str
    first_deviation_year: int | None
    peak_year: int | None
    peak_percent_diff: float | None


class TimelineOut(BaseModel):
    scenario_id: uuid.UUID
    run_id: uuid.UUID
    events: list[TimelineEventOut]
    variables: list[TimelineVariableOut]


class GeoImpactRegionOut(BaseModel):
    region_code: str
    region_name: str
    region_type: str
    is_scenario_region: bool


class GeoImpactVariableOut(BaseModel):
    variable_code: str
    name: str
    peak_percent_diff: float | None
    peak_year: int | None
    first_deviation_year: int | None


class GeoImpactOut(BaseModel):
    scenario_id: uuid.UUID
    region_code: str
    region_name: str
    simulated_region_only: bool = True
    note: str
    impacted_variables: list[GeoImpactVariableOut]
    regions: list[GeoImpactRegionOut]


class ExplanationChainOut(BaseModel):
    path: list[str]
    effect_percent: float
    arrival_offset_years: int
    explanation: str


class ExplanationOut(BaseModel):
    scenario_id: uuid.UUID
    variable_code: str
    summary: str
    chains: list[ExplanationChainOut]
    assumptions: list[str]
    warnings: list[str]


class UncertaintyRequest(BaseModel):
    variable_code: str = "electricity_demand_gwh"


class UncertaintyBandPointOut(BaseModel):
    year: int
    minimum: float
    median: float
    maximum: float


class UncertaintyOut(BaseModel):
    scenario_id: uuid.UUID
    variable_code: str
    band: list[UncertaintyBandPointOut]
    runs: list[dict]
    assumptions: list[str]
    note: str


class StoredComparisonCreate(BaseModel):
    baseline_scenario_id: uuid.UUID


class StoredComparisonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    baseline_scenario_id: uuid.UUID
    alternative_scenario_id: uuid.UUID
    comparison_metadata: dict | None
    created_at: datetime


class ScenarioCompareOut(BaseModel):
    scenario_id: uuid.UUID
    baseline_scenario_id: uuid.UUID | None
    variables: list[CompareVariableOut]
    assumptions: list[str]
    warnings: list[str]
