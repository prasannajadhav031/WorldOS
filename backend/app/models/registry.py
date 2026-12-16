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
from geoalchemy2 import Geometry
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.db.base import Base
from app.models.enums import DataStatus, OperationalStatus

JSONType = JSON().with_variant(JSONB(), "postgresql")
class GeomType(TypeDecorator):
    """PostGIS GEOMETRY (SRID 4326) on PostgreSQL; plain JSON on SQLite.

    A dialect-aware decorator instead of geoalchemy2's Geometry type, whose
    DDL hooks require SpatiaLite functions even on SQLite — the test suite
    must run without PostGIS/SpatiaLite (§5.15 sequencing). The column value
    is written server-side on PostgreSQL (see registry_service docstring).
    """

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(
                Geometry("GEOMETRY", srid=4326, spatial_index=False)
            )
        return dialect.type_descriptor(JSON())

    # Values are never bound/loaded through the ORM for this column: geom is
    # written server-side via ST_GeomFromGeoJSON (registry_service) and is not
    # exposed in API schemas, so pass DB values through untouched. (Delegating
    # to the dialect impl's processors recurses back into this decorator.)
    def process_bind_param(self, value, dialect):
        return value

    def process_result_value(self, value, dialect):
        return value


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class GeographicRegion(Base):
    """Multi-resolution geography container (§5.6).

    ``geometry`` holds the GeoJSON payload; ``geom`` is the PostGIS GEOMETRY
    column (Phase 2, §5.15) populated from it on PostgreSQL and used for
    spatial-filter queries.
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
    geom: Mapped[object | None] = mapped_column(GeomType, nullable=True)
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
    geom: Mapped[object | None] = mapped_column(GeomType, nullable=True)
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
    entity_type: Mapped["EntityType"] = relationship("EntityType", lazy="selectin")

    # Denormalized read helpers for API responses (type + home layer).
    @property
    def entity_type_code(self) -> str | None:
        return self.entity_type.type_code if self.entity_type else None

    @property
    def entity_type_name(self) -> str | None:
        return self.entity_type.type_name if self.entity_type else None

    @property
    def layer_id(self):
        return self.entity_type.layer_id if self.entity_type else None

    @property
    def layer_code(self) -> str | None:
        return self.entity_type.layer.layer_code if self.entity_type and self.entity_type.layer else None

    @property
    def layer_name(self) -> str | None:
        return self.entity_type.layer.layer_name if self.entity_type and self.entity_type.layer else None
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class Dependency(Base):
    """Variable-to-variable dependency (§5.9) — the Phase 6 registry record
    behind the graph engine. ``parameter_definition`` carries the numeric
    elasticity used by propagation: {"elasticity": <magnitude>}; the sign
    comes from influence_direction."""

    __tablename__ = "dependencies"
    __table_args__ = (
        UniqueConstraint(
            "source_variable_id",
            "target_variable_id",
            "relationship_type",
            name="uq_dependencies_triple",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    source_variable_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("physical_variables.id", ondelete="RESTRICT"), index=True
    )
    target_variable_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("physical_variables.id", ondelete="RESTRICT"), index=True
    )
    relationship_type: Mapped[str] = mapped_column(String(128), index=True)
    influence_direction: Mapped[str] = mapped_column(String(32))
    model_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("simulation_models.id", ondelete="SET NULL"), nullable=True, index=True
    )
    mathematical_rule: Mapped[str | None] = mapped_column(Text, nullable=True)
    parameter_definition: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    time_delay_years: Mapped[int] = mapped_column(default=0)
    geographic_scope: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confidence_level: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_status: Mapped[str] = mapped_column(
        String(32), default="assumed_v1", index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    source_variable: Mapped["PhysicalVariable"] = relationship(
        "PhysicalVariable", foreign_keys=[source_variable_id]
    )
    target_variable: Mapped["PhysicalVariable"] = relationship(
        "PhysicalVariable", foreign_keys=[target_variable_id]
    )

    @property
    def source_code(self) -> str | None:
        return self.source_variable.variable_code if self.source_variable else None

    @property
    def target_code(self) -> str | None:
        return self.target_variable.variable_code if self.target_variable else None

    @property
    def elasticity(self) -> float:
        params = self.parameter_definition or {}
        try:
            return float(params.get("elasticity", 1.0))
        except (TypeError, ValueError):
            return 1.0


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
