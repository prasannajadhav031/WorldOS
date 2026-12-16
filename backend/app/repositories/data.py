"""Read/write access for data sources, jobs, quality reports, observations."""

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.data import (
    DataQualityReport,
    DataSource,
    IngestionJob,
    Observation,
)
from app.models.enums import DataStatus


# --- Data sources -------------------------------------------------------

def list_data_sources(db: Session, q: str | None = None) -> list[DataSource]:
    stmt = select(DataSource).order_by(DataSource.provider_name, DataSource.dataset_name)
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(
            DataSource.provider_name.ilike(pattern) | DataSource.dataset_name.ilike(pattern)
        )
    return list(db.scalars(stmt))


def get_data_source(db: Session, source_id: uuid.UUID) -> DataSource | None:
    return db.get(DataSource, source_id)


def get_data_source_by_provider_dataset(
    db: Session, provider_name: str, dataset_name: str
) -> DataSource | None:
    return db.scalar(
        select(DataSource).where(
            DataSource.provider_name == provider_name,
            DataSource.dataset_name == dataset_name,
        )
    )


def create_data_source(db: Session, source: DataSource) -> DataSource:
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


def save_data_source(db: Session, source: DataSource) -> DataSource:
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


# --- Ingestion jobs -----------------------------------------------------

def list_ingestion_jobs(
    db: Session, data_source_id: uuid.UUID
) -> list[IngestionJob]:
    stmt = (
        select(IngestionJob)
        .where(IngestionJob.data_source_id == data_source_id)
        .order_by(IngestionJob.created_at.desc())
    )
    return list(db.scalars(stmt))


def get_ingestion_job(db: Session, job_id: uuid.UUID) -> IngestionJob | None:
    return db.get(IngestionJob, job_id)


def create_ingestion_job(db: Session, job: IngestionJob) -> IngestionJob:
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def save_ingestion_job(db: Session, job: IngestionJob) -> IngestionJob:
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


# --- Quality reports ----------------------------------------------------

def list_quality_reports(
    db: Session, data_source_id: uuid.UUID
) -> list[DataQualityReport]:
    stmt = (
        select(DataQualityReport)
        .where(DataQualityReport.data_source_id == data_source_id)
        .order_by(DataQualityReport.created_at.desc())
    )
    return list(db.scalars(stmt))


def create_quality_report(
    db: Session, report: DataQualityReport
) -> DataQualityReport:
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


# --- Observations -------------------------------------------------------

_OBSERVATION_LOAD = (selectinload(Observation.data_source), selectinload(Observation.metadata_record))


def list_observations(
    db: Session,
    variable_id: uuid.UUID | None = None,
    entity_id: uuid.UUID | None = None,
    region_id: uuid.UUID | None = None,
    data_source_id: uuid.UUID | None = None,
    status_filter: DataStatus | None = None,
    observed_from: datetime | None = None,
    observed_to: datetime | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Observation]:
    stmt = select(Observation).options(*_OBSERVATION_LOAD)
    if variable_id is not None:
        stmt = stmt.where(Observation.variable_id == variable_id)
    if entity_id is not None:
        stmt = stmt.where(Observation.entity_id == entity_id)
    if region_id is not None:
        stmt = stmt.where(Observation.region_id == region_id)
    if data_source_id is not None:
        stmt = stmt.where(Observation.data_source_id == data_source_id)
    if status_filter is not None:
        stmt = stmt.where(Observation.status == status_filter.value)
    if observed_from is not None:
        stmt = stmt.where(Observation.observed_at >= observed_from)
    if observed_to is not None:
        stmt = stmt.where(Observation.observed_at <= observed_to)
    stmt = stmt.order_by(Observation.observed_at.asc(), Observation.recorded_at.asc())
    return list(db.scalars(stmt.limit(limit).offset(offset)))


def get_observation(db: Session, observation_id: uuid.UUID) -> Observation | None:
    stmt = (
        select(Observation)
        .options(*_OBSERVATION_LOAD)
        .where(Observation.id == observation_id)
    )
    return db.scalar(stmt)


def create_observation(db: Session, observation: Observation) -> Observation:
    db.add(observation)
    db.commit()
    db.refresh(observation)
    return observation


def count_observations_for_source(db: Session, data_source_id: uuid.UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(Observation)
            .where(Observation.data_source_id == data_source_id)
        )
        or 0
    )


def count_jobs_for_source(db: Session, data_source_id: uuid.UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(IngestionJob)
            .where(IngestionJob.data_source_id == data_source_id)
        )
        or 0
    )


def count_reports_for_source(db: Session, data_source_id: uuid.UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(DataQualityReport)
            .where(DataQualityReport.data_source_id == data_source_id)
        )
        or 0
    )
