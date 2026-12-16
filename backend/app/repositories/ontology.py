"""Read access for the world ontology (layers, entity types, variables)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.ontology import EntityType, PhysicalVariable, WorldLayer
from app.models.registry import GeographicRegion, WorldEntity


def list_layers(db: Session) -> list[WorldLayer]:
    return list(db.scalars(select(WorldLayer).order_by(WorldLayer.layer_code)))


def get_layer(db: Session, layer_id: uuid.UUID) -> WorldLayer | None:
    return db.get(WorldLayer, layer_id)


def list_entity_types(db: Session, layer_id: uuid.UUID | None = None) -> list[EntityType]:
    stmt = select(EntityType).order_by(EntityType.layer_id, EntityType.type_code)
    if layer_id is not None:
        stmt = stmt.where(EntityType.layer_id == layer_id)
    return list(db.scalars(stmt))


def get_entity_type(db: Session, entity_type_id: uuid.UUID) -> EntityType | None:
    return db.get(EntityType, entity_type_id)


def list_variables(
    db: Session, layer_id: uuid.UUID | None = None
) -> list[PhysicalVariable]:
    stmt = select(PhysicalVariable).order_by(PhysicalVariable.variable_code)
    if layer_id is not None:
        stmt = stmt.where(PhysicalVariable.layer_id == layer_id)
    return list(db.scalars(stmt))


def get_variable(db: Session, variable_id: uuid.UUID) -> PhysicalVariable | None:
    return db.get(PhysicalVariable, variable_id)


def get_variable_by_code(db: Session, variable_code: str) -> PhysicalVariable | None:
    return db.scalar(
        select(PhysicalVariable).where(PhysicalVariable.variable_code == variable_code)
    )


def overview_counts(db: Session) -> dict[str, int]:
    """Live counts for GET /world/overview — always computed, never cached
    constants, so the overview can never present stale registry state."""
    return {
        "layers": db.scalar(select(func.count()).select_from(WorldLayer)) or 0,
        "entity_types": db.scalar(select(func.count()).select_from(EntityType)) or 0,
        "variables": db.scalar(select(func.count()).select_from(PhysicalVariable)) or 0,
        "geographic_regions": db.scalar(select(func.count()).select_from(GeographicRegion)) or 0,
        "world_entities": db.scalar(select(func.count()).select_from(WorldEntity)) or 0,
    }
