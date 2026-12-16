"""Phase 9 validation & reliability endpoints.

Model-scoped actions (backtest/calibrate/sensitivity/reproducibility)
live under /models/{id}/...; fleet-wide reports under /validation/...
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import models as models_repo
from app.repositories import registry as registry_repo
from app.schemas.validation import (
    BacktestOut,
    BacktestRequest,
    CalibrationOut,
    CalibrateRequest,
    DataQualityOut,
    PerformanceOut,
    ReproducibilityOut,
    SecurityOut,
    SensitivityOut,
    SensitivityRequest,
)
from app.services import validation_service

router = APIRouter(tags=["validation"])


def _model_and_version(db: Session, model_id: uuid.UUID):
    model = models_repo.get_model(db, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="model not found")
    version = models_repo.latest_version(db, model_id)
    if version is None:
        raise HTTPException(status_code=422, detail="model has no registered versions")
    return model, version


def _region(db: Session, region_code: str):
    region = registry_repo.get_region_by_code(db, region_code)
    if region is None:
        raise HTTPException(status_code=404, detail=f"region '{region_code}' not found")
    return region


@router.post("/models/{model_id}/backtest", response_model=BacktestOut)
def backtest_model(
    model_id: uuid.UUID,
    payload: BacktestRequest,
    db: Session = Depends(get_db),
) -> BacktestOut:
    model, version = _model_and_version(db, model_id)
    region = _region(db, payload.region_code)
    return validation_service.run_backtest(db, model, version, region, payload.holdout_start_year)


@router.post("/models/{model_id}/calibrate", response_model=CalibrationOut)
def calibrate_model(
    model_id: uuid.UUID,
    payload: CalibrateRequest,
    db: Session = Depends(get_db),
) -> CalibrationOut:
    model, version = _model_and_version(db, model_id)
    region = _region(db, payload.region_code)
    return validation_service.calibrate_model(db, model, version, region)


@router.post("/models/{model_id}/sensitivity", response_model=SensitivityOut)
def model_sensitivity(
    model_id: uuid.UUID,
    payload: SensitivityRequest,
    db: Session = Depends(get_db),
) -> SensitivityOut:
    model, version = _model_and_version(db, model_id)
    region = _region(db, payload.region_code)
    return validation_service.sensitivity_analysis(db, model, version, region)


@router.post("/models/{model_id}/reproducibility", response_model=ReproducibilityOut)
def model_reproducibility(
    model_id: uuid.UUID,
    payload: SensitivityRequest,
    db: Session = Depends(get_db),
) -> ReproducibilityOut:
    model, version = _model_and_version(db, model_id)
    region = _region(db, payload.region_code)
    return validation_service.reproducibility_check(db, model, version, region)


@router.get("/validation/data-quality", response_model=DataQualityOut)
def data_quality(db: Session = Depends(get_db)) -> DataQualityOut:
    return validation_service.data_quality_report(db)


@router.get("/validation/performance", response_model=PerformanceOut)
def performance(db: Session = Depends(get_db)) -> PerformanceOut:
    return validation_service.performance_report(db)


@router.get("/validation/security", response_model=SecurityOut)
def security(request: Request, db: Session = Depends(get_db)) -> SecurityOut:
    route_specs = [
        (route.path, sorted(route.methods or []))
        for route in request.app.routes
        if hasattr(route, "path") and hasattr(route, "methods")
    ]
    return validation_service.security_report(db, route_specs)
