"""Physical variable endpoints (WORLDOS.md §2.6).

History returns real observations recorded through the Phase 2 observation
API in chronological order; a variable with no observations returns an
honest empty list — values are never fabricated (§3.6).
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import data as data_repo
from app.repositories import ontology as ontology_repo
from app.schemas.data import ObservationOut
from app.schemas.ontology import PhysicalVariableOut

router = APIRouter(tags=["variables"])


def _get_variable_or_404(db: Session, variable_id: uuid.UUID):
    variable = ontology_repo.get_variable(db, variable_id)
    if variable is None:
        raise HTTPException(status_code=404, detail="variable not found")
    return variable


@router.get("/variables", response_model=list[PhysicalVariableOut])
def list_variables(
    layer_id: uuid.UUID | None = None, db: Session = Depends(get_db)
) -> list[PhysicalVariableOut]:
    return [
        PhysicalVariableOut.model_validate(v)
        for v in ontology_repo.list_variables(db, layer_id)
    ]


@router.get("/variables/{variable_id}", response_model=PhysicalVariableOut)
def get_variable(
    variable_id: uuid.UUID, db: Session = Depends(get_db)
) -> PhysicalVariableOut:
    return PhysicalVariableOut.model_validate(_get_variable_or_404(db, variable_id))


@router.get("/variables/{variable_id}/metadata", response_model=PhysicalVariableOut)
def get_variable_metadata(
    variable_id: uuid.UUID, db: Session = Depends(get_db)
) -> PhysicalVariableOut:
    """Variable definition metadata (unit, type, resolutions, home layer)."""
    return PhysicalVariableOut.model_validate(_get_variable_or_404(db, variable_id))


@router.get("/variables/{variable_id}/history", response_model=list[ObservationOut])
def get_variable_history(
    variable_id: uuid.UUID,
    entity_id: uuid.UUID | None = None,
    region_id: uuid.UUID | None = None,
    observed_from: datetime | None = None,
    observed_to: datetime | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[ObservationOut]:
    _get_variable_or_404(db, variable_id)
    return [
        ObservationOut.model_validate(o)
        for o in data_repo.list_observations(
            db,
            variable_id=variable_id,
            entity_id=entity_id,
            region_id=region_id,
            observed_from=observed_from,
            observed_to=observed_to,
            limit=limit,
        )
    ]
