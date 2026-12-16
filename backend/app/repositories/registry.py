"""Read/write access for geographic regions and world entities."""

import uuid

from geoalchemy2.functions import ST_Intersects, ST_MakeEnvelope
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.enums import DataStatus
from app.models.registry import DependencyEdge, GeographicRegion, WorldEntity


# --- Bounding-box helpers -------------------------------------------------

BBox = tuple[float, float, float, float]  # (min_lon, min_lat, max_lon, max_lat)


def parse_bbox(value: str) -> BBox:
    """Parse ``min_lon,min_lat,max_lon,max_lat``; ValueError on bad input."""
    parts = value.split(",")
    if len(parts) != 4:
        raise ValueError("bbox must be min_lon,min_lat,max_lon,max_lat")
    try:
        min_lon, min_lat, max_lon, max_lat = (float(p) for p in parts)
    except ValueError as exc:
        raise ValueError("bbox values must be numbers") from exc
    if min_lon > max_lon or min_lat > max_lat:
        raise ValueError("bbox min must be <= max")
    return (min_lon, min_lat, max_lon, max_lat)


def _geojson_bbox(geometry: dict | None) -> BBox | None:
    """Min/max lon/lat over all coordinates in a GeoJSON geometry."""
    if not geometry:
        return None
    coords: list[tuple[float, float]] = []

    def walk(node) -> None:
        if isinstance(node, (list, tuple)):
            if (
                len(node) >= 2
                and all(isinstance(v, (int, float)) for v in node[:2])
            ):
                coords.append((float(node[0]), float(node[1])))
            else:
                for child in node:
                    walk(child)

    walk(geometry.get("coordinates"))
    if not coords:
        return None
    return (
        min(c[0] for c in coords),
        min(c[1] for c in coords),
        max(c[0] for c in coords),
        max(c[1] for c in coords),
    )


def _bbox_contains(geometry: dict | None, bbox: BBox) -> bool:
    gb = _geojson_bbox(geometry)
    if gb is None:
        return False
    return not (gb[2] < bbox[0] or gb[0] > bbox[2] or gb[3] < bbox[1] or gb[1] > bbox[3])


def _is_postgres(db: Session) -> bool:
    return db.get_bind().dialect.name == "postgresql"


# --- Geographic regions -------------------------------------------------

def list_regions(
    db: Session,
    region_type: str | None = None,
    parent_region_id: uuid.UUID | None = None,
    country_code: str | None = None,
    bbox: BBox | None = None,
) -> list[GeographicRegion]:
    stmt = select(GeographicRegion).order_by(GeographicRegion.region_name)
    if region_type is not None:
        stmt = stmt.where(GeographicRegion.region_type == region_type)
    if parent_region_id is not None:
        stmt = stmt.where(GeographicRegion.parent_region_id == parent_region_id)
    if country_code is not None:
        stmt = stmt.where(GeographicRegion.country_code == country_code)
    if bbox is not None and _is_postgres(db):
        envelope = ST_MakeEnvelope(bbox[0], bbox[1], bbox[2], bbox[3], 4326)
        stmt = stmt.where(ST_Intersects(GeographicRegion.geom, envelope))
    regions = list(db.scalars(stmt))
    if bbox is not None and not _is_postgres(db):
        regions = [r for r in regions if _bbox_contains(r.geometry, bbox)]
    return regions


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
    bbox: BBox | None = None,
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
    if bbox is not None and _is_postgres(db):
        envelope = ST_MakeEnvelope(bbox[0], bbox[1], bbox[2], bbox[3], 4326)
        stmt = stmt.where(ST_Intersects(WorldEntity.geom, envelope))
    entities = list(db.scalars(stmt))
    if bbox is not None and not _is_postgres(db):
        entities = [e for e in entities if _bbox_contains(e.geometry, bbox)]
    return entities[offset : offset + limit]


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
