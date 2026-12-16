"""Dependency registry endpoints (WORLDOS.md §2.6, §5.9)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories import dependencies as dep_repo
from app.schemas.dependencies import (
    DependencyCreate,
    DependencyGraphOut,
    DependencyOut,
    DependencyUpdate,
)
from app.services import dependency_service

router = APIRouter(tags=["dependencies"])


def _get_or_404(db: Session, dependency_id: uuid.UUID):
    dependency = dep_repo.get_dependency(db, dependency_id)
    if dependency is None:
        raise HTTPException(status_code=404, detail="dependency not found")
    return dependency


@router.get("/dependencies", response_model=list[DependencyOut])
def list_dependencies(
    source_variable_id: uuid.UUID | None = None,
    target_variable_id: uuid.UUID | None = None,
    validation_status: str | None = None,
    db: Session = Depends(get_db),
) -> list[DependencyOut]:
    return [
        DependencyOut.model_validate(d)
        for d in dep_repo.list_dependencies(
            db, source_variable_id, target_variable_id, validation_status
        )
    ]


@router.get("/dependencies/graph", response_model=DependencyGraphOut)
def get_dependency_graph(db: Session = Depends(get_db)) -> DependencyGraphOut:
    return dependency_service.graph_payload(db)


@router.get("/dependencies/{dependency_id}", response_model=DependencyOut)
def get_dependency(
    dependency_id: uuid.UUID, db: Session = Depends(get_db)
) -> DependencyOut:
    return DependencyOut.model_validate(_get_or_404(db, dependency_id))


@router.post(
    "/dependencies", response_model=DependencyOut, status_code=status.HTTP_201_CREATED
)
def create_dependency(
    payload: DependencyCreate, db: Session = Depends(get_db)
) -> DependencyOut:
    return DependencyOut.model_validate(dependency_service.create_dependency(db, payload))


@router.patch("/dependencies/{dependency_id}", response_model=DependencyOut)
def update_dependency(
    dependency_id: uuid.UUID,
    payload: DependencyUpdate,
    db: Session = Depends(get_db),
) -> DependencyOut:
    dependency = _get_or_404(db, dependency_id)
    updated = dependency_service.update_dependency(db, dependency, payload)
    return DependencyOut.model_validate(updated)
