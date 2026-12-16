"""Registry write operations with referential validation.

Unresolvable references are rejected (422) and unique-code collisions are
conflicts (409) so the registry can never silently accumulate dangling or
duplicated records (WORLDOS.md §5.16 integrity rules).
"""

import json
import uuid

from fastapi import HTTPException, status
from shapely.geometry import shape
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.registry import GeographicRegion, WorldEntity
from app.repositories import ontology as ontology_repo
from app.repositories import registry as registry_repo
from app.schemas.registry import (
    GeographicRegionCreate,
    WorldEntityCreate,
    WorldEntityUpdate,
)


def _validate_geometry(geometry: dict | None) -> None:
    if not geometry:
        return
    try:
        shape(geometry)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"invalid GeoJSON geometry: {exc}",
        ) from exc


def _apply_geom(
    db: Session, table: str, row_id: uuid.UUID, geometry: dict | None
) -> None:
    """Write the PostGIS ``geom`` column server-side (PostgreSQL only).

    Runs after the row is committed, via ST_GeomFromGeoJSON, instead of
    assigning through the ORM type (which recursed through the dialect
    decorator in testing). SQLite has no spatial type; geom stays null there.
    ``table`` is always an internal constant — never user input.
    """
    if db.get_bind().dialect.name != "postgresql":
        return
    if geometry is None:
        db.execute(text(f"UPDATE {table} SET geom = NULL WHERE id = :id"), {"id": str(row_id)})
    else:
        db.execute(
            text(
                f"UPDATE {table} SET geom = ST_SetSRID(ST_GeomFromGeoJSON(:gj), 4326) "
                "WHERE id = :id"
            ),
            {"gj": json.dumps(geometry), "id": str(row_id)},
        )
    db.commit()


def create_region(db: Session, payload: GeographicRegionCreate) -> GeographicRegion:
    if payload.parent_region_id is not None:
        if registry_repo.get_region(db, payload.parent_region_id) is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="parent_region_id not found",
            )
    if registry_repo.get_region_by_code(db, payload.region_code) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"region_code '{payload.region_code}' already exists",
        )
    _validate_geometry(payload.geometry)
    region = GeographicRegion(**payload.model_dump())
    created = registry_repo.create_region(db, region)
    _apply_geom(db, "geographic_regions", created.id, payload.geometry)
    db.refresh(created)
    return created


def _require_entity_type(db: Session, entity_type_id: uuid.UUID) -> None:
    if ontology_repo.get_entity_type(db, entity_type_id) is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="entity_type_id not found",
        )


def create_entity(db: Session, payload: WorldEntityCreate) -> WorldEntity:
    _require_entity_type(db, payload.entity_type_id)
    _validate_geometry(payload.geometry)
    entity = WorldEntity(**payload.model_dump())
    created = registry_repo.create_entity(db, entity)
    _apply_geom(db, "world_entities", created.id, payload.geometry)
    db.refresh(created)
    return created


def update_entity(
    db: Session, entity: WorldEntity, payload: WorldEntityUpdate
) -> WorldEntity:
    changes = payload.model_dump(exclude_unset=True)
    if "entity_type_id" in changes and changes["entity_type_id"] is not None:
        _require_entity_type(db, changes["entity_type_id"])
    if "geometry" in changes:
        _validate_geometry(changes["geometry"])
    for field, value in changes.items():
        setattr(entity, field, value)
    saved = registry_repo.save_entity(db, entity)
    if "geometry" in changes:
        _apply_geom(db, "world_entities", saved.id, changes["geometry"])
        db.refresh(saved)
    return saved
