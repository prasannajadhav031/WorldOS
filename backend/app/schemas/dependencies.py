"""Dependency registry / graph schemas (WORLDOS.md §5.9, §2.6)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class DependencyCreate(BaseModel):
    source_variable_id: uuid.UUID
    target_variable_id: uuid.UUID
    relationship_type: str = Field(min_length=1, max_length=128)
    influence_direction: Literal["positive", "negative"]
    model_id: uuid.UUID | None = None
    mathematical_rule: str | None = None
    parameter_definition: dict | None = None
    time_delay_years: int = Field(default=0, ge=0)
    geographic_scope: str | None = Field(default=None, max_length=255)
    confidence_level: float | None = Field(default=None, ge=0, le=1)
    evidence_reference: str | None = None
    validation_status: str = Field(default="assumed_v1", max_length=32)

    @model_validator(mode="after")
    def _source_not_target(self):
        if self.source_variable_id == self.target_variable_id:
            raise ValueError("source_variable_id and target_variable_id must differ")
        return self


class DependencyUpdate(BaseModel):
    source_variable_id: uuid.UUID | None = None
    target_variable_id: uuid.UUID | None = None
    relationship_type: str | None = Field(default=None, min_length=1, max_length=128)
    influence_direction: Literal["positive", "negative"] | None = None
    model_id: uuid.UUID | None = None
    mathematical_rule: str | None = None
    parameter_definition: dict | None = None
    time_delay_years: int | None = Field(default=None, ge=0)
    geographic_scope: str | None = Field(default=None, max_length=255)
    confidence_level: float | None = Field(default=None, ge=0, le=1)
    evidence_reference: str | None = None
    validation_status: str | None = Field(default=None, max_length=32)


class DependencyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_variable_id: uuid.UUID
    target_variable_id: uuid.UUID
    source_code: str | None = None
    target_code: str | None = None
    relationship_type: str
    influence_direction: str
    model_id: uuid.UUID | None
    mathematical_rule: str | None
    parameter_definition: dict | None
    time_delay_years: int
    geographic_scope: str | None
    confidence_level: float | None
    evidence_reference: str | None
    validation_status: str
    created_at: datetime


class GraphNodeOut(BaseModel):
    id: uuid.UUID
    variable_code: str
    name: str
    unit: str | None
    layer_id: uuid.UUID | None


class GraphEdgeOut(BaseModel):
    id: uuid.UUID
    source_variable_id: uuid.UUID
    target_variable_id: uuid.UUID
    source_code: str | None
    target_code: str | None
    relationship_type: str
    influence_direction: str
    elasticity: float
    time_delay_years: int
    confidence_level: float | None
    validation_status: str


class DependencyGraphOut(BaseModel):
    nodes: list[GraphNodeOut]
    edges: list[GraphEdgeOut]
