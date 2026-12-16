"""Observation endpoints (WORLDOS.md §5.7).

Observations are immutable provenance records: there is deliberately no
PATCH/DELETE — corrections are new observations, history is never rewritten
(§5.16.9).
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import DataStatus
from app.repositories import data as data_repo
from app.schemas.data import ObservationCreate, ObservationOut
from app.services import data_service

router = APIRouter(tags=["observations"])


def _obs_out(observation) -> ObservationOut:
    return ObservationOut.model_validate(observation)


@router.post(
    "/observations", response_model=ObservationOut, status_code=status.HTTP_201_CREATED
)
def create_observation(
    payload: ObservationCreate, db: Session = Depends(get_db)
) -> ObservationOut:
    return _obs_out(data_service.create_observation(db, payload))


@router.get("/observations", response_model=list[ObservationOut])
def list_observations(
    variable_id: uuid.UUID | None = None,
    entity_id: uuid.UUID | None = None,
    region_id: uuid.UUID | None = None,
    data_source_id: uuid.UUID | None = None,
    status_filter: DataStatus | None = Query(default=None, alias="status"),
    observed_from: datetime | None = None,
    observed_to: datetime | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ObservationOut]:
    return [
        _obs_out(o)
        for o in data_repo.list_observations(
            db,
            variable_id=variable_id,
            entity_id=entity_id,
            region_id=region_id,
            data_source_id=data_source_id,
            status_filter=status_filter,
            observed_from=observed_from,
            observed_to=observed_to,
            limit=limit,
            offset=offset,
        )
    ]


@router.get("/observations/{observation_id}", response_model=ObservationOut)
def get_observation(
    observation_id: uuid.UUID, db: Session = Depends(get_db)
) -> ObservationOut:
    observation = data_repo.get_observation(db, observation_id)
    if observation is None:
        raise HTTPException(status_code=404, detail="observation not found")
    return _obs_out(observation)
