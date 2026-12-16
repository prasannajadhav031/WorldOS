"""Entity registry endpoints (WORLDOS.md §2.6)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import DataStatus
from app.repositories import registry as registry_repo
from app.schemas.registry import (
    RelationshipOut,
    WorldEntityCreate,
    WorldEntityOut,
    WorldEntityUpdate,
)
from app.services import registry_service

router = APIRouter(tags=["entities"])


def _get_entity_or_404(db: Session, entity_id: uuid.UUID):
    entity = registry_repo.get_entity(db, entity_id)
    if entity is None:
        raise HTTPException(status_code=404, detail="entity not found")
    return entity


@router.get("/entities", response_model=list[WorldEntityOut])
def list_entities(
    entity_type_id: uuid.UUID | None = None,
    country_code: str | None = None,
    data_status: DataStatus | None = None,
    q: str | None = None,
    bbox: str | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[WorldEntityOut]:
    parsed_bbox = None
    if bbox is not None:
        try:
            parsed_bbox = registry_repo.parse_bbox(bbox)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    return [
        WorldEntityOut.model_validate(e)
        for e in registry_repo.list_entities(
            db, entity_type_id, country_code, data_status, q, parsed_bbox, limit, offset
        )
    ]


@router.get("/entities/{entity_id}", response_model=WorldEntityOut)
def get_entity(entity_id: uuid.UUID, db: Session = Depends(get_db)) -> WorldEntityOut:
    return WorldEntityOut.model_validate(_get_entity_or_404(db, entity_id))


@router.post(
    "/entities", response_model=WorldEntityOut, status_code=status.HTTP_201_CREATED
)
def create_entity(
    payload: WorldEntityCreate, db: Session = Depends(get_db)
) -> WorldEntityOut:
    entity = registry_service.create_entity(db, payload)
    return WorldEntityOut.model_validate(entity)


@router.patch("/entities/{entity_id}", response_model=WorldEntityOut)
def update_entity(
    entity_id: uuid.UUID,
    payload: WorldEntityUpdate,
    db: Session = Depends(get_db),
) -> WorldEntityOut:
    entity = _get_entity_or_404(db, entity_id)
    updated = registry_service.update_entity(db, entity, payload)
    return WorldEntityOut.model_validate(updated)


@router.get("/entities/{entity_id}/relationships", response_model=list[RelationshipOut])
def list_relationships(
    entity_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[RelationshipOut]:
    _get_entity_or_404(db, entity_id)
    return [
        RelationshipOut(
            id=edge.id,
            source_entity_id=edge.source_entity_id,
            target_entity_id=edge.target_entity_id,
            relationship_type=edge.relationship_type,
            relationship_strength=edge.relationship_strength,
            direction=direction,
            effective_from=edge.effective_from,
            effective_until=edge.effective_until,
            metadata=edge.edge_metadata,
        )
        for edge, direction in registry_repo.list_relationships(db, entity_id)
    ]
