"""Registry write operations with referential validation.

Unresolvable references are rejected (422) and unique-code collisions are
conflicts (409) so the registry can never silently accumulate dangling or
duplicated records (WORLDOS.md §5.16 integrity rules).
"""

import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.registry import GeographicRegion, WorldEntity
from app.repositories import ontology as ontology_repo
from app.repositories import registry as registry_repo
from app.schemas.registry import (
    GeographicRegionCreate,
    WorldEntityCreate,
    WorldEntityUpdate,
)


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
    region = GeographicRegion(**payload.model_dump())
    return registry_repo.create_region(db, region)


def _require_entity_type(db: Session, entity_type_id: uuid.UUID) -> None:
    if ontology_repo.get_entity_type(db, entity_type_id) is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="entity_type_id not found",
        )


def create_entity(db: Session, payload: WorldEntityCreate) -> WorldEntity:
    _require_entity_type(db, payload.entity_type_id)
    entity = WorldEntity(**payload.model_dump())
    return registry_repo.create_entity(db, entity)


def update_entity(
    db: Session, entity: WorldEntity, payload: WorldEntityUpdate
) -> WorldEntity:
    changes = payload.model_dump(exclude_unset=True)
    if "entity_type_id" in changes and changes["entity_type_id"] is not None:
        _require_entity_type(db, changes["entity_type_id"])
    for field, value in changes.items():
        setattr(entity, field, value)
    return registry_repo.save_entity(db, entity)
