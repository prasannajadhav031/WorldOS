"""Model registry + validation endpoints (WORLDOS.md §2.6).

Scenario execution over these models arrives in Phase 7; Phase 5 provides
the registry and historical validation only.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import models as models_repo
from app.repositories import registry as registry_repo
from app.schemas.models import (
    ModelParameterCreate,
    ModelParameterOut,
    ModelVersionCreate,
    ModelVersionOut,
    SimulationModelCreate,
    SimulationModelOut,
    ValidationOut,
    ValidationRequest,
)
from app.services import model_service

router = APIRouter(tags=["models"])


def _get_model_or_404(db: Session, model_id: uuid.UUID):
    model = models_repo.get_model(db, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="model not found")
    return model


@router.get("/models", response_model=list[SimulationModelOut])
def list_models(db: Session = Depends(get_db)) -> list[SimulationModelOut]:
    return [SimulationModelOut.model_validate(m) for m in models_repo.list_models(db)]


@router.post(
    "/models", response_model=SimulationModelOut, status_code=status.HTTP_201_CREATED
)
def create_model(
    payload: SimulationModelCreate, db: Session = Depends(get_db)
) -> SimulationModelOut:
    return SimulationModelOut.model_validate(model_service.create_model(db, payload))


@router.get("/models/{model_id}", response_model=SimulationModelOut)
def get_model(model_id: uuid.UUID, db: Session = Depends(get_db)) -> SimulationModelOut:
    return SimulationModelOut.model_validate(_get_model_or_404(db, model_id))


@router.get("/models/{model_id}/versions", response_model=list[ModelVersionOut])
def list_versions(
    model_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[ModelVersionOut]:
    _get_model_or_404(db, model_id)
    return [
        ModelVersionOut.model_validate(v)
        for v in models_repo.list_versions(db, model_id)
    ]


@router.post(
    "/models/{model_id}/versions",
    response_model=ModelVersionOut,
    status_code=status.HTTP_201_CREATED,
)
def create_version(
    model_id: uuid.UUID,
    payload: ModelVersionCreate,
    db: Session = Depends(get_db),
) -> ModelVersionOut:
    model = _get_model_or_404(db, model_id)
    return ModelVersionOut.model_validate(model_service.create_version(db, model, payload))


@router.post(
    "/models/{model_id}/versions/{version_id}/parameters",
    response_model=ModelParameterOut,
    status_code=status.HTTP_201_CREATED,
)
def create_parameter(
    model_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: ModelParameterCreate,
    db: Session = Depends(get_db),
) -> ModelParameterOut:
    _get_model_or_404(db, model_id)
    version = models_repo.get_version_for_model(db, model_id, version_id)
    if version is None:
        raise HTTPException(status_code=404, detail="model version not found")
    parameter = model_service.create_parameter(db, version, payload)
    return ModelParameterOut.model_validate(parameter)


@router.post("/models/{model_id}/validate", response_model=ValidationOut)
def validate_model(
    model_id: uuid.UUID,
    payload: ValidationRequest,
    db: Session = Depends(get_db),
) -> ValidationOut:
    model = _get_model_or_404(db, model_id)
    version = models_repo.latest_version(db, model_id)
    if version is None:
        raise HTTPException(
            status_code=422, detail="model has no registered versions to validate"
        )
    region = registry_repo.get_region_by_code(db, payload.region_code)
    if region is None:
        raise HTTPException(
            status_code=404, detail=f"region '{payload.region_code}' not found"
        )
    return model_service.run_validation(db, model, version, region)
