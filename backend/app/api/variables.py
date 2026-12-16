"""Physical variable endpoints (WORLDOS.md §2.6).

History: observations are ingested in Phase 2/4 (§6.2) and no dataset is
approved yet (§1.8), so history truthfully returns an empty list for a known
variable until ingestion exists — it never fabricates values (§3.6).
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import ontology as ontology_repo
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


@router.get("/variables/{variable_id}/history")
def get_variable_history(
    variable_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[dict]:
    _get_variable_or_404(db, variable_id)
    return []
