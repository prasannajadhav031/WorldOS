"""Read/write access for geographic regions and world entities."""

import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.enums import DataStatus
from app.models.registry import DependencyEdge, GeographicRegion, WorldEntity


# --- Geographic regions -------------------------------------------------

def list_regions(
    db: Session,
    region_type: str | None = None,
    parent_region_id: uuid.UUID | None = None,
    country_code: str | None = None,
) -> list[GeographicRegion]:
    stmt = select(GeographicRegion).order_by(GeographicRegion.region_name)
    if region_type is not None:
        stmt = stmt.where(GeographicRegion.region_type == region_type)
    if parent_region_id is not None:
        stmt = stmt.where(GeographicRegion.parent_region_id == parent_region_id)
    if country_code is not None:
        stmt = stmt.where(GeographicRegion.country_code == country_code)
    return list(db.scalars(stmt))


def get_region(db: Session, region_id: uuid.UUID) -> GeographicRegion | None:
    return db.get(GeographicRegion, region_id)


def get_region_by_code(db: Session, region_code: str) -> GeographicRegion | None:
    return db.scalar(
        select(GeographicRegion).where(GeographicRegion.region_code == region_code)
    )


def create_region(db: Session, region: GeographicRegion) -> GeographicRegion:
    db.add(region)
    db.commit()
    db.refresh(region)
    return region


# --- World entities -----------------------------------------------------

def list_entities(
    db: Session,
    entity_type_id: uuid.UUID | None = None,
    country_code: str | None = None,
    data_status: DataStatus | None = None,
    q: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[WorldEntity]:
    stmt = select(WorldEntity).order_by(WorldEntity.entity_name, WorldEntity.id)
    if entity_type_id is not None:
        stmt = stmt.where(WorldEntity.entity_type_id == entity_type_id)
    if country_code is not None:
        stmt = stmt.where(WorldEntity.country_code == country_code)
    if data_status is not None:
        stmt = stmt.where(WorldEntity.data_status == data_status.value)
    if q:
        stmt = stmt.where(WorldEntity.entity_name.ilike(f"%{q}%"))
    return list(db.scalars(stmt.limit(limit).offset(offset)))


def get_entity(db: Session, entity_id: uuid.UUID) -> WorldEntity | None:
    return db.get(WorldEntity, entity_id)


def create_entity(db: Session, entity: WorldEntity) -> WorldEntity:
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity


def save_entity(db: Session, entity: WorldEntity) -> WorldEntity:
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity


def list_relationships(
    db: Session, entity_id: uuid.UUID
) -> list[tuple[DependencyEdge, str]]:
    stmt = select(DependencyEdge).where(
        or_(
            DependencyEdge.source_entity_id == entity_id,
            DependencyEdge.target_entity_id == entity_id,
        )
    )
    edges = db.scalars(stmt)
    return [
        (edge, "outgoing" if edge.source_entity_id == entity_id else "incoming")
        for edge in edges
    ]
