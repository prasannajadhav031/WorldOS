"""Ontology schemas: world layers, entity types, physical variables (§5.4)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class WorldLayerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    layer_code: str
    layer_name: str
    description: str | None
    status: str
    created_at: datetime


class EntityTypeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    layer_id: uuid.UUID
    type_code: str
    type_name: str
    description: str | None
    schema_definition: dict | None


class PhysicalVariableOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    variable_code: str
    name: str
    description: str | None
    unit: str | None
    data_type: str
    layer_id: uuid.UUID | None
    temporal_resolution: str | None
    spatial_resolution: str | None
    status: str


class LayerDetailOut(WorldLayerOut):
    """Layer with its registered entity types and primary variables."""

    entity_types: list[EntityTypeOut]
    variables: list[PhysicalVariableOut]


class WorldOverviewOut(BaseModel):
    """Live registry counts (computed from the DB, never hardcoded)."""

    layers: int
    entity_types: int
    variables: int
    geographic_regions: int
    world_entities: int
