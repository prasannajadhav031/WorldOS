"""Data registry/observation write operations with provenance validation.

Rules (§5.16): every observation identifies its source, carries a unit
(falling back to the variable's defined unit), and a timestamp; references
must resolve (422) and unique provider+dataset pairs cannot duplicate (409).
Ingestion-job completion stamps the source's ``last_ingested_at`` so freshness
is derived from recorded runs, never hand-waved.
"""

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.data import (
    DataQualityReport,
    DataSource,
    IngestionJob,
    Observation,
    ObservationMetadata,
)
from app.repositories import data as data_repo
from app.repositories import ontology as ontology_repo
from app.repositories import registry as registry_repo
from app.schemas.data import (
    DataQualityReportCreate,
    DataSourceCreate,
    DataSourceUpdate,
    IngestionJobCreate,
    IngestionJobUpdate,
    ObservationCreate,
)


def _unprocessable(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def create_data_source(db: Session, payload: DataSourceCreate) -> DataSource:
    if (
        data_repo.get_data_source_by_provider_dataset(
            db, payload.provider_name, payload.dataset_name
        )
        is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="a data source with this provider_name and dataset_name already exists",
        )
    return data_repo.create_data_source(db, DataSource(**payload.model_dump()))


def update_data_source(
    db: Session, source: DataSource, payload: DataSourceUpdate
) -> DataSource:
    changes = payload.model_dump(exclude_unset=True)
    provider = changes.get("provider_name", source.provider_name)
    dataset = changes.get("dataset_name", source.dataset_name)
    if provider != source.provider_name or dataset != source.dataset_name:
        clash = data_repo.get_data_source_by_provider_dataset(db, provider, dataset)
        if clash is not None and clash.id != source.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="a data source with this provider_name and dataset_name already exists",
            )
    for field, value in changes.items():
        setattr(source, field, value)
    return data_repo.save_data_source(db, source)


def create_ingestion_job(
    db: Session, source: DataSource, payload: IngestionJobCreate
) -> IngestionJob:
    job = IngestionJob(data_source_id=source.id, job_status=payload.job_status)
    return data_repo.create_ingestion_job(db, job)


def update_ingestion_job(
    db: Session, job: IngestionJob, payload: IngestionJobUpdate
) -> IngestionJob:
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(job, field, value)
    saved = data_repo.save_ingestion_job(db, job)
    if saved.job_status == "completed":
        source = data_repo.get_data_source(db, saved.data_source_id)
        if source is not None:
            source.last_ingested_at = saved.completed_at or datetime.now(timezone.utc)
            data_repo.save_data_source(db, source)
    return saved


def create_quality_report(
    db: Session, source: DataSource, payload: DataQualityReportCreate
) -> DataQualityReport:
    report = DataQualityReport(data_source_id=source.id, **payload.model_dump())
    return data_repo.create_quality_report(db, report)


def create_observation(db: Session, payload: ObservationCreate) -> Observation:
    variable = ontology_repo.get_variable(db, payload.variable_id)
    if variable is None:
        raise _unprocessable("variable_id not found")
    if data_repo.get_data_source(db, payload.data_source_id) is None:
        raise _unprocessable("data_source_id not found")
    if payload.entity_id is not None and registry_repo.get_entity(db, payload.entity_id) is None:
        raise _unprocessable("entity_id not found")
    if payload.region_id is not None and registry_repo.get_region(db, payload.region_id) is None:
        raise _unprocessable("region_id not found")

    unit = payload.unit or variable.unit
    if not unit:
        raise _unprocessable(
            "unit is required: no unit supplied and the variable defines none"
        )

    data = payload.model_dump(exclude={"metadata"})
    data["unit"] = unit
    observation = Observation(**data)
    if payload.metadata is not None:
        observation.metadata_record = ObservationMetadata(
            **payload.metadata.model_dump()
        )
    created = data_repo.create_observation(db, observation)
    # Eager-load relationships for the response provenance block.
    refreshed = data_repo.get_observation(db, created.id)
    return refreshed or created
