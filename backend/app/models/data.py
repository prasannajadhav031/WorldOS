"""Data-source, ingestion, quality and observation models (WORLDOS.md §5.7/§5.8).

Provenance is structural: every observation must reference its data source
(§5.16.3), and observation records are immutable once written (no update or
delete API) so provenance history cannot be silently rewritten.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import DataStatus
from app.models.ontology import PhysicalVariable

JSONType = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DataSource(Base):
    """A dataset provider record with licence terms (§5.8)."""

    __tablename__ = "data_sources"
    __table_args__ = (
        UniqueConstraint(
            "provider_name",
            "dataset_name",
            "geographic_coverage",
            name="uq_data_sources_provider_dataset_coverage",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    provider_name: Mapped[str] = mapped_column(String(255), index=True)
    dataset_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    licence: Mapped[str | None] = mapped_column(String(255), nullable=True)
    commercial_usage_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    attribution_required: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    update_frequency: Mapped[str | None] = mapped_column(String(128), nullable=True)
    geographic_coverage: Mapped[str | None] = mapped_column(String(255), nullable=True)
    temporal_coverage: Mapped[str | None] = mapped_column(String(255), nullable=True)
    format: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_ingested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class IngestionJob(Base):
    """One ingestion run against a data source (§5.8)."""

    __tablename__ = "ingestion_jobs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("data_sources.id", ondelete="CASCADE"), index=True
    )
    job_status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    records_processed: Mapped[int] = mapped_column(Integer, default=0)
    records_rejected: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class DataQualityReport(Base):
    """Quality assessment snapshot for a data source (§5.8)."""

    __tablename__ = "data_quality_reports"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("data_sources.id", ondelete="CASCADE"), index=True
    )
    completeness_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    accuracy_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    freshness_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    missing_records: Mapped[int | None] = mapped_column(Integer, nullable=True)
    validation_errors: Mapped[dict | list | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class Observation(Base):
    """A single timestamped observation of a variable (§5.7).

    Integrity rules enforced by the API/service layer (§5.16): value, unit,
    observed_at and data_source_id are mandatory; estimated/simulated values
    keep their distinct status; missing data is never stored as zero.
    On PostgreSQL this table is converted to a TimescaleDB hypertable on
    ``observed_at`` when the TimescaleDB extension is available (§5.15).
    """

    __tablename__ = "observations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    variable_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("physical_variables.id", ondelete="RESTRICT"), index=True
    )
    entity_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("world_entities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    region_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("geographic_regions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(64))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("data_sources.id", ondelete="RESTRICT"), index=True
    )
    quality_flag: Mapped[str] = mapped_column(String(32), default="good")
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    uncertainty_metadata: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default=DataStatus.OBSERVED.value, index=True
    )

    variable: Mapped[PhysicalVariable] = relationship()
    data_source: Mapped[DataSource] = relationship()
    metadata_record: Mapped["ObservationMetadata | None"] = relationship(
        back_populates="observation", cascade="all, delete-orphan", uselist=False
    )


class ObservationMetadata(Base):
    """Measurement/processing context for an observation (§5.7)."""

    __tablename__ = "observation_metadata"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    observation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("observations.id", ondelete="CASCADE"), unique=True, index=True
    )
    measurement_method: Mapped[str | None] = mapped_column(String(255), nullable=True)
    spatial_resolution: Mapped[str | None] = mapped_column(String(128), nullable=True)
    temporal_resolution: Mapped[str | None] = mapped_column(String(128), nullable=True)
    altitude_or_depth: Mapped[float | None] = mapped_column(Float, nullable=True)
    processing_method: Mapped[str | None] = mapped_column(String(255), nullable=True)
    additional_metadata: Mapped[dict | None] = mapped_column(JSONType, nullable=True)

    observation: Mapped[Observation] = relationship(back_populates="metadata_record")
