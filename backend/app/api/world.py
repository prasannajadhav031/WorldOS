"""World explorer/intelligence registry endpoints (WORLDOS.md §2.6)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import ontology as ontology_repo
from app.repositories import registry as registry_repo
from app.schemas.ontology import (
    EntityTypeOut,
    LayerDetailOut,
    PhysicalVariableOut,
    WorldLayerOut,
    WorldOverviewOut,
)
from app.schemas.registry import GeographicRegionCreate, GeographicRegionOut
from app.services import registry_service

router = APIRouter(tags=["world"])


@router.get("/world/overview", response_model=WorldOverviewOut)
def world_overview(db: Session = Depends(get_db)) -> WorldOverviewOut:
    return WorldOverviewOut(**ontology_repo.overview_counts(db))


@router.get("/world/layers", response_model=list[WorldLayerOut])
def list_world_layers(db: Session = Depends(get_db)) -> list[WorldLayerOut]:
    return ontology_repo.list_layers(db)


@router.get("/world/layers/{layer_id}", response_model=LayerDetailOut)
def get_world_layer(layer_id: uuid.UUID, db: Session = Depends(get_db)) -> LayerDetailOut:
    layer = ontology_repo.get_layer(db, layer_id)
    if layer is None:
        raise HTTPException(status_code=404, detail="world layer not found")
    return LayerDetailOut(
        id=layer.id,
        layer_code=layer.layer_code,
        layer_name=layer.layer_name,
        description=layer.description,
        status=layer.status,
        created_at=layer.created_at,
        entity_types=[
            EntityTypeOut.model_validate(t) for t in ontology_repo.list_entity_types(db, layer.id)
        ],
        variables=[
            PhysicalVariableOut.model_validate(v)
            for v in ontology_repo.list_variables(db, layer.id)
        ],
    )


@router.get("/world/regions", response_model=list[GeographicRegionOut])
def list_regions(
    region_type: str | None = None,
    parent_region_id: uuid.UUID | None = None,
    country_code: str | None = None,
    bbox: str | None = None,
    db: Session = Depends(get_db),
) -> list[GeographicRegionOut]:
    parsed_bbox = None
    if bbox is not None:
        try:
            parsed_bbox = registry_repo.parse_bbox(bbox)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    return [
        GeographicRegionOut.model_validate(r)
        for r in registry_repo.list_regions(
            db, region_type, parent_region_id, country_code, parsed_bbox
        )
    ]


@router.post(
    "/world/regions",
    response_model=GeographicRegionOut,
    status_code=status.HTTP_201_CREATED,
)
def create_region(
    payload: GeographicRegionCreate, db: Session = Depends(get_db)
) -> GeographicRegionOut:
    region = registry_service.create_region(db, payload)
    return GeographicRegionOut.model_validate(region)


@router.get("/world/regions/{region_id}", response_model=GeographicRegionOut)
def get_region(region_id: uuid.UUID, db: Session = Depends(get_db)) -> GeographicRegionOut:
    region = registry_repo.get_region(db, region_id)
    if region is None:
        raise HTTPException(status_code=404, detail="geographic region not found")
    return GeographicRegionOut.model_validate(region)
