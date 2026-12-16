"""Read/write access for the dependency registry (§5.9)."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.registry import Dependency

_LOAD = (
    selectinload(Dependency.source_variable),
    selectinload(Dependency.target_variable),
)


def list_dependencies(
    db: Session,
    source_variable_id: uuid.UUID | None = None,
    target_variable_id: uuid.UUID | None = None,
    validation_status: str | None = None,
) -> list[Dependency]:
    stmt = select(Dependency).options(*_LOAD)
    if source_variable_id is not None:
        stmt = stmt.where(Dependency.source_variable_id == source_variable_id)
    if target_variable_id is not None:
        stmt = stmt.where(Dependency.target_variable_id == target_variable_id)
    if validation_status is not None:
        stmt = stmt.where(Dependency.validation_status == validation_status)
    stmt = stmt.order_by(Dependency.relationship_type, Dependency.source_variable_id)
    return list(db.scalars(stmt))


def get_dependency(db: Session, dependency_id: uuid.UUID) -> Dependency | None:
    stmt = (
        select(Dependency)
        .options(*_LOAD)
        .where(Dependency.id == dependency_id)
    )
    return db.scalar(stmt)


def get_by_triple(
    db: Session, source_id: uuid.UUID, target_id: uuid.UUID, relationship_type: str
) -> Dependency | None:
    return db.scalar(
        select(Dependency).where(
            Dependency.source_variable_id == source_id,
            Dependency.target_variable_id == target_id,
            Dependency.relationship_type == relationship_type,
        )
    )


def create_dependency(db: Session, dependency: Dependency) -> Dependency:
    db.add(dependency)
    db.commit()
    db.refresh(dependency)
    loaded = get_dependency(db, dependency.id)
    return loaded or dependency


def save_dependency(db: Session, dependency: Dependency) -> Dependency:
    db.add(dependency)
    db.commit()
    db.refresh(dependency)
    loaded = get_dependency(db, dependency.id)
    return loaded or dependency
