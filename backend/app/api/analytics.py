"""Analytics endpoints (WORLDOS.md §2.6).

``/analytics/global`` is geographically literal: it returns latest
indicators recorded against the global region only. Regional indicators
live under ``/analytics/regions/{id}`` — an India observation is never
presented as a global value.
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import ontology as ontology_repo
from app.repositories import registry as registry_repo
from app.schemas.analytics import IndicatorOut, SeriesOut
from app.services import analytics_service

router = APIRouter(tags=["analytics"])


@router.get("/analytics/global", response_model=list[IndicatorOut])
def analytics_global(db: Session = Depends(get_db)) -> list[IndicatorOut]:
    global_region = registry_repo.get_region_by_code(db, "global")
    if global_region is None:
        return []
    return analytics_service.latest_indicators(db, region_id=global_region.id)


@router.get("/analytics/regions/{region_id}", response_model=list[IndicatorOut])
def analytics_for_region(
    region_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[IndicatorOut]:
    if registry_repo.get_region(db, region_id) is None:
        raise HTTPException(status_code=404, detail="geographic region not found")
    return analytics_service.latest_indicators(db, region_id=region_id)


@router.get(
    "/analytics/regions/{region_id}/variables/{variable_id}/series",
    response_model=SeriesOut,
)
def analytics_region_variable_series(
    region_id: uuid.UUID,
    variable_id: uuid.UUID,
    observed_from: datetime | None = None,
    observed_to: datetime | None = None,
    limit: int = Query(default=1000, ge=1, le=5000),
    db: Session = Depends(get_db),
) -> SeriesOut:
    if registry_repo.get_region(db, region_id) is None:
        raise HTTPException(status_code=404, detail="geographic region not found")
    variable = ontology_repo.get_variable(db, variable_id)
    if variable is None:
        raise HTTPException(status_code=404, detail="variable not found")
    return analytics_service.variable_series(
        db,
        variable,
        region_id=region_id,
        observed_from=observed_from,
        observed_to=observed_to,
        limit=limit,
    )
