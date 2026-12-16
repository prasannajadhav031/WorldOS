"""Ingestion execution: run a catalogue connector into observations.

Provenance guarantees (§5.16): every created observation references its data
source and region, carries the connector's unit conversion in its metadata,
and keeps the catalogue entry's data status. Re-runs are idempotent —
already-recorded observations (same variable/source/region/timestamp) are
skipped and counted as rejected duplicates, never overwritten. Each run
writes an ingestion job plus a data-quality report (§5.8).
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ingestion.catalogue import CatalogueEntry
from app.ingestion.connectors import (
    WORLD_BANK_INDICATORS,
    ConnectorError,
    FetchJson,
    FetchText,
    NormalizedObservation,
    default_fetch_json,
    default_fetch_text,
    fetch_owid_electricity_series,
    fetch_world_bank_series,
)
from app.models.data import DataQualityReport, DataSource, IngestionJob, Observation, ObservationMetadata
from app.repositories import data as data_repo
from app.repositories import ontology as ontology_repo
from app.repositories import registry as registry_repo


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _fail_job(
    db: Session,
    job: IngestionJob,
    source: DataSource,
    entry: CatalogueEntry,
    message: str,
    errors: list[dict],
) -> IngestionJob:
    job.job_status = "failed"
    job.completed_at = _now()
    job.error_message = message
    job.records_rejected = len(errors)
    saved = data_repo.save_ingestion_job(db, job)
    data_repo.create_quality_report(
        db,
        DataQualityReport(
            data_source_id=source.id,
            completeness_score=0.0,
            accuracy_status=entry.accuracy_label,
            freshness_status=None,
            missing_records=len(errors),
            validation_errors=errors[:50],
        ),
    )
    return saved


def _fetch_normalized(
    entry: CatalogueEntry,
    fetch_json: FetchJson | None,
    fetch_text: FetchText | None,
) -> tuple[list[NormalizedObservation], list[dict]]:
    errors: list[dict] = []
    if entry.connector == "world_bank":
        observations: list[NormalizedObservation] = []
        fetcher = fetch_json or default_fetch_json
        for indicator_id in WORLD_BANK_INDICATORS:
            try:
                observations.extend(
                    fetch_world_bank_series(fetcher, indicator_id, country=entry.country_code)
                )
            except ConnectorError as exc:
                errors.append({"external_id": indicator_id, "reason": str(exc)})
        if not observations and errors:
            raise ConnectorError(
                f"all World Bank indicators failed ({len(errors)} errors)"
            ) from None
        return observations, errors
    if entry.connector == "owid_ember":
        return (
            fetch_owid_electricity_series(
                fetch_text or default_fetch_text, country_code=entry.country_code
            ),
            errors,
        )
    raise ConnectorError(f"no connector registered for catalogue entry {entry.code}")


def run_ingestion(
    db: Session,
    source: DataSource,
    entry: CatalogueEntry,
    fetch_json: FetchJson | None = None,
    fetch_text: FetchText | None = None,
) -> IngestionJob:
    job = data_repo.create_ingestion_job(
        db,
        IngestionJob(
            data_source_id=source.id,
            job_status="running",
            started_at=_now(),
        ),
    )

    try:
        normalized, errors = _fetch_normalized(entry, fetch_json, fetch_text)
    except ConnectorError as exc:
        failed = _fail_job(db, job, source, entry, str(exc), [{"reason": str(exc)}])
        raise ConnectorError(str(exc)) from exc

    region = registry_repo.get_region_by_code(db, entry.region_code)
    if region is None:
        message = f"target region '{entry.region_code}' is not registered"
        _fail_job(db, job, source, entry, message, [{"reason": message}])
        raise ConnectorError(message)

    processed = 0
    duplicate_errors: list[dict] = []
    latest_year: int | None = None
    variables_by_code = {}
    for item in normalized:
        variable = variables_by_code.get(item.variable_code)
        if variable is None:
            variable = ontology_repo.get_variable_by_code(db, item.variable_code)
            variables_by_code[item.variable_code] = variable
        if variable is None:
            errors.append(
                {"external_id": item.external_id, "reason": f"variable {item.variable_code} not in ontology"}
            )
            continue

        duplicate = db.scalar(
            select(Observation.id).where(
                Observation.variable_id == variable.id,
                Observation.data_source_id == source.id,
                Observation.region_id == region.id,
                Observation.entity_id.is_(None),
                Observation.observed_at == item.observed_at,
            )
        )
        if duplicate is not None:
            duplicate_errors.append({"external_id": item.external_id, "reason": "duplicate observation already recorded"})
            continue

        observation = Observation(
            variable_id=variable.id,
            region_id=region.id,
            value=item.value,
            unit=item.unit,
            observed_at=item.observed_at,
            data_source_id=source.id,
            quality_flag="good",
            status=entry.value_status.value,
        )
        observation.metadata_record = ObservationMetadata(
            temporal_resolution=item.temporal_resolution,
            processing_method=entry.processing_method,
            additional_metadata={"external_id": item.external_id},
        )
        data_repo.create_observation(db, observation)
        processed += 1
        latest_year = item.observed_at.year if latest_year is None else max(latest_year, item.observed_at.year)

    # Duplicates are already-recorded data, not missing data: they count in
    # the job's rejected total but not in the quality report's missing count.
    rejected = len(errors) + len(duplicate_errors)
    completed_at = _now()
    job.job_status = "completed"
    job.completed_at = completed_at
    job.records_processed = processed
    job.records_rejected = rejected
    job.error_message = (
        f"{rejected} row(s) skipped or failed — see latest quality report"
        if rejected
        else None
    )
    saved = data_repo.save_ingestion_job(db, job)

    assessed_total = processed + len(errors)
    data_repo.create_quality_report(
        db,
        DataQualityReport(
            data_source_id=source.id,
            completeness_score=(processed / assessed_total) if assessed_total else None,
            accuracy_status=entry.accuracy_label,
            freshness_status=(
                f"latest observation {latest_year}" if latest_year is not None else None
            ),
            missing_records=len(errors),
            validation_errors=(errors + duplicate_errors)[:50],
        ),
    )
    source.last_ingested_at = completed_at
    data_repo.save_data_source(db, source)
    return saved
