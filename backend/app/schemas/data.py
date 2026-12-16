"""Data-source / ingestion / quality / observation schemas (§5.7, §5.8).

Provenance rules (§5.16) are encoded here and in the service layer: an
observation requires a value, a source, and a timestamp; its unit falls back
to the variable's defined unit and is rejected if neither exists.
"""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import DataStatus

IngestionJobStatus = Literal["queued", "running", "completed", "failed"]
QualityFlag = Literal["good", "suspect", "bad"]


# --- Data sources -------------------------------------------------------

class DataSourceCreate(BaseModel):
    provider_name: str = Field(min_length=1, max_length=255)
    dataset_name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    source_url: str | None = Field(default=None, max_length=1024)
    licence: str | None = Field(default=None, max_length=255)
    commercial_usage_allowed: bool | None = None
    attribution_required: bool | None = None
    update_frequency: str | None = Field(default=None, max_length=128)
    geographic_coverage: str | None = Field(default=None, max_length=255)
    temporal_coverage: str | None = Field(default=None, max_length=255)
    format: str | None = Field(default=None, max_length=64)


class DataSourceUpdate(BaseModel):
    provider_name: str | None = Field(default=None, min_length=1, max_length=255)
    dataset_name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    source_url: str | None = Field(default=None, max_length=1024)
    licence: str | None = Field(default=None, max_length=255)
    commercial_usage_allowed: bool | None = None
    attribution_required: bool | None = None
    update_frequency: str | None = Field(default=None, max_length=128)
    geographic_coverage: str | None = Field(default=None, max_length=255)
    temporal_coverage: str | None = Field(default=None, max_length=255)
    format: str | None = Field(default=None, max_length=64)
    last_ingested_at: datetime | None = None


class DataSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider_name: str
    dataset_name: str
    description: str | None
    source_url: str | None
    licence: str | None
    commercial_usage_allowed: bool | None
    attribution_required: bool | None
    update_frequency: str | None
    geographic_coverage: str | None
    temporal_coverage: str | None
    format: str | None
    last_ingested_at: datetime | None
    created_at: datetime


class DataSourceSummary(BaseModel):
    """Compact provenance embedded in observation responses (§4.7)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider_name: str
    dataset_name: str
    licence: str | None


class ProvenanceOut(BaseModel):
    """Data-source provenance aggregate: source record plus live counts of
    its ingestion jobs, quality reports, and observations (§5.8/§5.16)."""

    data_source: DataSourceOut
    ingestion_jobs: int
    quality_reports: int
    observations: int


# --- Ingestion jobs -----------------------------------------------------

class IngestionJobCreate(BaseModel):
    job_status: IngestionJobStatus = "queued"


class IngestionJobUpdate(BaseModel):
    job_status: IngestionJobStatus | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    records_processed: int | None = Field(default=None, ge=0)
    records_rejected: int | None = Field(default=None, ge=0)
    error_message: str | None = None


class IngestionJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    data_source_id: uuid.UUID
    job_status: str
    started_at: datetime | None
    completed_at: datetime | None
    records_processed: int
    records_rejected: int
    error_message: str | None
    created_at: datetime


# --- Quality reports ----------------------------------------------------

class DataQualityReportCreate(BaseModel):
    completeness_score: float | None = Field(default=None, ge=0, le=1)
    accuracy_status: str | None = None
    freshness_status: str | None = None
    missing_records: int | None = Field(default=None, ge=0)
    validation_errors: dict | list | None = None


class DataQualityReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    data_source_id: uuid.UUID
    completeness_score: float | None
    accuracy_status: str | None
    freshness_status: str | None
    missing_records: int | None
    validation_errors: dict | list | None
    created_at: datetime


# --- Observations -------------------------------------------------------

class ObservationMetadataCreate(BaseModel):
    measurement_method: str | None = None
    spatial_resolution: str | None = None
    temporal_resolution: str | None = None
    altitude_or_depth: float | None = None
    processing_method: str | None = None
    additional_metadata: dict | None = None


class ObservationMetadataOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    observation_id: uuid.UUID
    measurement_method: str | None
    spatial_resolution: str | None
    temporal_resolution: str | None
    altitude_or_depth: float | None
    processing_method: str | None
    additional_metadata: dict | None


class ObservationCreate(BaseModel):
    variable_id: uuid.UUID
    data_source_id: uuid.UUID
    value: float
    observed_at: datetime
    entity_id: uuid.UUID | None = None
    region_id: uuid.UUID | None = None
    unit: str | None = Field(default=None, min_length=1, max_length=64)
    quality_flag: QualityFlag = "good"
    confidence_score: float | None = Field(default=None, ge=0, le=1)
    uncertainty_metadata: dict | None = None
    status: DataStatus = DataStatus.OBSERVED
    metadata: ObservationMetadataCreate | None = None


class ObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    variable_id: uuid.UUID
    entity_id: uuid.UUID | None
    region_id: uuid.UUID | None
    value: float
    unit: str
    observed_at: datetime
    recorded_at: datetime
    data_source_id: uuid.UUID
    quality_flag: str
    confidence_score: float | None
    uncertainty_metadata: dict | None
    status: str
    data_source: DataSourceSummary | None = None
    metadata_record: ObservationMetadataOut | None = Field(
        default=None, serialization_alias="metadata"
    )
