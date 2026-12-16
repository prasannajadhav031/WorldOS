"""Data-source registry, ingestion-job and quality-report endpoints (§5.8)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import data as data_repo
from app.schemas.data import (
    DataQualityReportCreate,
    DataQualityReportOut,
    DataSourceCreate,
    DataSourceOut,
    DataSourceUpdate,
    IngestionJobCreate,
    IngestionJobOut,
    IngestionJobUpdate,
    ProvenanceOut,
)
from app.ingestion.catalogue import find_entry_for_source
from app.ingestion.connectors import ConnectorError
from app.services import data_service
from app.services.ingestion_service import run_ingestion

router = APIRouter(tags=["data-sources"])


def _get_source_or_404(db: Session, source_id: uuid.UUID):
    source = data_repo.get_data_source(db, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="data source not found")
    return source


@router.get("/data-sources", response_model=list[DataSourceOut])
def list_data_sources(
    q: str | None = None, db: Session = Depends(get_db)
) -> list[DataSourceOut]:
    return [
        DataSourceOut.model_validate(s) for s in data_repo.list_data_sources(db, q)
    ]


@router.post(
    "/data-sources", response_model=DataSourceOut, status_code=status.HTTP_201_CREATED
)
def create_data_source(
    payload: DataSourceCreate, db: Session = Depends(get_db)
) -> DataSourceOut:
    return DataSourceOut.model_validate(data_service.create_data_source(db, payload))


@router.get("/data-sources/{source_id}", response_model=DataSourceOut)
def get_data_source(source_id: uuid.UUID, db: Session = Depends(get_db)) -> DataSourceOut:
    return DataSourceOut.model_validate(_get_source_or_404(db, source_id))


@router.patch("/data-sources/{source_id}", response_model=DataSourceOut)
def update_data_source(
    source_id: uuid.UUID,
    payload: DataSourceUpdate,
    db: Session = Depends(get_db),
) -> DataSourceOut:
    source = _get_source_or_404(db, source_id)
    return DataSourceOut.model_validate(data_service.update_data_source(db, source, payload))


@router.post(
    "/data-sources/{source_id}/ingest",
    response_model=IngestionJobOut,
    status_code=status.HTTP_201_CREATED,
)
def ingest_data_source(
    source_id: uuid.UUID, db: Session = Depends(get_db)
) -> IngestionJobOut:
    """Run the registered connector for this catalogue source (Phase 4).

    Creates an ingestion job + quality report on every run; total connector
    failure is recorded as a failed job and surfaced as 502.
    """
    source = _get_source_or_404(db, source_id)
    entry = find_entry_for_source(
        source.provider_name, source.dataset_name, source.geographic_coverage
    )
    if entry is None:
        raise HTTPException(
            status_code=422,
            detail="no ingestion connector is registered for this data source",
        )
    try:
        job = run_ingestion(db, source, entry)
    except ConnectorError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return IngestionJobOut.model_validate(job)


@router.get("/data-sources/{source_id}/provenance", response_model=ProvenanceOut)
def get_provenance(source_id: uuid.UUID, db: Session = Depends(get_db)) -> ProvenanceOut:
    source = _get_source_or_404(db, source_id)
    return ProvenanceOut(
        data_source=DataSourceOut.model_validate(source),
        ingestion_jobs=data_repo.count_jobs_for_source(db, source.id),
        quality_reports=data_repo.count_reports_for_source(db, source.id),
        observations=data_repo.count_observations_for_source(db, source.id),
    )


@router.post(
    "/data-sources/{source_id}/ingestion-jobs",
    response_model=IngestionJobOut,
    status_code=status.HTTP_201_CREATED,
)
def create_ingestion_job(
    source_id: uuid.UUID,
    payload: IngestionJobCreate,
    db: Session = Depends(get_db),
) -> IngestionJobOut:
    source = _get_source_or_404(db, source_id)
    job = data_service.create_ingestion_job(db, source, payload)
    return IngestionJobOut.model_validate(job)


@router.get(
    "/data-sources/{source_id}/ingestion-jobs", response_model=list[IngestionJobOut]
)
def list_ingestion_jobs(
    source_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[IngestionJobOut]:
    _get_source_or_404(db, source_id)
    return [
        IngestionJobOut.model_validate(j)
        for j in data_repo.list_ingestion_jobs(db, source_id)
    ]


@router.patch("/ingestion-jobs/{job_id}", response_model=IngestionJobOut)
def update_ingestion_job(
    job_id: uuid.UUID,
    payload: IngestionJobUpdate,
    db: Session = Depends(get_db),
) -> IngestionJobOut:
    job = data_repo.get_ingestion_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="ingestion job not found")
    updated = data_service.update_ingestion_job(db, job, payload)
    return IngestionJobOut.model_validate(updated)


@router.post(
    "/data-sources/{source_id}/quality-reports",
    response_model=DataQualityReportOut,
    status_code=status.HTTP_201_CREATED,
)
def create_quality_report(
    source_id: uuid.UUID,
    payload: DataQualityReportCreate,
    db: Session = Depends(get_db),
) -> DataQualityReportOut:
    source = _get_source_or_404(db, source_id)
    report = data_service.create_quality_report(db, source, payload)
    return DataQualityReportOut.model_validate(report)


@router.get(
    "/data-sources/{source_id}/quality-reports",
    response_model=list[DataQualityReportOut],
)
def list_quality_reports(
    source_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[DataQualityReportOut]:
    _get_source_or_404(db, source_id)
    return [
        DataQualityReportOut.model_validate(r)
        for r in data_repo.list_quality_reports(db, source_id)
    ]
