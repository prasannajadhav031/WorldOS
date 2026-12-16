"""Read/write access for the model registry and execution records."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.simulation import (
    ModelParameter,
    ModelVersion,
    SimulationModel,
    SimulationRun,
)


def list_models(db: Session) -> list[SimulationModel]:
    return list(
        db.scalars(select(SimulationModel).order_by(SimulationModel.model_code))
    )


def get_model(db: Session, model_id: uuid.UUID) -> SimulationModel | None:
    return db.get(SimulationModel, model_id)


def get_model_by_code(db: Session, model_code: str) -> SimulationModel | None:
    return db.scalar(
        select(SimulationModel).where(SimulationModel.model_code == model_code)
    )


def create_model(db: Session, model: SimulationModel) -> SimulationModel:
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


def list_versions(db: Session, model_id: uuid.UUID) -> list[ModelVersion]:
    stmt = (
        select(ModelVersion)
        .options(selectinload(ModelVersion.parameters))
        .where(ModelVersion.model_id == model_id)
        .order_by(ModelVersion.created_at.asc())
    )
    return list(db.scalars(stmt))


def get_version(db: Session, version_id: uuid.UUID) -> ModelVersion | None:
    stmt = (
        select(ModelVersion)
        .options(selectinload(ModelVersion.parameters))
        .where(ModelVersion.id == version_id)
    )
    return db.scalar(stmt)


def get_version_for_model(
    db: Session, model_id: uuid.UUID, version_id: uuid.UUID
) -> ModelVersion | None:
    stmt = (
        select(ModelVersion)
        .options(selectinload(ModelVersion.parameters))
        .where(
            ModelVersion.id == version_id,
            ModelVersion.model_id == model_id,
        )
    )
    return db.scalar(stmt)


def latest_version(db: Session, model_id: uuid.UUID) -> ModelVersion | None:
    stmt = (
        select(ModelVersion)
        .options(selectinload(ModelVersion.parameters))
        .where(ModelVersion.model_id == model_id)
        .order_by(ModelVersion.created_at.desc())
    )
    return db.scalars(stmt).first()


def create_version(db: Session, version: ModelVersion) -> ModelVersion:
    db.add(version)
    db.commit()
    db.refresh(version)
    loaded = get_version(db, version.id)
    return loaded or version


def create_parameter(db: Session, parameter: ModelParameter) -> ModelParameter:
    db.add(parameter)
    db.commit()
    db.refresh(parameter)
    return parameter


def create_run(db: Session, run: SimulationRun) -> SimulationRun:
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def save_run(db: Session, run: SimulationRun) -> SimulationRun:
    db.add(run)
    db.commit()
    db.refresh(run)
    return run
