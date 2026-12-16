"""Entity registry models (WORLDOS.md §5.5 entities, §5.6 regions, §5.9 edges)."""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import DataStatus, OperationalStatus

JSONType = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class GeographicRegion(Base):
    """Multi-resolution geography container (§5.6).

    ``geometry`` is GeoJSON in TASK 02; the PostGIS geometry column arrives
    with the geospatial service in Phase 2 (§5.15).
    """

    __tablename__ = "geographic_regions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    region_code: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    region_name: Mapped[str] = mapped_column(String(255))
    region_type: Mapped[str] = mapped_column(String(64), index=True)
    parent_region_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("geographic_regions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    country_code: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    geometry: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    area: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class WorldEntity(Base):
    """A registered real-world entity (§5.5). No entity records are seeded —
    the registry starts empty; records are created via the API with real
    provenance (external_id, data_status, timestamps)."""

    __tablename__ = "world_entities"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    entity_type_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entity_types.id", ondelete="RESTRICT"), index=True
    )
    entity_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    country_code: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    administrative_region: Mapped[str | None] = mapped_column(String(255), nullable=True)
    geometry: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    operational_status: Mapped[str] = mapped_column(
        String(32), default=OperationalStatus.UNKNOWN.value
    )
    installation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_observed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    data_status: Mapped[str] = mapped_column(
        String(32), default=DataStatus.UNKNOWN.value, index=True
    )
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    uncertainty_metadata: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    attributes: Mapped[dict] = mapped_column(JSONType, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class DependencyEdge(Base):
    """Entity-to-entity relationship edge (§5.9). Populated by the
    dependency engine in Phase 6; TASK 02 provides the schema and read API."""

    __tablename__ = "dependency_edges"
    __table_args__ = (
        UniqueConstraint(
            "source_entity_id",
            "target_entity_id",
            "relationship_type",
            name="uq_dependency_edges_triple",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    source_entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("world_entities.id", ondelete="CASCADE"), index=True
    )
    target_entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("world_entities.id", ondelete="CASCADE"), index=True
    )
    relationship_type: Mapped[str] = mapped_column(String(128), index=True)
    relationship_strength: Mapped[float | None] = mapped_column(Float, nullable=True)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    edge_metadata: Mapped[dict | None] = mapped_column("metadata", JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
