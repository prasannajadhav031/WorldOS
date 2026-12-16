"""World ontology models (WORLDOS.md §1.6 twelve layers, §5.4)."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base

JSONType = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WorldLayer(Base):
    __tablename__ = "world_layers"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    layer_code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    layer_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    entity_types: Mapped[list["EntityType"]] = relationship(
        back_populates="layer", cascade="all, delete-orphan"
    )
    variables: Mapped[list["PhysicalVariable"]] = relationship(back_populates="layer")


class EntityType(Base):
    __tablename__ = "entity_types"
    __table_args__ = (UniqueConstraint("layer_id", "type_code", name="uq_entity_types_layer_code"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    layer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("world_layers.id", ondelete="CASCADE"), index=True
    )
    type_code: Mapped[str] = mapped_column(String(64))
    type_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    schema_definition: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    layer: Mapped[WorldLayer] = relationship(back_populates="entity_types")


class PhysicalVariable(Base):
    __tablename__ = "physical_variables"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    variable_code: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    data_type: Mapped[str] = mapped_column(String(32), default="float")
    # Primary home layer; nullable because some variables are cross-layer
    # (e.g. emissions span energy/economy/environment, §1.8).
    layer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("world_layers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    temporal_resolution: Mapped[str | None] = mapped_column(String(64), nullable=True)
    spatial_resolution: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    layer: Mapped[WorldLayer | None] = relationship(back_populates="variables")
