"""Entity-registry schemas: entities, regions, relationships (§5.5/§5.6/§5.9).

Validation enforces §5.16-adjacent integrity at the API boundary: coordinates
must be in range, confidence is a 0..1 score, and data_status is one of the
four standard classifications (§5.13) defaulting to UNKNOWN — a newly
registered entity is UNKNOWN until a real source says otherwise.
"""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import DataStatus, OperationalStatus


class GeographicRegionCreate(BaseModel):
    region_code: str = Field(min_length=1, max_length=128)
    region_name: str = Field(min_length=1, max_length=255)
    region_type: str = Field(
        min_length=1,
        max_length=64,
        description="global | continental | national | state | district | city | custom (§5.6)",
    )
    parent_region_id: uuid.UUID | None = None
    country_code: str | None = Field(default=None, max_length=16)
    geometry: dict | None = None
    area: float | None = Field(default=None, ge=0)


class GeographicRegionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    region_code: str
    region_name: str
    region_type: str
    parent_region_id: uuid.UUID | None
    country_code: str | None
    geometry: dict | None
    area: float | None
    created_at: datetime


class WorldEntityCreate(BaseModel):
    entity_type_id: uuid.UUID
    entity_name: str = Field(min_length=1, max_length=255)
    external_id: str | None = Field(default=None, max_length=255)
    description: str | None = None
    country_code: str | None = Field(default=None, max_length=16)
    administrative_region: str | None = Field(default=None, max_length=255)
    geometry: dict | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    operational_status: OperationalStatus = OperationalStatus.UNKNOWN
    installation_date: date | None = None
    last_observed_at: datetime | None = None
    data_status: DataStatus = DataStatus.UNKNOWN
    confidence_score: float | None = Field(default=None, ge=0, le=1)
    uncertainty_metadata: dict | None = None
    attributes: dict = Field(default_factory=dict)


class WorldEntityUpdate(BaseModel):
    """Partial update: only provided fields change."""

    entity_type_id: uuid.UUID | None = None
    entity_name: str | None = Field(default=None, min_length=1, max_length=255)
    external_id: str | None = Field(default=None, max_length=255)
    description: str | None = None
    country_code: str | None = Field(default=None, max_length=16)
    administrative_region: str | None = Field(default=None, max_length=255)
    geometry: dict | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    operational_status: OperationalStatus | None = None
    installation_date: date | None = None
    last_observed_at: datetime | None = None
    data_status: DataStatus | None = None
    confidence_score: float | None = Field(default=None, ge=0, le=1)
    uncertainty_metadata: dict | None = None
    attributes: dict | None = None


class WorldEntityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    external_id: str | None
    entity_type_id: uuid.UUID
    entity_type_code: str | None = None
    entity_type_name: str | None = None
    layer_id: uuid.UUID | None = None
    layer_code: str | None = None
    layer_name: str | None = None
    entity_name: str
    description: str | None
    country_code: str | None
    administrative_region: str | None
    geometry: dict | None
    latitude: float | None
    longitude: float | None
    operational_status: str
    installation_date: date | None
    last_observed_at: datetime | None
    data_status: str
    confidence_score: float | None
    uncertainty_metadata: dict | None
    attributes: dict
    created_at: datetime
    updated_at: datetime


class RelationshipOut(BaseModel):
    """An entity relationship edge with its direction relative to the
    queried entity (edges are populated by the Phase 6 dependency engine)."""

    id: uuid.UUID
    source_entity_id: uuid.UUID
    target_entity_id: uuid.UUID
    relationship_type: str
    relationship_strength: float | None
    direction: str = Field(description="outgoing | incoming, relative to the queried entity")
    effective_from: date | None
    effective_until: date | None
    metadata: dict | None
