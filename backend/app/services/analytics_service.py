"""Indicator services (WORLDOS.md §6.2 Phase 4).

Latest-value indicators pick, per variable, the observation with the
greatest observed_at (ties: latest recorded_at). Nothing is synthesized:
variables with no observations simply do not appear.
"""

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.data import Observation
from app.models.ontology import PhysicalVariable
from app.repositories import data as data_repo
from app.schemas.analytics import IndicatorOut, SeriesOut, SeriesPointOut


def latest_indicators(
    db: Session, region_id: uuid.UUID | None = None
) -> list[IndicatorOut]:
    stmt = (
        select(Observation)
        .options(selectinload(Observation.variable), selectinload(Observation.data_source))
    )
    if region_id is not None:
        stmt = stmt.where(Observation.region_id == region_id)
    observations = db.scalars(stmt)

    latest: dict[uuid.UUID, Observation] = {}
    for obs in observations:
        current = latest.get(obs.variable_id)
        if current is None or (obs.observed_at, obs.recorded_at) > (
            current.observed_at,
            current.recorded_at,
        ):
            latest[obs.variable_id] = obs

    indicators = [
        IndicatorOut(
            variable_id=obs.variable_id,
            variable_code=obs.variable.variable_code,
            name=obs.variable.name,
            unit=obs.unit,
            value=obs.value,
            status=obs.status,
            observed_at=obs.observed_at,
            region_id=obs.region_id,
            data_source=obs.data_source,
        )
        for obs in latest.values()
    ]
    return sorted(indicators, key=lambda i: i.variable_code)


def variable_series(
    db: Session,
    variable: PhysicalVariable,
    region_id: uuid.UUID | None = None,
    observed_from: datetime | None = None,
    observed_to: datetime | None = None,
    limit: int = 1000,
) -> SeriesOut:
    observations = data_repo.list_observations(
        db,
        variable_id=variable.id,
        region_id=region_id,
        observed_from=observed_from,
        observed_to=observed_to,
        limit=limit,
    )
    return SeriesOut(
        variable_id=variable.id,
        variable_code=variable.variable_code,
        name=variable.name,
        unit=variable.unit,
        points=[
            SeriesPointOut(
                observed_at=obs.observed_at,
                recorded_at=obs.recorded_at,
                value=obs.value,
                unit=obs.unit,
                status=obs.status,
                data_source=obs.data_source,
            )
            for obs in observations
        ],
    )
